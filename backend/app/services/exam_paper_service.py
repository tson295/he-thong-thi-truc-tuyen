"""ExamPaperService — F02 Sinh đề theo ma trận, trộn mã đề (UC02); F03 Duyệt / trả đề (UC08)."""
import random
import uuid
from decimal import ROUND_DOWN, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.core.errors import cam, du_lieu_sai, khong_thay, vi_pham
from app.models import DeThi, DeThiCauHoi
from app.models.enums import TrangThaiDe as TD
from app.repositories.cau_hoi_repo import CauHoiRepository
from app.repositories.de_thi_repo import DeThiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.schemas import SinhDeVao

_rng = random.SystemRandom()


class ExamPaperService:
    def __init__(self, s: AsyncSession):
        self.s = s
        self.repo = DeThiRepository(s)
        self.cau_hoi = CauHoiRepository(s)
        self.hp = HocPhanRepository(s)

    # ---- UC02 ----
    async def sinh_de(self, ma_gv: str, v: SinhDeVao) -> list[DeThi]:
        """«include» Sinh đề theo ma trận. QT02: tổng số câu các ô = số câu của đề; trộn câu và đáp án."""
        if await self.hp.get(v.ma_hp) is None:
            raise khong_thay("Không thấy học phần")
        o_khoa = [(o.chuong, o.do_kho, o.loai) for o in v.ma_tran]
        if len(set(o_khoa)) != len(o_khoa):
            raise du_lieu_sai("Ma trận có ô trùng (cùng chương, độ khó, loại câu)")
        tong = sum(o.so_cau for o in v.ma_tran)
        if tong != v.so_cau:
            raise vi_pham("QT02", f"Tổng số câu trong ma trận ({tong}) phải bằng số câu của đề ({v.so_cau})")

        diem_mac_dinh = (Decimal(10) / v.so_cau).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        chon, thieu = [], []
        for o in v.ma_tran:
            if o.so_cau == 0:
                continue
            kho = await self.cau_hoi.loc(v.ma_hp, o.chuong, o.do_kho, o.loai)
            if len(kho) < o.so_cau:
                thieu.append({"chuong": o.chuong, "doKho": o.do_kho, "loai": o.loai, "can": o.so_cau, "co": len(kho)})
                continue
            diem = o.diem_moi_cau or diem_mac_dinh
            chon += [(ch, diem) for ch in _rng.sample(kho, o.so_cau)]
        if thieu:
            raise vi_pham("QT02", "Ngân hàng không đủ câu cho ma trận", thieu)

        ma_bo = uuid.uuid4().hex[:12]
        ds_de = []
        for i in range(v.so_ma_de):
            thu_tu = chon[:]
            _rng.shuffle(thu_tu)
            de = DeThi(ma_hp=v.ma_hp, ma_bo=ma_bo, ten=v.ten, ma_gv_tao=ma_gv, trang_thai=TD.NHAP,
                       thoi_luong_goi_y=v.thoi_luong_goi_y)
            for stt, (ch, diem) in enumerate(thu_tu, start=1):
                lc = [x.ma_lc for x in ch.lua_chon]
                _rng.shuffle(lc)
                de.cau_hoi.append(DeThiCauHoi(ma_ch=ch.ma_ch, thu_tu=stt, diem=diem, thu_tu_lua_chon=lc))
            self.repo.them(de)
            ds_de.append(de)
        await self.s.commit()
        return ds_de

    async def xem(self, ma_de: int) -> DeThi:
        de = await self.repo.get(ma_de)
        if de is None:
            raise khong_thay("Không thấy đề thi")
        return de

    async def danh_sach(self, trang_thai=None, ma_hp=None, ma_gv_tao=None) -> list[DeThi]:
        return await self.repo.loc(trang_thai, ma_hp, ma_gv_tao)

    async def _bo(self, ma_bo: str) -> list[DeThi]:
        ds = await self.repo.theo_bo(ma_bo)
        if not ds:
            raise khong_thay("Không thấy bộ đề")
        return ds

    async def _khong_bi_khoa(self, ds: list[DeThi]) -> None:
        if await self.repo.bi_khoa([d.ma_de for d in ds], clock.now()):
            raise vi_pham("QT01", "Đề đang dùng trong ca thi đã bắt đầu, đề bị khóa")

    async def gui_duyet(self, ma_bo: str, ma_gv: str) -> list[DeThi]:
        ds = await self._bo(ma_bo)
        if ds[0].ma_gv_tao != ma_gv:
            raise cam("Chỉ người tạo đề được gửi duyệt")
        if any(d.trang_thai != TD.NHAP for d in ds):
            raise vi_pham("QT01", "Chỉ gửi duyệt đề ở trạng thái Nháp")
        for d in ds:
            d.trang_thai, d.ly_do_tra_lai = TD.CHO_DUYET, None
        await self.s.commit()
        return ds

    async def xoa_nhap(self, ma_bo: str, ma_gv: str) -> None:
        """Đề bị trả lại → xóa bộ nháp rồi sinh lại theo ma trận đã sửa."""
        ds = await self._bo(ma_bo)
        if ds[0].ma_gv_tao != ma_gv:
            raise cam("Chỉ người tạo đề được xóa")
        if any(d.trang_thai != TD.NHAP for d in ds):
            raise vi_pham("QT01", "Chỉ xóa được đề ở trạng thái Nháp")
        for d in ds:
            await self.repo.xoa(d)
        await self.s.commit()

    # ---- UC08 ----
    async def duyet(self, ma_bo: str, ma_gv_duyet: str) -> list[DeThi]:
        ds = await self._bo(ma_bo)
        await self._khong_bi_khoa(ds)
        if any(d.trang_thai != TD.CHO_DUYET for d in ds):
            raise vi_pham("QT01", "Chỉ duyệt đề ở trạng thái Chờ duyệt")
        now = clock.now()
        for d in ds:
            d.trang_thai, d.ma_gv_duyet, d.ngay_duyet = TD.DA_DUYET, ma_gv_duyet, now
        await self.s.commit()
        return ds

    async def tra_lai(self, ma_bo: str, ma_gv_duyet: str, ly_do: str) -> list[DeThi]:
        if not ly_do.strip():
            raise du_lieu_sai("Trả lại đề phải ghi lý do")  # ngoại lệ UC08
        ds = await self._bo(ma_bo)
        await self._khong_bi_khoa(ds)
        if any(d.trang_thai != TD.CHO_DUYET for d in ds):
            raise vi_pham("QT01", "Chỉ trả lại đề ở trạng thái Chờ duyệt")
        for d in ds:
            d.trang_thai, d.ly_do_tra_lai, d.ma_gv_duyet = TD.NHAP, ly_do.strip(), ma_gv_duyet
        await self.s.commit()
        return ds
