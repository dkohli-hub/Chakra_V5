"""Phone alerts for Chakra (web push), sent even when the phone is locked.

What is sent (DK's rules, 2026-12-19):
  - a task that has a due TIME: one alert when that time arrives
  - one morning summary of what is due today (8 AM Chicago time)
The alert shows the task's short title (or its title, shortened). Nothing else about the task.
A task is only included if it is open and in Karya (the same rule as the page's reminders pop-up),
and it is skipped while snoozed or ignored on the page.
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .database import AsyncSessionLocal
from .models import PushConfig, PushSent, PushSubscription, Task

log = logging.getLogger("chakra.push")
CT = ZoneInfo("America/Chicago")   # the page keeps all of DK's times on Chicago time
SUMMARY_HOUR = 8                   # morning summary goes out from 8:00 until noon
LATE_GRACE_MIN = 15                # a timed alert still goes if the server was busy for up to 15 minutes
TICK_SECONDS = 30
# A web-push "subject" is shown to Apple/Google. It must not be a person's address.
VAPID_SUBJECT = "https://chakra-v24.onrender.com"


# ───────────── signing keys (made once, kept in the database) ─────────────
def _make_keys():
    from py_vapid import Vapid02
    from cryptography.hazmat.primitives import serialization
    import base64
    v = Vapid02()
    v.generate_keys()
    private_pem = v.private_pem().decode()
    raw = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    public = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    return private_pem, public


async def get_keys():
    """(private_pem, public_key_base64url). Created on first use and then kept."""
    async with AsyncSessionLocal() as db:
        rows = {r.k: r.v for r in (await db.execute(select(PushConfig))).scalars().all()}
        if "vapid_private" in rows and "vapid_public" in rows:
            return rows["vapid_private"], rows["vapid_public"]
        private_pem, public = _make_keys()
        db.add(PushConfig(k="vapid_private", v=private_pem))
        db.add(PushConfig(k="vapid_public", v=public))
        try:
            await db.commit()
        except IntegrityError:   # two starts at once: use the one that won
            await db.rollback()
            rows = {r.k: r.v for r in (await db.execute(select(PushConfig))).scalars().all()}
            return rows["vapid_private"], rows["vapid_public"]
        return private_pem, public


# ───────────── sending ─────────────
def _send_blocking(sub, payload: str, private_pem: str):
    from pywebpush import webpush, WebPushException
    from py_vapid import Vapid02
    try:
        webpush(
            subscription_info={"endpoint": sub["endpoint"], "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}},
            data=payload,
            vapid_private_key=Vapid02.from_pem(private_pem.encode()),
            vapid_claims={"sub": VAPID_SUBJECT},
            ttl=3600,   # a phone that is off for over an hour does not get a stale "due now"
            headers={"Urgency": "high"},
        )
        return "ok"
    except WebPushException as e:
        code = getattr(e.response, "status_code", None)
        log.warning("push refused (%s)", code)
        return "gone" if code in (404, 410) else "error"
    except Exception as e:  # network trouble etc.
        log.warning("push failed: %s", type(e).__name__)
        return "error"


async def send_to_user(user_id: str, title: str, body: str, tag: str):
    """Send one alert to every phone of this user. Returns how many phones accepted it."""
    private_pem, _ = await get_keys()
    async with AsyncSessionLocal() as db:
        subs = (await db.execute(select(PushSubscription).where(PushSubscription.user_id == user_id))).scalars().all()
        subs = [{"endpoint": s.endpoint, "p256dh": s.p256dh, "auth": s.auth} for s in subs]
    payload = json.dumps({"title": title, "body": body, "tag": tag})
    ok, gone = 0, []
    for s in subs:
        r = await asyncio.to_thread(_send_blocking, s, payload, private_pem)
        if r == "ok":
            ok += 1
        elif r == "gone":
            gone.append(s["endpoint"])
    if gone:   # the phone turned alerts off or removed the app: forget it
        async with AsyncSessionLocal() as db:
            for ep in gone:
                row = await db.get(PushSubscription, ep)
                if row:
                    await db.delete(row)
            await db.commit()
    return ok


# ───────────── which tasks count ─────────────
def short_phrase(t) -> str:
    """The task's own short title if it has one, else its title cut at a word boundary."""
    s = " ".join(((getattr(t, "short_title", None) or t.title or "").split()))
    if len(s) <= 60:
        return s
    cut = s[:60].rsplit(" ", 1)[0] or s[:60]
    return cut.rstrip(",;:-–—") + "…"


