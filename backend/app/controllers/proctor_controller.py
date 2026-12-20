from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.db import get_session
from app.deps import GiamThiDep, NguoiDungHienTai
from app.schemas import CanhCaoVao, CongGioVao, DinhChiVao
from app.services.proctor_service import ProctorService

router = APIRouter(tags=["UC05 Giám sát ca thi"])


@router.get("/giam-thi/ca-thi")
async def ca_cua_toi(nd: NguoiDungHienTai = GiamThiDep, s: AsyncSession = Depends(get_session)):
    return await ProctorService(s).ca_cua_toi(nd.ma_gv)


@router.get("/ca-thi/{ma_ca}/phien")
async def phien(ma_ca: int, nd: NguoiDungHienTai = GiamThiDep, s: AsyncSession = Depends(get_session)):
    return await ProctorService(s).danh_sach_phien(ma_ca, nd.ma_gv)


@router.get("/bai-lam/{ma_bl}/su-kien")
async def su_kien(ma_bl: int, nd: NguoiDungHienTai = GiamThiDep, s: AsyncSession = Depends(get_session)):
    return [P.su_kien(x) for x in await ProctorService(s).su_kien_cua_bai(ma_bl, nd.ma_gv)]


@router.post("/bai-lam/{ma_bl}/canh-cao")
async def canh_cao(ma_bl: int, v: CanhCaoVao, nd: NguoiDungHienTai = GiamThiDep,
                   s: AsyncSession = Depends(get_session)):
    return await ProctorService(s).canh_cao(ma_bl, nd.ma_gv, v.noi_dung)


@router.post("/bai-lam/{ma_bl}/cong-gio")
async def cong_gio(ma_bl: int, v: CongGioVao, nd: NguoiDungHienTai = GiamThiDep,
                   s: AsyncSession = Depends(get_session)):
    return await ProctorService(s).cong_gio(ma_bl, nd.ma_gv, v.phut, v.ly_do)


@router.post("/bai-lam/{ma_bl}/dinh-chi")
async def dinh_chi(ma_bl: int, v: DinhChiVao, xacNhan: bool = False, nd: NguoiDungHienTai = GiamThiDep,
                   s: AsyncSession = Depends(get_session)):
    """Hai bước: gọi không có xacNhan=true chỉ trả yêu cầu xác nhận, chưa đình chỉ."""
    if not xacNhan:
        await ProctorService(s)._bai_trong_ca_cua_toi(ma_bl, nd.ma_gv)
        return {"canXacNhan": True, "thongDiep": "Gửi lại với ?xacNhan=true để đình chỉ. Bài sẽ bị khóa, không chấm."}
    return await ProctorService(s).dinh_chi(ma_bl, nd.ma_gv, v.ly_do)
