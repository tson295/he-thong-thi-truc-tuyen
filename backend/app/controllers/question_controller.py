from fastapi import APIRouter, Depends, File, Response, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.db import get_session
from app.deps import GiangVienDep, NguoiDungHienTai, nguoi_dung_hien_tai
from app.grading.registry import cac_loai
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.schemas import CauHoiVao
from app.services.question_service import QuestionService

router = APIRouter(tags=["UC01 Ngân hàng câu hỏi"])


@router.get("/hoc-phan", dependencies=[Depends(nguoi_dung_hien_tai)])
async def hoc_phan(s: AsyncSession = Depends(get_session)):
    return [{"maHP": h.ma_hp, "tenHP": h.ten_hp, "tyLeTracNghiem": float(h.ty_le_trac_nghiem)}
            for h in await HocPhanRepository(s).tat_ca()]


@router.get("/loai-cau-hoi", dependencies=[Depends(nguoi_dung_hien_tai)])
async def loai_cau_hoi():
    return [{"loai": b.loai, "tenHienThi": b.ten_hien_thi, "tuCham": b.tu_cham, "phan": b.phan} for b in cac_loai()]


@router.get("/hoc-phan/{ma_hp}/cau-hoi", dependencies=[GiangVienDep])
async def danh_sach(ma_hp: str, chuong: int | None = None, doKho: str | None = None, loai: str | None = None,
                    s: AsyncSession = Depends(get_session)):
    return [P.cau_hoi(c) for c in await QuestionService(s).danh_sach(ma_hp, chuong, doKho, loai)]


@router.post("/hoc-phan/{ma_hp}/cau-hoi", status_code=201)
async def them(ma_hp: str, v: CauHoiVao, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    return P.cau_hoi(await QuestionService(s).them(ma_hp, nd.ma_gv, v))


@router.put("/cau-hoi/{ma_ch}")
async def sua(ma_ch: int, v: CauHoiVao, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    return P.cau_hoi(await QuestionService(s).sua(ma_ch, nd.ma_gv, v))


@router.delete("/cau-hoi/{ma_ch}", status_code=204)
async def an(ma_ch: int, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    await QuestionService(s).an(ma_ch, nd.ma_gv)


@router.get("/cau-hoi/file-mau", dependencies=[GiangVienDep])
async def file_mau():
    return Response(QuestionService.file_mau(), headers={"Content-Disposition": 'attachment; filename="mau-cau-hoi.xlsx"'},
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.post("/hoc-phan/{ma_hp}/cau-hoi/import")
async def nhap(ma_hp: str, file: UploadFile = File(...), nd: NguoiDungHienTai = GiangVienDep,
               s: AsyncSession = Depends(get_session)):
    return await QuestionService(s).nhap_excel(ma_hp, nd.ma_gv, await file.read())


@router.get("/hoc-phan/{ma_hp}/thong-ke-cau-hoi", dependencies=[GiangVienDep])
async def thong_ke(ma_hp: str, s: AsyncSession = Depends(get_session)):
    return await QuestionService(s).thong_ke(ma_hp)
