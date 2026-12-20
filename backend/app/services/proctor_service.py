"""ProctorService — F08 Ghi sự kiện bất thường, F09 Theo dõi ca thi, F10 Xử lý vi phạm (UC04 4b, UC05).

Gói Giám sát «use» Phòng thi: đọc trạng thái phiên, sự kiện của bài làm.
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core import clock
from app.core.errors import cam, khong_thay, vi_pham
from app.models import SuKienViPham, TraLoi
from app.models.bai_lam import DANG_THI
from app.redis_client import redis
from app.repositories.answer_cache import answer_cache
from app.repositories.bai_lam_repo import BaiLamRepository
from app.repositories.ca_thi_repo import CaThiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.repositories.phien_cache import phien_cache
from app.repositories.su_kien_repo import SuKienViPhamRepository
from app.services.exam_service import ExamService
from app.ws.hub import hub, phong_bai_lam, phong_giam_thi


class ProctorService:
    def __init__(self, s: AsyncSession):
        self.s = s
        self.bai_lam = BaiLamRepository(s)
        self.ca = CaThiRepository(s)
        self.hp = HocPhanRepository(s)
        self.su_kien = SuKienViPhamRepository(s)
        self.phong_thi = ExamService(s)

    # ---- F08: ghiSuKien(maBL, loai) — SSD thao tác 4 ----
    async def ghi_su_kien(self, ma_sv: str, ma_bl: int, loai: str, session_id: str) -> dict:
        """QT07: mọi lần rời tab / thoát toàn màn hình đều được ghi; từ lần thứ 3 báo giám thị."""
        bl = await self.phong_thi.bai_dang_lam(ma_bl, ma_sv, session_id)
        self.su_kien.them(SuKienViPham(ma_bl=ma_bl, loai=loai, thoi_diem=clock.now()))
        so_lan = await self.bai_lam.tang_vi_pham(ma_bl)
        await self.s.commit()
        du_lieu = {"maBL": ma_bl, "maSV": ma_sv, "loai": loai, "soLanViPham": so_lan}
        await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat", du_lieu)
        if so_lan >= settings.canh_bao_tu_lan:
            await hub.phat(phong_giam_thi(bl.ma_ca), "vi-pham.canh-bao", du_lieu)
        return {"soLanViPham": so_lan, "baoGiamThi": so_lan >= settings.canh_bao_tu_lan}

    # ---- F09: theo dõi ca thi ----
    async def ca_cua_toi(self, ma_gv: str) -> list[dict]:
        ten_hp = {h.ma_hp: h.ten_hp for h in await self.hp.tat_ca()}
        return [{"maCa": c.ma_ca, "maHP": c.ma_hp, "tenHP": ten_hp.get(c.ma_hp), "batDau": c.bat_dau,
                 "thoiLuong": c.thoi_luong, "phong": c.phong, "trangThai": c.trang_thai,
                 "soSinhVien": await self.ca.dem_sinh_vien(c.ma_ca)}
                for c in await self.ca.cua_giam_thi(ma_gv)]

    async def kiem_tra_phan_cong(self, ma_ca: int, ma_gv: str) -> None:
        if await self.ca.get(ma_ca) is None:
            raise khong_thay("Không thấy ca thi")
        if not await self.ca.la_giam_thi(ma_ca, ma_gv):
            raise cam("Bạn không được phân công coi ca thi này")  # ngoại lệ UC05

    async def danh_sach_phien(self, ma_ca: int, ma_gv: str) -> dict:
        await self.kiem_tra_phan_cong(ma_ca, ma_gv)
        ca = await self.ca.get(ma_ca)
        sv = {s.ma_sv: s for s in await self.ca.sinh_vien_cua_ca(ma_ca)}
        bai = {b.ma_sv: b for b in await self.bai_lam.theo_ca(ma_ca)}
        phien = []
        for ma_sv, s in sv.items():
            b = bai.get(ma_sv)
            phien.append({
                "maSV": ma_sv, "hoTen": s.ho_ten, "lop": s.lop,
                "maBL": b.ma_bl if b else None, "trangThai": b.trang_thai if b else "CHO_VAO_THI",
                "maDe": b.ma_de if b else None, "soLanViPham": b.so_lan_vi_pham if b else 0,
                "hanNop": b.han_nop if b else None, "congGioPhut": b.cong_gio_phut if b else 0,
                "daLuuLuc": await answer_cache.da_luu_luc(b.ma_bl) if b else None,
                "nopLuc": b.nop_luc if b else None,
                "dangKetNoi": bool(b and int(await redis.get(f"online:{b.ma_bl}") or 0) > 0),
            })
        return {"ca": {"maCa": ca.ma_ca, "maHP": ca.ma_hp, "batDau": ca.bat_dau, "thoiLuong": ca.thoi_luong,
                       "phong": ca.phong, "trangThai": ca.trang_thai},
                "phien": phien, "serverTime": clock.now()}

    async def su_kien_cua_bai(self, ma_bl: int, ma_gv: str) -> list[SuKienViPham]:
        bl = await self._bai_trong_ca_cua_toi(ma_bl, ma_gv)
        return await self.su_kien.theo_bai_lam(bl.ma_bl)

    async def _bai_trong_ca_cua_toi(self, ma_bl: int, ma_gv: str, khoa: bool = False):
        bl = await self.bai_lam.tim_theo_ma(ma_bl, khoa=khoa)
        if bl is None:
            raise khong_thay("Không thấy bài làm")
        await self.kiem_tra_phan_cong(bl.ma_ca, ma_gv)
        return bl

    # ---- F10: xử lý vi phạm ----
    async def canh_cao(self, ma_bl: int, ma_gv: str, noi_dung: str) -> dict:
        bl = await self._bai_trong_ca_cua_toi(ma_bl, ma_gv)
        if bl.trang_thai not in DANG_THI:
            raise vi_pham("TRANG_THAI", "Chỉ cảnh cáo bài đang làm")
        await hub.phat(phong_bai_lam(ma_bl), "canh-cao", {"noiDung": noi_dung, "luc": clock.now()})
        return {"daGui": True}

    async def cong_gio(self, ma_bl: int, ma_gv: str, phut: int, ly_do: str) -> dict:
        """QT07: cộng giờ khi lỗi kỹ thuật, tổng tối đa 15 phút / bài."""
        bl = await self._bai_trong_ca_cua_toi(ma_bl, ma_gv, khoa=True)
        bl.cong_gio(phut, ly_do, settings.cong_gio_toi_da_phut)
        await self.s.commit()
        du_lieu = {"maBL": ma_bl, "maSV": bl.ma_sv, "hanNop": bl.han_nop, "congGioPhut": bl.cong_gio_phut,
                   "lyDo": ly_do}
        await hub.phat(phong_bai_lam(ma_bl), "cong-gio", du_lieu)
        await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat", du_lieu)
        return du_lieu

    async def dinh_chi(self, ma_bl: int, ma_gv: str, ly_do: str) -> dict:
        """QT07: giám thị đình chỉ; bài bị khóa, không chấm. Nháp được lưu lại làm bằng chứng."""
        bl = await self._bai_trong_ca_cua_toi(ma_bl, ma_gv, khoa=True)
        nhap = await answer_cache.lay_nhap(ma_bl)
        bl.dinh_chi(ly_do)
        hien_co = {tl.ma_ch: tl for tl in bl.tra_loi}
        for ma_ch, nd in nhap.items():
            if ma_ch in hien_co:
                hien_co[ma_ch].noi_dung = nd
            else:
                bl.tra_loi.append(TraLoi(ma_ch=ma_ch, noi_dung=nd, cap_nhat_luc=clock.now()))
        await self.s.commit()
        await phien_cache.xoa_phien(bl.ma_sv, bl.ma_ca)
        du_lieu = {"maBL": ma_bl, "maSV": bl.ma_sv, "trangThai": bl.trang_thai, "lyDo": ly_do}
        await hub.phat(phong_bai_lam(ma_bl), "dinh-chi", du_lieu)
        await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat", du_lieu)
        return du_lieu
