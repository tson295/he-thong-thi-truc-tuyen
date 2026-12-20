from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.db import get_session
from app.deps import NguoiDungHienTai, QuanTriDep, nguoi_dung_hien_tai
from app.schemas import DangNhapVao, SuaNguoiDungVao, TaoNguoiDungVao
from app.services.auth_service import AuthService

router = APIRouter(tags=["F14 Đăng nhập, UC10 Quản lý tài khoản"])


@router.post("/auth/login")
async def dang_nhap(v: DangNhapVao, s: AsyncSession = Depends(get_session)):
    return await AuthService(s).dang_nhap(v.ten_dang_nhap, v.mat_khau)


@router.get("/auth/me")
async def toi(nd: NguoiDungHienTai = Depends(nguoi_dung_hien_tai), s: AsyncSession = Depends(get_session)):
    return P.nguoi_dung(await AuthService(s).thong_tin(nd.ma_nd))


@router.get("/admin/nguoi-dung", dependencies=[QuanTriDep])
async def danh_sach(vaiTro: str | None = None, trangThai: str | None = None, s: AsyncSession = Depends(get_session)):
    return [P.nguoi_dung(n) for n in await AuthService(s).danh_sach(vaiTro, trangThai)]


@router.post("/admin/nguoi-dung", status_code=201, dependencies=[QuanTriDep])
async def tao(v: TaoNguoiDungVao, s: AsyncSession = Depends(get_session)):
    return P.nguoi_dung(await AuthService(s).tao(v))


@router.patch("/admin/nguoi-dung/{ma_nd}")
async def sua(ma_nd: int, v: SuaNguoiDungVao, qt: NguoiDungHienTai = QuanTriDep, s: AsyncSession = Depends(get_session)):
    return P.nguoi_dung(await AuthService(s).sua(ma_nd, v, qt.ma_nd))
