"""GradingService — F11 Chấm điểm (UC06), F12 Công bố điểm (UC09).

Gói Kết quả «use» Phòng thi: lấy bài làm đã nộp. Đáp án chỉ hiện cho giảng viên chấm (NFR02).
"""
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.email import IEmailService, email_service
from app.adapters.training import DiemDTO, ITrainingSystem, training_system
from app.config import settings
from app.core import clock
from app.core.errors import khong_thay, vi_pham
from app.grading.diem import TongHop, cham_bai, tinh_diem_cuoi
from app.grading.registry import lay_bo_cham
from app.models import BaiLam
from app.models.bai_lam import DA_NOP_TRO_DI, DANG_THI
from app.models.enums import TrangThaiBaiLam as TT
from app.repositories.bai_lam_repo import BaiLamRepository
from app.repositories.ca_thi_repo import CaThiRepository
from app.repositories.de_thi_repo import DeThiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.repositories.nguoi_dung_repo import NguoiDungRepository
from app.repositories.phuc_khao_repo import PhucKhaoRepository


class GradingService:
    def __init__(self, s: AsyncSession, dao_tao: ITrainingSystem = training_system,
                 email: IEmailService = email_service):
        self.s = s
        self.bai_lam = BaiLamRepository(s)
        self.ca = CaThiRepository(s)
        self.de = DeThiRepository(s)
        self.hp = HocPhanRepository(s)
        self.nd = NguoiDungRepository(s)
        self.phuc_khao = PhucKhaoRepository(s)
        self.dao_tao, self.email = dao_tao, email

    # ---- tính điểm ----
    async def tong_hop(self, bl: BaiLam) -> TongHop:
        cau = await self.de.cau_de_cham(bl.ma_de)
        tl = {t.ma_ch: t.noi_dung for t in bl.tra_loi}
        da_cham = {t.ma_ch: t.diem for t in bl.tra_loi}
        return cham_bai(cau, tl, da_cham)

    async def diem_cuoi(self, bl: BaiLam, th: TongHop) -> Decimal:
        ca = await self.ca.get(bl.ma_ca)
        hp = await self.hp.get(ca.ma_hp)
        return tinh_diem_cuoi(th, hp.ty_le_trac_nghiem)

    # ---- UC06 ----
    async def ca_can_cham(self) -> list[dict]:
        ten_hp = {h.ma_hp: h.ten_hp for h in await self.hp.tat_ca()}
        ket_qua = []
        for trang_thai in ("DANG_THI", "DA_KET_THUC"):
            for ca in await self.ca.theo_trang_thai(trang_thai):
                cho = await self.bai_lam.theo_ca_trang_thai(ca.ma_ca, [TT.DA_NOP])
                if cho:
                    ket_qua.append({"maCa": ca.ma_ca, "maHP": ca.ma_hp, "tenHP": ten_hp.get(ca.ma_hp),
                                    "batDau": ca.bat_dau, "phong": ca.phong, "soBaiChoCham": len(cho)})
        return ket_qua

    async def bai_can_cham(self, ma_ca: int) -> list[dict]:
        if await self.ca.get(ma_ca) is None:
            raise khong_thay("Không thấy ca thi")
        ket_qua = []
        for bl in await self.bai_lam.theo_ca_trang_thai(ma_ca, [TT.DA_NOP]):
            th = await self.tong_hop(bl)
            ket_qua.append({"maBL": bl.ma_bl, "maSV": bl.ma_sv, "maDe": bl.ma_de, "nopLuc": bl.nop_luc,
                            "diemTracNghiem": float(th.diem_tn),
                            "soCauChoCham": sum(1 for d in th.diem_tung_cau.values() if d is None)})
        return ket_qua

    async def _bai(self, ma_bl: int, khoa: bool = False) -> BaiLam:
        bl = await self.bai_lam.tim_theo_ma(ma_bl, khoa=khoa)
        if bl is None:
            raise khong_thay("Không thấy bài làm")
        return bl

    async def chi_tiet_bai(self, ma_bl: int) -> dict:
        """Cho giảng viên chấm: câu hỏi, đáp án đúng, câu trả lời của SV, điểm từng câu."""
        bl = await self._bai(ma_bl)
        if bl.trang_thai not in DA_NOP_TRO_DI:
            raise vi_pham("TRANG_THAI", "Bài chưa nộp", {"trangThai": bl.trang_thai})
        de = await self.de.get(bl.ma_de)
        tl = {t.ma_ch: t for t in bl.tra_loi}
        cau = []
        for dch in de.cau_hoi:
            ch, t = dch.cau_hoi, tl.get(dch.ma_ch)
            bo = lay_bo_cham(ch.loai)
            theo_ma = {lc.ma_lc: lc for lc in ch.lua_chon}
            thu_tu = [m for m in (dch.thu_tu_lua_chon or theo_ma) if m in theo_ma]  # thứ tự SV thấy trong mã đề
            cau.append({
                "maCH": ch.ma_ch, "thuTu": dch.thu_tu, "noiDung": ch.noi_dung, "loai": ch.loai,
                "diemToiDa": float(dch.diem), "tuCham": bo.tu_cham,
                "luaChon": [{"maLC": m, "noiDung": theo_ma[m].noi_dung, "laDapAn": theo_ma[m].la_dap_an} for m in thu_tu],
                "maTL": t.ma_tl if t else None, "traLoi": t.noi_dung if t else None,
                "diem": float(t.diem) if t and t.diem is not None else None, "nhanXet": t.nhan_xet if t else None,
            })
        pk = await self.phuc_khao.theo_bai_lam(ma_bl)
        return {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "maCa": bl.ma_ca, "maDe": bl.ma_de, "trangThai": bl.trang_thai,
                "diemTracNghiem": _f(bl.diem_trac_nghiem), "diemTuLuan": _f(bl.diem_tu_luan), "diem": _f(bl.diem),
                "cauHoi": cau, "phucKhao": {"maPK": pk.ma_pk, "lyDo": pk.ly_do, "trangThai": pk.trang_thai} if pk else None}

    async def cham_cau(self, ma_tl: int, diem: Decimal, nhan_xet: str | None) -> dict:
        tl = await self.bai_lam.tra_loi(ma_tl)
        if tl is None:
            raise khong_thay("Không thấy câu trả lời")
        bl = await self._bai(tl.ma_bl, khoa=True)
        if bl.trang_thai not in (TT.DA_NOP, TT.DANG_PHUC_KHAO):
            raise vi_pham("TRANG_THAI", "Chỉ chấm bài Đã nộp hoặc Đang phúc khảo; điểm đã công bố chỉ đổi qua phúc khảo")
        de = await self.de.get(bl.ma_de)
        dch = next((d for d in de.cau_hoi if d.ma_ch == tl.ma_ch), None)
        if lay_bo_cham(dch.cau_hoi.loai).tu_cham:
            raise vi_pham("TU_CHAM", "Câu này do hệ thống tự chấm")
        if diem > dch.diem:
            raise vi_pham("DIEM", f"Điểm vượt thang điểm câu ({dch.diem})")  # ngoại lệ UC06
        tl.diem, tl.nhan_xet = diem, nhan_xet
        await self.s.commit()
        return {"maTL": tl.ma_tl, "diem": float(tl.diem), "nhanXet": tl.nhan_xet}

    async def gui_diem(self, ma_bl: int) -> dict:
        """Đủ điểm tự luận → tính điểm cuối theo tỷ lệ → Đã chấm."""
        bl = await self._bai(ma_bl, khoa=True)
        if bl.trang_thai != TT.DA_NOP:
            raise vi_pham("TRANG_THAI", "Chỉ gửi điểm cho bài Đã nộp", {"trangThai": bl.trang_thai})
        th = await self.tong_hop(bl)
        if th.con_cho_gv:
            raise vi_pham("CHUA_CHAM_XONG", "Còn câu tự luận chưa chấm")
        bl.ghi_diem_tam(th.diem_tn, th.diem_tl)
        bl.cham_xong(await self.diem_cuoi(bl, th))
        await self.s.commit()
        return {"maBL": bl.ma_bl, "trangThai": bl.trang_thai, "diem": float(bl.diem)}

    # ---- UC09 ----
    async def bang_diem(self, ma_ca: int) -> dict:
        ca = await self.ca.get(ma_ca)
        if ca is None:
            raise khong_thay("Không thấy ca thi")
        sv = {s.ma_sv: s for s in await self.ca.sinh_vien_cua_ca(ma_ca)}
        bai = await self.bai_lam.theo_ca(ma_ca)
        dong = [{"maBL": b.ma_bl, "maSV": b.ma_sv, "hoTen": sv[b.ma_sv].ho_ten if b.ma_sv in sv else None,
                 "trangThai": b.trang_thai, "maDe": b.ma_de, "diemTracNghiem": _f(b.diem_trac_nghiem),
                 "diemTuLuan": _f(b.diem_tu_luan), "diem": _f(b.diem), "soLanViPham": b.so_lan_vi_pham}
                for b in bai]
        return {"maCa": ma_ca, "daCongBo": ca.da_cong_bo_diem, "ngayCongBo": ca.ngay_cong_bo_diem,
                "coTheCongBo": not ca.da_cong_bo_diem and all(b.trang_thai not in (TT.DA_NOP, TT.CHO_VAO_THI, *DANG_THI)
                                                              for b in bai) and clock.now() >= ca.ket_thuc,
                "bangDiem": dong}

    async def cong_bo(self, ma_ca: int) -> dict:
        ca = await self.ca.get(ma_ca, khoa=True)
        if ca is None:
            raise khong_thay("Không thấy ca thi")
        if ca.da_cong_bo_diem:
            raise vi_pham("DA_CONG_BO", "Ca thi đã công bố điểm")
        bai = await self.bai_lam.theo_ca(ma_ca)
        if clock.now() < ca.ket_thuc or any(b.trang_thai in (TT.CHO_VAO_THI, *DANG_THI) for b in bai):
            raise vi_pham("CHUA_KET_THUC", "Ca thi chưa kết thúc")
        chua_cham = [b.ma_sv for b in bai if b.trang_thai == TT.DA_NOP]
        if chua_cham:
            raise vi_pham("CHUA_CHAM_XONG", f"Còn {len(chua_cham)} bài chưa chấm", chua_cham)  # ngoại lệ UC09
        for b in bai:
            if b.trang_thai == TT.DA_CHAM:
                b.cong_bo()
        ca.da_cong_bo_diem, ca.ngay_cong_bo_diem = True, clock.now()
        await self.s.commit()
        await self.dao_tao.day_diem(ma_ca, [DiemDTO(b.ma_sv, _f(b.diem), b.trang_thai) for b in bai])
        await self.email.bao_co_ket_qua(ma_ca, await self.nd.email_sinh_vien([b.ma_sv for b in bai]))
        return {"maCa": ma_ca, "soBaiCongBo": sum(1 for b in bai if b.trang_thai == TT.DA_CONG_BO),
                "ngayCongBo": ca.ngay_cong_bo_diem}

    async def ket_qua_sinh_vien(self, ma_sv: str) -> list[dict]:
        ten_hp = {h.ma_hp: h.ten_hp for h in await self.hp.tat_ca()}
        ket_qua = []
        for bl in await self.bai_lam.theo_sinh_vien(ma_sv):
            ca = await self.ca.get(bl.ma_ca)
            if not ca.da_cong_bo_diem:
                continue
            pk = await self.phuc_khao.theo_bai_lam(bl.ma_bl)
            han = ca.ngay_cong_bo_diem + timedelta(days=settings.phuc_khao_ngay)
            ket_qua.append({
                "maBL": bl.ma_bl, "maCa": ca.ma_ca, "maHP": ca.ma_hp, "tenHP": ten_hp.get(ca.ma_hp),
                "batDau": ca.bat_dau, "trangThai": bl.trang_thai, "diemTracNghiem": _f(bl.diem_trac_nghiem),
                "diemTuLuan": _f(bl.diem_tu_luan), "diem": _f(bl.diem), "ngayCongBo": ca.ngay_cong_bo_diem,
                "hanPhucKhao": han,
                "coThePhucKhao": pk is None and bl.trang_thai == TT.DA_CONG_BO and clock.now() <= han,
                "phucKhao": None if pk is None else {
                    "maPK": pk.ma_pk, "lyDo": pk.ly_do, "trangThai": pk.trang_thai, "diemCu": _f(pk.diem_cu),
                    "diemMoi": _f(pk.diem_moi), "phanHoi": pk.phan_hoi, "guiLuc": pk.gui_luc, "xuLyLuc": pk.xu_ly_luc},
            })
        return ket_qua


def _f(d: Decimal | None) -> float | None:
    return float(d) if d is not None else None
