from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.db import get_session
from app.deps import KhaoThiDep
from app.repositories.nguoi_dung_repo import NguoiDungRepository
from app.schemas import CaThiVao, GanDeVao, GanGiamThiVao, KyThiVao, SuaCaThiVao, ThemSinhVienVao
from app.services.schedule_service import ScheduleService

router = APIRouter(tags=["UC03 Tổ chức kỳ thi & ca thi"], dependencies=[KhaoThiDep])


@router.get("/ky-thi")
async def ds_ky_thi(s: AsyncSession = Depends(get_session)):
    return [P.ky_thi(k) for k in await ScheduleService(s).danh_sach_ky_thi()]


@router.post("/ky-thi", status_code=201)
async def tao_ky_thi(v: KyThiVao, s: AsyncSession = Depends(get_session)):
    return P.ky_thi(await ScheduleService(s).tao_ky_thi(v.ten_ky, v.hoc_ky))


@router.get("/ky-thi/{ma_ky}/ca-thi")
async def ds_ca(ma_ky: int, s: AsyncSession = Depends(get_session)):
    return [P.ca_thi(c) for c in await ScheduleService(s).ca_theo_ky(ma_ky)]


@router.post("/ky-thi/{ma_ky}/ca-thi", status_code=201)
async def tao_ca(ma_ky: int, v: CaThiVao, s: AsyncSession = Depends(get_session)):
    return P.ca_thi(await ScheduleService(s).tao_ca(ma_ky, v))


@router.get("/giam-thi")
async def ds_giam_thi(s: AsyncSession = Depends(get_session)):
    return [P.giang_vien(g) for g in await NguoiDungRepository(s).giang_vien_theo_vai_tro("proctor")]


@router.get("/ca-thi/{ma_ca}")
async def chi_tiet(ma_ca: int, s: AsyncSession = Depends(get_session)):
    ct = await ScheduleService(s).chi_tiet(ma_ca)
    return {**P.ca_thi(ct["ca"]), "deThi": [P.de_thi(d) for d in ct["deThi"]],
            "giamThi": [P.giang_vien(g) for g in ct["giamThi"]], "sinhVien": [P.sinh_vien(x) for x in ct["sinhVien"]]}


@router.patch("/ca-thi/{ma_ca}")
async def sua_ca(ma_ca: int, v: SuaCaThiVao, s: AsyncSession = Depends(get_session)):
    return P.ca_thi(await ScheduleService(s).sua_ca(ma_ca, v))


@router.post("/ca-thi/{ma_ca}/de-thi")
async def gan_de(ma_ca: int, v: GanDeVao, s: AsyncSession = Depends(get_session)):
    return {"dsMaDe": await ScheduleService(s).gan_de(ma_ca, v.ds_ma_de)}


@router.delete("/ca-thi/{ma_ca}/de-thi/{ma_de}", status_code=204)
async def go_de(ma_ca: int, ma_de: int, s: AsyncSession = Depends(get_session)):
    await ScheduleService(s).go_de(ma_ca, ma_de)


@router.post("/ca-thi/{ma_ca}/giam-thi")
async def gan_giam_thi(ma_ca: int, v: GanGiamThiVao, s: AsyncSession = Depends(get_session)):
    return {"dsMaGV": await ScheduleService(s).gan_giam_thi(ma_ca, v.ds_ma_gv)}


@router.delete("/ca-thi/{ma_ca}/giam-thi/{ma_gv}", status_code=204)
async def bo_giam_thi(ma_ca: int, ma_gv: str, s: AsyncSession = Depends(get_session)):
    await ScheduleService(s).bo_giam_thi(ma_ca, ma_gv)


@router.post("/ca-thi/{ma_ca}/sinh-vien")
async def them_sv(ma_ca: int, v: ThemSinhVienVao, s: AsyncSession = Depends(get_session)):
    return await ScheduleService(s).them_sinh_vien(ma_ca, v.ds_ma_sv)


@router.post("/ca-thi/{ma_ca}/sinh-vien/import")
async def nhap_sv(ma_ca: int, s: AsyncSession = Depends(get_session)):
    return await ScheduleService(s).nhap_tu_dao_tao(ma_ca)


@router.delete("/ca-thi/{ma_ca}/sinh-vien/{ma_sv}", status_code=204)
async def xoa_sv(ma_ca: int, ma_sv: str, s: AsyncSession = Depends(get_session)):
    await ScheduleService(s).xoa_sinh_vien(ma_ca, ma_sv)


@router.post("/ca-thi/{ma_ca}/cong-bo-lich")
async def cong_bo_lich(ma_ca: int, s: AsyncSession = Depends(get_session)):
    return P.ca_thi(await ScheduleService(s).cong_bo_lich(ma_ca))
