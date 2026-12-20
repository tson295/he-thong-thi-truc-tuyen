"""AuthService — F14: đăng nhập (tiền điều kiện mọi UC) và UC10 Quản lý tài khoản (Quản trị viên)."""
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.errors import AppError, du_lieu_sai, khong_thay, vi_pham
from app.core.security import hash_mat_khau, kiem_tra_mat_khau, tao_jwt
from app.models import GiangVien, NguoiDung, SinhVien
from app.redis_client import redis
from app.repositories.nguoi_dung_repo import NguoiDungRepository
from app.schemas import SuaNguoiDungVao, TaoNguoiDungVao


def claims_cua(nd: NguoiDung) -> dict:
    c = {"sub": str(nd.ma_nd), "vaiTro": nd.vai_tro, "hoTen": nd.ho_ten,
         "laTruongBoMon": bool(nd.giang_vien and nd.giang_vien.la_truong_bo_mon)}
    if nd.sinh_vien:
        c["maSV"] = nd.sinh_vien.ma_sv
    if nd.giang_vien:
        c["maGV"] = nd.giang_vien.ma_gv
    return c


class AuthService:
    def __init__(self, s: AsyncSession):
        self.s = s
        self.repo = NguoiDungRepository(s)

    async def dang_nhap(self, ten: str, mat_khau: str) -> dict:
        nd = await self.repo.theo_ten_dang_nhap(ten)
        if nd is None or not kiem_tra_mat_khau(mat_khau, nd.mat_khau_hash):
            raise AppError(401, "SAI_THONG_TIN", "Sai tên đăng nhập hoặc mật khẩu")
        if nd.bi_khoa:
            raise AppError(401, "TAI_KHOAN_KHOA", "Tài khoản đã bị khóa")
        claims = claims_cua(nd)
        return {"token": tao_jwt(claims), "nguoiDung": claims}

    async def thong_tin(self, ma_nd: int) -> NguoiDung:
        nd = await self.repo.get(ma_nd)
        if nd is None:
            raise khong_thay("Không thấy người dùng")
        return nd

    # ---- UC10 Quản lý tài khoản ----
    async def danh_sach(self, vai_tro: str | None, trang_thai: str | None = None) -> list[NguoiDung]:
        return await self.repo.tat_ca(vai_tro, trang_thai)

    async def tao(self, v: TaoNguoiDungVao) -> NguoiDung:
        nd = NguoiDung(ten_dang_nhap=v.ten_dang_nhap, mat_khau_hash=hash_mat_khau(v.mat_khau),
                       vai_tro=v.vai_tro, ho_ten=v.ho_ten, email=v.email, trang_thai="HOAT_DONG")
        if v.vai_tro == "student":
            if not v.ma_sv:
                raise du_lieu_sai("Tài khoản sinh viên cần mã sinh viên")
            nd.sinh_vien = SinhVien(ma_sv=v.ma_sv, ho_ten=v.ho_ten, lop=v.lop)
        elif v.vai_tro in ("lecturer", "proctor"):
            if not v.ma_gv:
                raise du_lieu_sai("Tài khoản giảng viên / giám thị cần mã cán bộ")
            nd.giang_vien = GiangVien(ma_gv=v.ma_gv, ho_ten=v.ho_ten, bo_mon=v.bo_mon,
                                      la_truong_bo_mon=v.la_truong_bo_mon and v.vai_tro == "lecturer")
        self.repo.them(nd)
        try:
            await self.s.commit()
        except IntegrityError:
            await self.s.rollback()
            raise vi_pham("TRUNG", "Trùng tên đăng nhập, mã sinh viên hoặc mã cán bộ") from None  # ngoại lệ UC10
        await self.s.refresh(nd, ["sinh_vien", "giang_vien"])
        return nd

    async def sua(self, ma_nd: int, v: SuaNguoiDungVao, ma_nd_quan_tri: int) -> NguoiDung:
        nd = await self.thong_tin(ma_nd)
        quyen_cu = (nd.vai_tro, bool(nd.giang_vien and nd.giang_vien.la_truong_bo_mon))
        if ma_nd == ma_nd_quan_tri and (v.trang_thai == "KHOA" or (v.vai_tro and v.vai_tro != "admin")):
            # tránh hệ thống không còn quản trị viên
            raise vi_pham("UC10", "Quản trị viên không tự khóa hoặc tự bỏ vai trò admin của chính mình")
        if v.vai_tro and v.vai_tro != nd.vai_tro:
            # Đổi vai trò chỉ trong cùng nhóm hồ sơ (giảng viên ↔ giám thị) hoặc giữa các vai trò không có hồ sơ
            cu_gv, moi_gv = nd.vai_tro in ("lecturer", "proctor"), v.vai_tro in ("lecturer", "proctor")
            if nd.vai_tro == "student" or v.vai_tro == "student" or cu_gv != moi_gv:
                raise vi_pham("VAI_TRO", "Không đổi được giữa vai trò có hồ sơ khác nhau; hãy tạo tài khoản mới")
            nd.vai_tro = v.vai_tro
        if v.ho_ten:
            nd.ho_ten = v.ho_ten
        if v.email is not None:
            nd.email = v.email
        if v.mat_khau:
            nd.mat_khau_hash = hash_mat_khau(v.mat_khau)
        if v.la_truong_bo_mon is not None:
            if nd.giang_vien is None or nd.vai_tro != "lecturer":
                raise vi_pham("VAI_TRO", "Chỉ giảng viên mới đặt được cờ trưởng bộ môn")
            nd.giang_vien.la_truong_bo_mon = v.la_truong_bo_mon
        if v.trang_thai is not None:
            nd.trang_thai = v.trang_thai
        await self.s.commit()
        # Khóa có hiệu lực ngay với cả JWT đã cấp (danh sách thu hồi trong Redis, kiểm ở middleware)
        if nd.bi_khoa:
            await redis.set(f"khoa:{nd.ma_nd}", 1)
        else:
            await redis.delete(f"khoa:{nd.ma_nd}")
        if quyen_cu != (nd.vai_tro, bool(nd.giang_vien and nd.giang_vien.la_truong_bo_mon)):
            await redis.set(f"thu_hoi:{nd.ma_nd}", int(clock.now().timestamp()), ex=24 * 3600)
        return nd
