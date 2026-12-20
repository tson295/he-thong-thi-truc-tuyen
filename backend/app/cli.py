"""Lệnh quản trị: python -m app.cli init-db | reset-db | seed | seed-neu-trong | demo-ca"""
import asyncio
import sys

from sqlalchemy import text

import app.models  # noqa: F401  (đăng ký 17 bảng vào metadata)
from app.config import settings
from app.db import Base, engine


async def init_db(drop: bool = False) -> None:
    schema = settings.db_schema
    async with engine.begin() as conn:
        if drop:
            await conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        await conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
        await conn.run_sync(Base.metadata.create_all)
        # Supabase: schema riêng không được PostgREST mở ra; bật RLS và thu quyền anon/authenticated
        # để key công khai không đọc được bảng (backend kết nối bằng chủ sở hữu nên không bị ảnh hưởng).
        has_anon = (await conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname='anon'"))).first()
        for table in Base.metadata.sorted_tables:
            await conn.execute(text(f'ALTER TABLE "{schema}"."{table.name}" ENABLE ROW LEVEL SECURITY'))
        if has_anon:
            await conn.execute(text(f'REVOKE ALL ON SCHEMA "{schema}" FROM anon, authenticated'))
            await conn.execute(text(f'REVOKE ALL ON ALL TABLES IN SCHEMA "{schema}" FROM anon, authenticated'))
        # Mã đề hiển thị kiểu "Mã đề 132": bắt đầu từ 101
        await conn.execute(text(
            f"SELECT setval(pg_get_serial_sequence('\"{schema}\".de_thi','ma_de'), "
            f"GREATEST(100, (SELECT COALESCE(MAX(ma_de),0) FROM \"{schema}\".de_thi)))"))
    print(f"Đã tạo {len(Base.metadata.sorted_tables)} bảng trong schema {schema}")


async def demo_ca() -> None:
    """Tạo ca IT3120 mới bắt đầu sau 3 phút (phòng thi mở ngay) cho buổi demo."""
    from datetime import timedelta

    from sqlalchemy import select

    from app.core import clock
    from app.db import SessionLocal
    from app.models import DeThi, KyThi
    from app.seed.seed import tao_ca_demo
    async with SessionLocal() as s:
        ky = (await s.execute(select(KyThi).order_by(KyThi.ma_ky))).scalars().first()
        ds_de = list((await s.execute(select(DeThi.ma_de).where(DeThi.ma_hp == "IT3120",
                                                                DeThi.trang_thai == "DA_DUYET"))).scalars())
        ca = await tao_ca_demo(s, ky.ma_ky, "IT3120", ds_de, clock.now() + timedelta(minutes=3))
        print(f"Đã tạo ca {ca.ma_ca}, bắt đầu {ca.bat_dau.isoformat()}")


async def main(cmd: str) -> None:
    if cmd == "init-db":
        await init_db()
    elif cmd == "reset-db":
        await init_db(drop=True)
    elif cmd == "seed":
        from app.seed.seed import seed
        await init_db(drop=True)
        await seed()
    elif cmd == "seed-neu-trong":  # run.sh gọi mỗi lần khởi động: chỉ seed khi chưa có bảng
        from app.seed.seed import seed
        async with engine.connect() as c:
            co_bang = (await c.execute(text("select to_regclass(:t)"),
                                       {"t": f"{settings.db_schema}.nguoi_dung"})).scalar()
        if co_bang:
            print(f"Schema {settings.db_schema} đã có dữ liệu, bỏ qua seed")
        else:
            await init_db(drop=True)
            await seed()
    elif cmd == "demo-ca":
        await demo_ca()
    else:
        raise SystemExit(f"Lệnh không hợp lệ: {cmd}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "init-db"))
