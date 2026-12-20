"""Xác thực JWT + RBAC ở tầng controller (FR14, NFR02)."""
from dataclasses import dataclass

import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError, cam
from app.core.security import doc_jwt
from app.redis_client import redis

bearer = HTTPBearer(auto_error=False)


@dataclass
class NguoiDungHienTai:
    ma_nd: int
    vai_tro: str
    ho_ten: str
    la_truong_bo_mon: bool = False
    ma_sv: str | None = None
    ma_gv: str | None = None


def tu_claims(c: dict) -> NguoiDungHienTai:
    return NguoiDungHienTai(ma_nd=int(c["sub"]), vai_tro=c["vaiTro"], ho_ten=c.get("hoTen", ""),
                            la_truong_bo_mon=c.get("laTruongBoMon", False), ma_sv=c.get("maSV"), ma_gv=c.get("maGV"))


async def xac_thuc_token(token: str) -> NguoiDungHienTai:
    try:
        claims = doc_jwt(token)
        nd = tu_claims(claims)
    except jwt.PyJWTError:
        raise AppError(401, "CHUA_DANG_NHAP", "Phiên đăng nhập không hợp lệ hoặc đã hết hạn") from None
    # UC10: khóa tài khoản hoặc đổi quyền thì JWT đã cấp hết hiệu lực ngay
    if await redis.exists(f"khoa:{nd.ma_nd}"):
        raise AppError(401, "TAI_KHOAN_KHOA", "Tài khoản đã bị khóa")
    thu_hoi = await redis.get(f"thu_hoi:{nd.ma_nd}")
    if thu_hoi and claims.get("iat", 0) < int(thu_hoi):
        raise AppError(401, "CHUA_DANG_NHAP", "Quyền của tài khoản đã thay đổi, hãy đăng nhập lại")
    return nd


async def nguoi_dung_hien_tai(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> NguoiDungHienTai:
    if cred is None:
        raise AppError(401, "CHUA_DANG_NHAP", "Cần đăng nhập")
    return await xac_thuc_token(cred.credentials)


def can_vai_tro(*vai_tro: str):
    async def kiem_tra(nd: NguoiDungHienTai = Depends(nguoi_dung_hien_tai)) -> NguoiDungHienTai:
        if nd.vai_tro not in vai_tro:
            raise cam(f"Chức năng dành cho vai trò: {', '.join(vai_tro)}")
        return nd
    return kiem_tra


async def la_truong_bo_mon(nd: NguoiDungHienTai = Depends(can_vai_tro("lecturer"))) -> NguoiDungHienTai:
    """Trưởng bộ môn kế thừa Giảng viên và có thêm UC08 [S6]."""
    if not nd.la_truong_bo_mon:
        raise cam("Chỉ trưởng bộ môn được duyệt đề")
    return nd


def session_id(x_session_id: str = Header(..., alias="X-Session-Id", min_length=8, max_length=64)) -> str:
    return x_session_id


SinhVienDep = Depends(can_vai_tro("student"))
GiangVienDep = Depends(can_vai_tro("lecturer"))
TruongBoMonDep = Depends(la_truong_bo_mon)
GiamThiDep = Depends(can_vai_tro("proctor"))
KhaoThiDep = Depends(can_vai_tro("officer"))
QuanTriDep = Depends(can_vai_tro("admin"))
