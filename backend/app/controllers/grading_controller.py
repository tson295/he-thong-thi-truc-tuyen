from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.deps import GiangVienDep, KhaoThiDep, NguoiDungHienTai, SinhVienDep
from app.schemas import ChamCauVao
from app.services.grading_service import GradingService

router = APIRouter(tags=["UC06 Chấm bài, UC09 Công bố kết quả"])


@router.get("/cham-bai/ca-thi", dependencies=[GiangVienDep])
async def ca_can_cham(s: AsyncSession = Depends(get_session)):
    return await GradingService(s).ca_can_cham()


@router.get("/ca-thi/{ma_ca}/bai-can-cham", dependencies=[GiangVienDep])
async def bai_can_cham(ma_ca: int, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).bai_can_cham(ma_ca)


@router.get("/bai-lam/{ma_bl}/chi-tiet", dependencies=[GiangVienDep])
async def chi_tiet(ma_bl: int, s: AsyncSession = Depends(get_session)):
    """Đáp án chỉ hiện cho giảng viên chấm (NFR02)."""
    return await GradingService(s).chi_tiet_bai(ma_bl)


@router.put("/tra-loi/{ma_tl}/diem", dependencies=[GiangVienDep])
async def cham_cau(ma_tl: int, v: ChamCauVao, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).cham_cau(ma_tl, v.diem, v.nhan_xet)


@router.post("/bai-lam/{ma_bl}/gui-diem", dependencies=[GiangVienDep])
async def gui_diem(ma_bl: int, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).gui_diem(ma_bl)


@router.get("/ca-thi/{ma_ca}/bang-diem", dependencies=[KhaoThiDep])
async def bang_diem(ma_ca: int, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).bang_diem(ma_ca)


@router.post("/ca-thi/{ma_ca}/cong-bo", dependencies=[KhaoThiDep])
async def cong_bo(ma_ca: int, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).cong_bo(ma_ca)


@router.get("/sinh-vien/ket-qua")
async def ket_qua(nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    return await GradingService(s).ket_qua_sinh_vien(nd.ma_sv)
