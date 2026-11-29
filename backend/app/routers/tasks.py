import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import get_db
from ..models import Task
from ..schemas import BulkImportRequest, BulkImportResponse, TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])
security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def make_id() -> str:
    return f"task_{uuid.uuid4().hex[:12]}"


@router.get("", response_model=List[TaskOut])
async def get_tasks(
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Task).where(Task.user_id == user_id).order_by(Task.entry_timestamp)
    )
    return result.scalars().all()


@router.post("", response_model=TaskOut)
async def create_task(
    body: TaskCreate,
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    task_id = body.id or make_id()
    now = datetime.utcnow()
    task = Task(
        id=task_id,
        user_id=user_id,
        num=body.num,
        title=body.title,
        bucket=body.bucket,
        weightage=body.weightage,
        time_horizon=body.time_horizon,
        life_area=body.life_area,
        ch=body.ch,
        multitask=body.multitask,
        origin_bucket=body.origin_bucket or body.bucket,
        state_history=body.state_history or [{"bucket": body.bucket, "timestamp": now.isoformat()}],
        completed=body.completed or False,
        completed_timestamp=body.completed_timestamp,
        entry_timestamp=body.entry_timestamp or now,
        aging_days=body.aging_days or 0,
        short_title=body.short_title,
        category=body.category,
        linked_tasks=body.linked_tasks or [],
        depends_on=body.depends_on,
        due_date=body.due_date,
        due_time=body.due_time,
        duration_min=body.duration_min,
        deadline_set_at=body.deadline_set_at,
        no_date_given=body.no_date_given,
        due_date_at=body.due_date_at,
        needs_area=body.needs_area,
        details=body.details,
        contacts=body.contacts or [],
        follow_up_text=body.follow_up_text,
        follow_up_gap=body.follow_up_gap,
        follows_id=body.follows_id,
        follow_up_spawned_id=body.follow_up_spawned_id,
        cc=body.cc,
        links=body.links or [],
        wa_msg=body.wa_msg,
        snooze_until=body.snooze_until,
        ignore_until=body.ignore_until,
        schedule=body.schedule,
        bucket_reason=body.bucket_reason,
        bucket_by=body.bucket_by,
        bucket_at=body.bucket_at,
        date_reason=body.date_reason,
        source_url=body.source_url,
        task_code=body.task_code,
        contact_name=body.contact_name,
        contact_card=body.contact_card,
        contact_card_for=body.contact_card_for,
        contact_state=body.contact_state,
        pin=body.pin,
        pin_ask=body.pin_ask,
        contact_auto=body.contact_auto,
        contact_manual=body.contact_manual,
        contact_tried=body.contact_tried,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: str,
    body: TaskUpdate,
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, val in body.model_dump(exclude_unset=True).items():
        setattr(task, field, val)
    await db.commit()
    await db.refresh(task)
    return task


@router.delete("/{task_id}")
async def delete_task(
    task_id: str,
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(delete(Task).where(Task.id == task_id, Task.user_id == user_id))
    await db.commit()
    return {"ok": True}


@router.post("/import", response_model=BulkImportResponse)
async def bulk_import(
    body: BulkImportRequest,
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Task).where(Task.user_id == user_id))
    existing = {t.id: t for t in result.scalars().all()}
    added = updated = completed_count = 0

    for raw in body.tasks:
        tid = raw.get("id") or make_id()
        if tid in existing:
            t = existing[tid]
            if raw.get("completed") and not t.completed:
                t.completed = True
                t.completed_timestamp = datetime.utcnow()
                completed_count += 1
            bk = raw.get("bucket")
            if bk and bk != t.bucket:
                if bk == "Immediate":
                    bk = "Karya"
                t.bucket = bk
                updated += 1
        else:
            bucket = raw.get("bucket", "Karya")
            if bucket == "Immediate":
                bucket = "Karya"
            ob = raw.get("origin_bucket") or raw.get("originBucket") or bucket
            if ob == "Immediate":
                ob = "Karya"
            sh = (
                raw.get("state_history")
                or raw.get("stateHistory")
                or [{"bucket": bucket, "timestamp": datetime.utcnow().isoformat()}]
            )
            # Normalise state_history entries
            for entry in sh:
                if isinstance(entry, dict) and entry.get("bucket") == "Immediate":
                    entry["bucket"] = "Karya"

            t = Task(
                id=tid,
                user_id=user_id,
                num=raw.get("num"),
                title=raw.get("title", ""),
                bucket=bucket,
                weightage=raw.get("weightage"),
                time_horizon=(
                    raw.get("time_horizon")
                    or raw.get("timeHorizon")
                    or raw.get("timeHorizonType")
                ),
                life_area=raw.get("life_area") or raw.get("lifeArea"),
                ch=raw.get("ch"),
                multitask=raw.get("multitask"),
                origin_bucket=ob,
                state_history=sh,
                transition_count=raw.get("transition_count") or raw.get("transitionCount") or 0,
                completed=raw.get("completed", False),
                completed_timestamp=(
                    raw.get("completed_timestamp")
                    or raw.get("completedTimestamp")
                    or raw.get("completionDate")
                ),
                entry_timestamp=(
                    raw.get("entry_timestamp")
                    or raw.get("entryTimestamp")
                    or datetime.utcnow()
                ),
                aging_days=raw.get("aging_days") or raw.get("agingDays") or 0,
                short_title=raw.get("short_title") or raw.get("shortTitle"),
                category=raw.get("category"),
                linked_tasks=raw.get("linked_tasks") or raw.get("linkedTasks") or [],
                depends_on=raw.get("depends_on") or raw.get("dependsOn"),
                due_date=raw.get("due_date") or raw.get("dueDate"),
                due_time=raw.get("due_time") or raw.get("dueTime"),
                duration_min=raw.get("duration_min") or raw.get("durationMin"),
                deadline_set_at=raw.get("deadline_set_at") or raw.get("deadlineSetAt"),
                no_date_given=raw.get("no_date_given") or raw.get("noDateGiven"),
                due_date_at=raw.get("due_date_at") or raw.get("dueDateAt"),
                needs_area=raw.get("needs_area") or raw.get("needsArea"),
                details=raw.get("details"),
                contacts=raw.get("contacts") or [],
                follow_up_text=raw.get("follow_up_text") or raw.get("followUpText"),
                follow_up_gap=raw.get("follow_up_gap") or raw.get("followUpGap"),
                follows_id=raw.get("follows_id") or raw.get("followsId"),
                follow_up_spawned_id=raw.get("follow_up_spawned_id") or raw.get("followUpSpawnedId"),
                cc=raw.get("cc"),
                links=raw.get("links") or [],
                wa_msg=raw.get("wa_msg") or raw.get("waMsg"),
                snooze_until=raw.get("snooze_until") or raw.get("snoozeUntil"),
                ignore_until=raw.get("ignore_until") or raw.get("ignoreUntil"),
                schedule=raw.get("schedule"),
                bucket_reason=raw.get("bucket_reason") or raw.get("bucketReason"),
                bucket_by=raw.get("bucket_by") or raw.get("bucketBy"),
                bucket_at=raw.get("bucket_at") or raw.get("bucketAt"),
                date_reason=raw.get("date_reason") or raw.get("dateReason"),
                source_url=raw.get("source_url") or raw.get("sourceUrl"),
                task_code=(str(raw.get("task_code") or raw.get("taskCode")) if (raw.get("task_code") or raw.get("taskCode")) else None),
                contact_name=raw.get("contact_name") or raw.get("contactName"),
                contact_card=raw.get("contact_card") or raw.get("contactCard"),
                contact_card_for=raw.get("contact_card_for") or raw.get("contactCardFor"),
                contact_state=raw.get("contact_state") or raw.get("contactState"),
                pin=raw.get("pin"),
                pin_ask=raw.get("pin_ask") or raw.get("pinAsk"),
                contact_auto=bool(raw.get("contact_auto") or raw.get("contactAuto")),
                contact_manual=bool(raw.get("contact_manual") or raw.get("contactManual")),
                contact_tried=bool(raw.get("contact_tried") or raw.get("contactTried")),
            )
            db.add(t)
            added += 1

    await db.commit()
    return BulkImportResponse(added=added, updated=updated, completed_count=completed_count)


@router.delete("", response_model=dict)
async def clear_completed(
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(delete(Task).where(Task.user_id == user_id, Task.completed == True))
    await db.commit()
    return {"ok": True}