def _date_is_current(t) -> bool:
    """The page ignores a picked date once the deadline word was edited after it (see dueMoment)."""
    return (not t.deadline_set_at) or bool(t.due_date_at and t.due_date_at >= t.deadline_set_at)


def _quiet(t, now_ms: int) -> bool:
    return bool((t.snooze_until and t.snooze_until > now_ms) or (t.ignore_until and t.ignore_until > now_ms))


def timed_due(tasks, now_ct: datetime):
    """Tasks whose due time has arrived within the last LATE_GRACE_MIN minutes."""
    now_ms = int(now_ct.timestamp() * 1000)
    out = []
    for t in tasks:
        if not (t.due_date and t.due_time and _date_is_current(t)) or _quiet(t, now_ms):
            continue
        try:
            y, m, d = (int(x) for x in t.due_date.split("-"))
            hh, mm = (int(x) for x in t.due_time[:5].split(":"))
            due = datetime(y, m, d, hh, mm, tzinfo=CT)
        except Exception:
            continue
        if due <= now_ct < due + timedelta(minutes=LATE_GRACE_MIN):
            out.append((t, due))
    return out


def due_today(tasks, now_ct: datetime):
    now_ms = int(now_ct.timestamp() * 1000)
    today = now_ct.strftime("%Y-%m-%d")
    rows = [t for t in tasks if t.due_date == today and _date_is_current(t) and not _quiet(t, now_ms)]
    # timed ones first in time order, then the rest in the order they were added
    rows.sort(key=lambda t: (t.due_time is None, t.due_time or ""))
    return rows


def _join(names, limit=3):
    shown = names[:limit]
    more = len(names) - len(shown)
    return "; ".join(shown) + (f" +{more} more" if more > 0 else "")


async def _claim(key: str) -> bool:
    """Record that this alert is being sent. False if it was already sent (or is being sent)."""
    async with AsyncSessionLocal() as db:
        db.add(PushSent(key=key))
        try:
            await db.commit()
            return True
        except IntegrityError:
            await db.rollback()
            return False


async def tick(now: datetime = None):
    now_ct = (now or datetime.now(timezone.utc)).astimezone(CT)
    async with AsyncSessionLocal() as db:
        users = [r[0] for r in (await db.execute(select(PushSubscription.user_id).distinct())).all()]
    for user in users:
        async with AsyncSessionLocal() as db:
            tasks = (await db.execute(
                select(Task).where(Task.user_id == user, Task.completed.isnot(True), Task.bucket == "Karya",
                                   Task.due_date.isnot(None)))).scalars().all()
        # 1) tasks whose time has come
        fresh = []
        for t, due in timed_due(tasks, now_ct):
            if await _claim(f"due:{t.id}:{t.due_date}:{t.due_time}"):
                fresh.append(t)
        if fresh:
            names = [short_phrase(t) for t in fresh]
            title = "Due now" if len(fresh) == 1 else f"{len(fresh)} tasks due now"
            await send_to_user(user, title, _join(names), "due-" + fresh[0].id)
        # 2) the morning summary
        if SUMMARY_HOUR <= now_ct.hour < 12:
            today_tasks = due_today(tasks, now_ct)
            if today_tasks and await _claim(f"sum:{user}:{now_ct.strftime('%Y-%m-%d')}"):
                names = [short_phrase(t) for t in today_tasks]
                title = "Today: 1 task" if len(names) == 1 else f"Today: {len(names)} tasks"
                await send_to_user(user, title, _join(names), "today")
    # keep the "already sent" list small
    async with AsyncSessionLocal() as db:
        old = (await db.execute(select(PushSent).where(PushSent.sent_at < datetime.now(timezone.utc) - timedelta(days=14)))).scalars().all()
        for r in old:
            await db.delete(r)
        if old:
            await db.commit()


async def loop():
    await asyncio.sleep(10)
    while True:
        try:
            await tick()
        except Exception as e:
            log.warning("alert check failed: %s", type(e).__name__)
        await asyncio.sleep(TICK_SECONDS)
