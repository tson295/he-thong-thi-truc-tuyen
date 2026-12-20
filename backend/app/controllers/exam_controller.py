"""ExamController — điều phối UC04, phân quyền [S19, S23]. Quy tắc nằm ở ExamService."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import NguoiDungHienTai, SinhVienDep, session_id
from app.schemas import SuKienVao, TraLoiVao
from app.services.exam_service import ExamService
from app.services.proctor_service import ProctorService

router = APIRouter(tags=["UC04 Làm bài thi trực tuyến"])


@router.get("/sinh-vien/lich-thi")
async def lich_thi(nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    return await ExamService(s).lich_thi(nd.ma_sv)


@router.get("/ca-thi/{ma_ca}/phong-thi")
async def mo_phong_thi(ma_ca: int, nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    """SSD 1: moPhongThi(maCa) → quy chế, thông tin ca."""
    return await ExamService(s).mo_phong_thi(nd.ma_sv, ma_ca)


@router.post("/ca-thi/{ma_ca}/bai-lam")
async def bat_dau_lam_bai(ma_ca: int, sid: str = Depends(session_id), nd: NguoiDungHienTai = SinhVienDep,
                          s: AsyncSession = Depends(get_session)):
    """SSD 2: batDauLamBai(maCa) → maBL, đề (không kèm đáp án), hanNop."""
    return await ExamService(s).bat_dau_lam_bai(nd.ma_sv, ma_ca, sid)


@router.put("/bai-lam/{ma_bl}/tra-loi/{ma_ch}")
async def luu_tra_loi(ma_bl: int, ma_ch: int, v: TraLoiVao, sid: str = Depends(session_id),
                      nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    """SSD 3: luuTraLoi(maBL, maCau, traLoi) → thời điểm đã lưu."""
    return await ExamService(s).luu_tra_loi(nd.ma_sv, ma_bl, ma_ch, v.noi_dung, sid)


@router.post("/bai-lam/{ma_bl}/su-kien")
async def ghi_su_kien(ma_bl: int, v: SuKienVao, sid: str = Depends(session_id),
                      nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    """SSD 4: ghiSuKien(maBL, loai) → số lần vi phạm (F08 thuộc ProctorService)."""
    return await ProctorService(s).ghi_su_kien(nd.ma_sv, ma_bl, v.loai, sid)


@router.post("/bai-lam/{ma_bl}/nop")
async def nop_bai(ma_bl: int, sid: str = Depends(session_id), nd: NguoiDungHienTai = SinhVienDep,
                  s: AsyncSession = Depends(get_session)):
    """SSD 5: nopBai(maBL) → "Đã nộp", điểm trắc nghiệm. Idempotent."""
    return await ExamService(s).nop_bai(ma_bl, nd.ma_sv, sid)
