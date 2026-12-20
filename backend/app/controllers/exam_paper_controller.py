from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.controllers import presenters as P
from app.core.errors import cam
from app.db import get_session
from app.deps import GiangVienDep, NguoiDungHienTai, TruongBoMonDep, can_vai_tro
from app.schemas import SinhDeVao, TraLaiVao
from app.services.exam_paper_service import ExamPaperService

router = APIRouter(tags=["UC02 Tạo đề, UC08 Duyệt đề"])


@router.post("/de-thi/sinh", status_code=201)
async def sinh(v: SinhDeVao, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    return P.bo_de(await ExamPaperService(s).sinh_de(nd.ma_gv, v))


@router.get("/de-thi")
async def danh_sach(trangThai: str | None = None, maHP: str | None = None, cuaToi: bool = False,
                    nd: NguoiDungHienTai = Depends(can_vai_tro("lecturer", "officer")),
                    s: AsyncSession = Depends(get_session)):
    if nd.vai_tro == "officer":  # khảo thí chỉ xem đề đã duyệt để gán cho ca (QT01)
        trangThai = "DA_DUYET"
    elif trangThai == "CHO_DUYET" and not cuaToi and not nd.la_truong_bo_mon:
        raise cam("Chỉ trưởng bộ môn xem danh sách đề chờ duyệt")
    ds = await ExamPaperService(s).danh_sach(trangThai, maHP, nd.ma_gv if cuaToi else None)
    return [P.de_thi(d) for d in ds]


@router.get("/de-thi/{ma_de}", dependencies=[GiangVienDep])
async def xem(ma_de: int, s: AsyncSession = Depends(get_session)):
    """Xem trước có đáp án — chỉ giảng viên, trưởng bộ môn."""
    return P.de_thi(await ExamPaperService(s).xem(ma_de), chi_tiet=True)


@router.post("/de-thi/bo/{ma_bo}/gui-duyet")
async def gui_duyet(ma_bo: str, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    return P.bo_de(await ExamPaperService(s).gui_duyet(ma_bo, nd.ma_gv))


@router.delete("/de-thi/bo/{ma_bo}", status_code=204)
async def xoa(ma_bo: str, nd: NguoiDungHienTai = GiangVienDep, s: AsyncSession = Depends(get_session)):
    await ExamPaperService(s).xoa_nhap(ma_bo, nd.ma_gv)


@router.post("/de-thi/bo/{ma_bo}/duyet")
async def duyet(ma_bo: str, nd: NguoiDungHienTai = TruongBoMonDep, s: AsyncSession = Depends(get_session)):
    return P.bo_de(await ExamPaperService(s).duyet(ma_bo, nd.ma_gv))


@router.post("/de-thi/bo/{ma_bo}/tra-lai")
async def tra_lai(ma_bo: str, v: TraLaiVao, nd: NguoiDungHienTai = TruongBoMonDep,
                  s: AsyncSession = Depends(get_session)):
    return P.bo_de(await ExamPaperService(s).tra_lai(ma_bo, nd.ma_gv, v.ly_do))
