from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.db import get_session
from app.deps import GiangVienDep, NguoiDungHienTai, SinhVienDep
from app.schemas import PhucKhaoVao, XuLyPhucKhaoVao
from app.services.appeal_service import AppealService

router = APIRouter(tags=["UC07 Phúc khảo"])


@router.post("/bai-lam/{ma_bl}/phuc-khao", status_code=201)
async def gui(ma_bl: int, v: PhucKhaoVao, nd: NguoiDungHienTai = SinhVienDep, s: AsyncSession = Depends(get_session)):
    return P.phuc_khao(await AppealService(s).gui(nd.ma_sv, ma_bl, v.ly_do))


@router.get("/phuc-khao", dependencies=[GiangVienDep])
async def danh_sach(trangThai: str | None = None, s: AsyncSession = Depends(get_session)):
    return await AppealService(s).danh_sach(trangThai)


@router.post("/phuc-khao/{ma_pk}/xu-ly")
async def xu_ly(ma_pk: int, v: XuLyPhucKhaoVao, nd: NguoiDungHienTai = GiangVienDep,
                s: AsyncSession = Depends(get_session)):
    return P.phuc_khao(await AppealService(s).xu_ly(ma_pk, nd.ma_gv, v.phan_hoi, v.diem_moi))
