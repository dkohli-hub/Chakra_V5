from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import PushSubscription
from .. import push as pushmod
from .tasks import get_current_user

router = APIRouter(prefix="/push", tags=["push"])


class Keys(BaseModel):
    p256dh: str
    auth: str


class Subscribe(BaseModel):
    endpoint: str
    keys: Keys


class Unsubscribe(BaseModel):
    endpoint: str


@router.get("/key")
async def public_key(user_id: str = Depends(get_current_user)):
    _, pub = await pushmod.get_keys()
    return {"key": pub}


@router.get("/status")
async def status(user_id: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    n = (await db.execute(select(func.count()).select_from(PushSubscription).where(PushSubscription.user_id == user_id))).scalar()
    return {"phones": n}


@router.post("/subscribe")
async def subscribe(body: Subscribe, user_id: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not body.endpoint.startswith("https://") or len(body.endpoint) > 1000:
        raise HTTPException(status_code=400, detail="Bad subscription")
    row = await db.get(PushSubscription, body.endpoint)
    if row:
        row.user_id, row.p256dh, row.auth = user_id, body.keys.p256dh, body.keys.auth
    else:
        db.add(PushSubscription(endpoint=body.endpoint, user_id=user_id, p256dh=body.keys.p256dh, auth=body.keys.auth))
    await db.commit()
    return {"ok": True}


@router.post("/unsubscribe")
async def unsubscribe(body: Unsubscribe, user_id: str = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = await db.get(PushSubscription, body.endpoint)
    if row and row.user_id == user_id:
        await db.delete(row)
        await db.commit()
    return {"ok": True}


@router.post("/test")
async def test(user_id: str = Depends(get_current_user)):
    n = await pushmod.send_to_user(user_id, "Chakra alerts are on", "You will see due tasks here, even when the phone is locked.", "test")
    return {"sent": n}
