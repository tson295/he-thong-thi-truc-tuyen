"""Test chạy trên Postgres + Redis local (docker), KHÔNG chạm DB Supabase.

    TEST_DATABASE_URL=postgresql+asyncpg://postgres:dev@localhost:55432/thi pytest
"""
import os

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql+asyncpg://postgres:dev@localhost:55432/thi")
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "redis://localhost:56379/1")
os.environ["RUN_JOBS"] = "false"
os.environ["INTEGRATION_LOG"] = "/tmp/thi-test-integration.jsonl"

from datetime import timedelta  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.cli import init_db  # noqa: E402
from app.core import clock  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import CaThi  # noqa: E402
from app.redis_client import redis  # noqa: E402
from app.seed.seed import seed  # noqa: E402


@pytest.fixture(autouse=True)
async def du_lieu_moi():
    clock.set_offset(None)
    await redis.flushdb()
    await init_db(drop=True)
    await seed()
    yield
    clock.set_offset(None)


@pytest.fixture
async def client():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api") as c:
        yield c


class Api:
    def __init__(self, c: httpx.AsyncClient):
        self.c = c

    async def login(self, ten: str, mat_khau: str = "123456") -> dict:
        r = await self.c.post("/auth/login", json={"tenDangNhap": ten, "matKhau": mat_khau})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def api(client):
    return Api(client)


async def ca_demo() -> CaThi:
    """Ca IT3120 seed: bắt đầu sau 3 phút."""
    async with SessionLocal() as s:
        return (await s.execute(select(CaThi).where(CaThi.ma_hp == "IT3120").order_by(CaThi.ma_ca))).scalars().first()


def tua_toi(moc, them=timedelta(0)):
    """Tua đồng hồ máy chủ tới mốc (datetime) + them."""
    clock.set_offset(None)
    clock.set_offset(moc + them - clock.now())
