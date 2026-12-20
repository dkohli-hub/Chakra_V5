import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import auth, geo, llm, ocr, push as push_router, tasks
from . import push as pushmod


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    alerts = asyncio.create_task(pushmod.loop())   # phone alerts: checks for due tasks every 30 s
    yield
    alerts.cancel()


app = FastAPI(title="Chakra V5 API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(llm.router)
app.include_router(ocr.router)
app.include_router(geo.router)
app.include_router(push_router.router)


@app.get("/health")
async def health():
    return {"status": "ok"}

