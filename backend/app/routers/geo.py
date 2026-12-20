"""Address lookup for the page, so the Google key stays on the server (never pasted on a phone).

The page used to call Google directly with a key typed into Config. The adapter now sends those same
calls here. The reply is Google's own reply, so the page reads it exactly as before.
Only two fixed kinds of call are allowed, both behind the Chakra sign-in, with a daily cap.
"""
import os
from datetime import date

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .tasks import get_current_user

router = APIRouter(prefix="/geo", tags=["geo"])

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
PLACES_URL = "https://places.googleapis.com/v1/places:searchNearby"
FIELDS = "places.displayName,places.primaryType,places.types,places.location"   # the same fields the page asks for

_calls = {"day": None, "n": 0}


def _key():
    return (os.environ.get("GOOGLE_MAPS_API_KEY") or "").strip()


def _cap_ok() -> bool:
    cap = int(os.environ.get("GEO_DAILY_CAP") or 1000)
    today = date.today().isoformat()
    if _calls["day"] != today:
        _calls["day"], _calls["n"] = today, 0
    if _calls["n"] >= cap:
        return False
    _calls["n"] += 1
    return True


@router.get("/geocode")
async def geocode(latlng: str = Query(None, max_length=40), address: str = Query(None, max_length=300),
                  user_id: str = Depends(get_current_user)):
    if bool(latlng) == bool(address):
        raise HTTPException(status_code=400, detail="Give latlng or address")
    if not _key():
        return {"status": "REQUEST_DENIED", "error_message": "The server has no Google key yet (GOOGLE_MAPS_API_KEY).", "results": []}
    if not _cap_ok():
        return {"status": "OVER_QUERY_LIMIT", "error_message": "Daily lookup limit reached.", "results": []}
    if latlng:
        try:
            lat, lng = (float(x) for x in latlng.split(","))
            assert abs(lat) <= 90 and abs(lng) <= 180
        except Exception:
            raise HTTPException(status_code=400, detail="Bad latlng")
        params = {"latlng": f"{lat},{lng}"}
    else:
        params = {"address": address}
    params["key"] = _key()
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(GEOCODE_URL, params=params)
        return JSONResponse(r.json())
    except Exception:
        return JSONResponse({"status": "UNKNOWN_ERROR", "error_message": "Could not reach Google.", "results": []})


class Nearby(BaseModel):
    lat: float
    lng: float
    radius: float = 150


@router.post("/places-nearby")
async def places_nearby(body: Nearby, user_id: str = Depends(get_current_user)):
    if not _key():
        return JSONResponse({"error": {"message": "The server has no Google key yet (GOOGLE_MAPS_API_KEY)."}}, status_code=503)
    if abs(body.lat) > 90 or abs(body.lng) > 180:
        raise HTTPException(status_code=400, detail="Bad position")
    if not _cap_ok():
        return JSONResponse({"error": {"message": "Daily lookup limit reached."}}, status_code=429)
    req = {"maxResultCount": 20, "rankPreference": "DISTANCE",
           "locationRestriction": {"circle": {"center": {"latitude": body.lat, "longitude": body.lng},
                                              "radius": min(max(body.radius, 10), 2000)}}}
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(PLACES_URL, json=req, headers={"X-Goog-Api-Key": _key(), "X-Goog-FieldMask": FIELDS})
        return JSONResponse(r.json(), status_code=r.status_code)
    except Exception:
        return JSONResponse({"error": {"message": "Could not reach Google."}}, status_code=502)
