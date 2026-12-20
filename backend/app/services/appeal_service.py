"""AppealService — F13 Phúc khảo (UC07). QT08: trong 3 ngày kể từ khi công bố, mỗi bài 1 lần;
điểm mới thay điểm cũ và lưu lịch sử (diemCu, diemMoi ở PhucKhao)."""
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.training import DiemDTO, ITrainingSystem, training_system
from app.config import settings
from app.core import clock
from app.core.errors import cam, khong_thay, vi_pham
from app.models import PhucKhao
from app.models.enums import TrangThaiBaiLam as TT, TrangThaiPhucKhao as TPK
from app.repositories.bai_lam_repo import BaiLamRepository
from app.repositories.ca_thi_repo import CaThiRepository
from app.repositories.phuc_khao_repo import PhucKhaoRepository
from app.services.grading_service import GradingService


class AppealService:
    def __init__(self, s: AsyncSession, dao_tao: ITrainingSystem = training_system):
        self.s = s
        self.repo = PhucKhaoRepository(s)
        self.bai_lam = BaiLamRepository(s)
        self.ca = CaThiRepository(s)
        self.cham = GradingService(s)
        self.dao_tao = dao_tao

    async def gui(self, ma_sv: str, ma_bl: int, ly_do: str) -> PhucKhao:
        bl = await self.bai_lam.tim_theo_ma(ma_bl, khoa=True)
        if bl is None:
            raise khong_thay("Không thấy bài làm")
        if bl.ma_sv != ma_sv:
            raise cam("Không phải bài làm của bạn")
        if await self.repo.theo_bai_lam(ma_bl):
            raise vi_pham("QT08", "Mỗi bài chỉ được phúc khảo 1 lần")
        if bl.trang_thai != TT.DA_CONG_BO:
            raise vi_pham("TRANG_THAI", "Chỉ phúc khảo bài đã công bố điểm")
        ca = await self.ca.get(bl.ma_ca)
        if clock.now() > ca.ngay_cong_bo_diem + timedelta(days=settings.phuc_khao_ngay):
            raise vi_pham("QT08", f"Đã quá {settings.phuc_khao_ngay} ngày kể từ khi công bố điểm")
        pk = PhucKhao(ma_bl=ma_bl, ly_do=ly_do, trang_thai=TPK.CHO_XU_LY, diem_cu=bl.diem, gui_luc=clock.now())
        self.repo.them(pk)
        bl.gui_phuc_khao()
        try:
            await self.s.commit()
        except IntegrityError:  # UQ(maBL) chặn gửi trùng đồng thời
            await self.s.rollback()
            raise vi_pham("QT08", "Mỗi bài chỉ được phúc khảo 1 lần") from None
        return pk

    async def danh_sach(self, trang_thai: str | None) -> list[dict]:
        ket_qua = []
        for pk in await self.repo.loc(trang_thai):
            bl = await self.bai_lam.tim_theo_ma(pk.ma_bl)
            ca = await self.ca.get(bl.ma_ca)
            ket_qua.append({"maPK": pk.ma_pk, "maBL": pk.ma_bl, "maSV": bl.ma_sv, "maCa": bl.ma_ca, "maHP": ca.ma_hp,
                            "lyDo": pk.ly_do, "trangThai": pk.trang_thai, "diemCu": _f(pk.diem_cu),
                            "diemMoi": _f(pk.diem_moi), "phanHoi": pk.phan_hoi, "guiLuc": pk.gui_luc,
                            "xuLyLuc": pk.xu_ly_luc,
                            "hanXuLy": pk.gui_luc + timedelta(days=7)})  # KPI: ≤ 5 ngày làm việc
        return ket_qua

    async def xu_ly(self, ma_pk: int, ma_gv: str, phan_hoi: str, diem_moi: Decimal | None) -> PhucKhao:
        """GV chấm lại (sửa điểm câu tự luận qua UC06 hoặc nhập điểm mới) → cập nhật điểm, lưu lịch sử."""
        pk = await self.repo.get(ma_pk, khoa=True)
        if pk is None:
            raise khong_thay("Không thấy đơn phúc khảo")
        if pk.trang_thai != TPK.CHO_XU_LY:
            raise vi_pham("QT08", "Đơn đã được xử lý")
        bl = await self.bai_lam.tim_theo_ma(pk.ma_bl, khoa=True)
        if diem_moi is None:
            th = await self.cham.tong_hop(bl)
            if th.con_cho_gv:
                raise vi_pham("CHUA_CHAM_XONG", "Còn câu tự luận chưa có điểm")
            bl.ghi_diem_tam(th.diem_tn, th.diem_tl)
            diem_moi = await self.cham.diem_cuoi(bl, th)
        bl.cap_nhat_phuc_khao(diem_moi)  # Đang phúc khảo → Đã công bố, điểm mới thay điểm cũ
        pk.diem_moi, pk.phan_hoi, pk.ma_gv_xu_ly = diem_moi, phan_hoi, ma_gv
        pk.trang_thai, pk.xu_ly_luc = TPK.DA_XU_LY, clock.now()
        await self.s.commit()
        await self.dao_tao.day_diem(bl.ma_ca, [DiemDTO(bl.ma_sv, float(bl.diem), bl.trang_thai)])
        return pk


def _f(d):
    return float(d) if d is not None else None
