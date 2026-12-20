"""ExamService — F06 Vào phòng & làm bài, F07 Tự lưu & nộp bài (UC04) [S17–S19, S23–S25].

Quy tắc QT04–QT06 kiểm tra ở đây; Controller chỉ điều phối, phân quyền.
Thao tác SSD: moPhongThi, batDauLamBai, luuTraLoi, nopBai (ghiSuKien ở ProctorService, F08).
"""
import logging
import random
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core import clock
from app.core.errors import AppError, cam, khong_thay, vi_pham
from app.db import SessionLocal
from app.grading.diem import cham_bai, tinh_diem_cuoi
from app.grading.registry import lay_bo_cham
from app.models import BaiLam, CaThi, SuKienViPham
from app.models.bai_lam import DA_NOP_TRO_DI, DANG_THI
from app.models.enums import LoaiSuKien, TrangThaiBaiLam as TT
from app.redis_client import redis
from app.repositories.answer_cache import AnswerCache, answer_cache
from app.repositories.bai_lam_repo import BaiLamRepository
from app.repositories.ca_thi_repo import CaThiRepository
from app.repositories.de_thi_repo import DeThiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.repositories.phien_cache import PhienCache, phien_cache
from app.repositories.su_kien_repo import SuKienViPhamRepository
from app.ws.hub import hub, phong_bai_lam, phong_giam_thi

log = logging.getLogger("exam")
_rng = random.SystemRandom()


def quy_che() -> list[str]:
    return [
        f"Không rời màn hình thi, không thoát toàn màn hình; từ lần thứ {settings.canh_bao_tu_lan} "
        "hệ thống báo cho giám thị.",
        f"Bài làm tự lưu mỗi {settings.tu_luu_giay} giây và mỗi lần chọn đáp án; hết giờ hệ thống tự nộp.",
        "Mỗi sinh viên chỉ làm bài trên một thiết bị; đăng nhập máy khác sẽ khóa phiên cũ và báo giám thị.",
        f"Chỉ vào phòng thi từ {settings.vao_phong_truoc_phut} phút trước đến {settings.vao_phong_sau_phut} "
        "phút sau giờ bắt đầu; vào muộn không được cộng thêm giờ.",
    ]


class ExamService:
    def __init__(self, s: AsyncSession, cache: AnswerCache = answer_cache, phien: PhienCache = phien_cache):
        self.s = s
        self.repo = BaiLamRepository(s)
        self.ca = CaThiRepository(s)
        self.de = DeThiRepository(s)
        self.hp = HocPhanRepository(s)
        self.su_kien = SuKienViPhamRepository(s)
        self.cache, self.phien = cache, phien

    # ---- khung giờ (QT04) ----
    @staticmethod
    def mo_luc(ca: CaThi):
        return ca.bat_dau - timedelta(minutes=settings.vao_phong_truoc_phut)

    @staticmethod
    def dong_vao_luc(ca: CaThi):
        return ca.bat_dau + timedelta(minutes=settings.vao_phong_sau_phut)

    async def _ca_cua_sv(self, ma_sv: str, ma_ca: int) -> CaThi:
        ca = await self.ca.get(ma_ca)
        if ca is None or not ca.da_cong_bo_lich:
            raise khong_thay("Không thấy ca thi")
        if not await self.ca.co_ten_trong_ca(ma_ca, ma_sv):
            raise cam("Bạn không có tên trong ca thi này")  # 2a
        return ca

    async def _vang_thi_neu_qua_gio(self, bl: BaiLam, ca: CaThi) -> None:
        if bl.trang_thai == TT.CHO_VAO_THI and clock.now() > self.dong_vao_luc(ca):
            bl.vang_thi()  # 2b
            await self.s.commit()
            await hub.phat(phong_giam_thi(ca.ma_ca), "phien.cap-nhat", {"maBL": bl.ma_bl, "trangThai": bl.trang_thai})
        if bl.trang_thai == TT.VANG_THI:
            raise vi_pham("QT04", f"Đã quá {settings.vao_phong_sau_phut} phút sau giờ bắt đầu, bài ghi nhận Vắng thi")

    # ---- màn 1: Lịch thi của tôi ----
    async def lich_thi(self, ma_sv: str) -> list[dict]:
        now = clock.now()
        ten_hp = {h.ma_hp: h.ten_hp for h in await self.hp.tat_ca()}
        bai = {b.ma_ca: b for b in await self.repo.theo_sinh_vien(ma_sv)}
        ket_qua = []
        for ca in await self.ca.cua_sinh_vien(ma_sv):
            bl = bai.get(ca.ma_ca)
            tt = bl.trang_thai if bl else TT.CHO_VAO_THI
            dang_lam = tt in DANG_THI and bl.con_thoi_gian(now)
            ket_qua.append({
                "maCa": ca.ma_ca, "maHP": ca.ma_hp, "tenHP": ten_hp.get(ca.ma_hp), "batDau": ca.bat_dau,
                "thoiLuong": ca.thoi_luong, "phong": ca.phong, "moLuc": self.mo_luc(ca),
                "dongVaoLuc": self.dong_vao_luc(ca), "trangThaiBaiLam": tt,
                "coTheVao": dang_lam or (tt == TT.CHO_VAO_THI and self.mo_luc(ca) <= now <= self.dong_vao_luc(ca)),
            })
        return ket_qua

    # ---- SSD 1: moPhongThi(maCa) ----
    async def mo_phong_thi(self, ma_sv: str, ma_ca: int) -> dict:
        ca = await self._ca_cua_sv(ma_sv, ma_ca)
        now = clock.now()
        if now < self.mo_luc(ca):
            raise cam(f"Chưa đến giờ vào phòng thi; phòng mở lúc {self.mo_luc(ca).isoformat()}")  # 2a
        await self.repo.dam_bao_ton_tai(ma_sv, ma_ca)
        await self.s.commit()
        bl = await self.repo.tim_theo_sv_ca(ma_sv, ma_ca)
        await self._vang_thi_neu_qua_gio(bl, ca)
        hp = await self.hp.get(ca.ma_hp)
        return {"maCa": ca.ma_ca, "maHP": ca.ma_hp, "tenHP": hp.ten_hp if hp else None, "batDau": ca.bat_dau,
                "thoiLuong": ca.thoi_luong, "ketThuc": ca.ket_thuc, "phong": ca.phong, "quyChe": quy_che(),
                "trangThaiBaiLam": bl.trang_thai, "coTheBatDau": now >= ca.bat_dau, "serverTime": now}

    # ---- SSD 2: batDauLamBai(maCa) ----
    async def bat_dau_lam_bai(self, ma_sv: str, ma_ca: int, session_id: str) -> dict:
        ca = await self._ca_cua_sv(ma_sv, ma_ca)
        now = clock.now()
        if now < ca.bat_dau:
            raise cam("Đề chỉ mở khi ca thi bắt đầu")  # NFR02
        await self.repo.dam_bao_ton_tai(ma_sv, ma_ca)
        bl = await self.repo.tim_theo_sv_ca(ma_sv, ma_ca, khoa=True)
        await self._vang_thi_neu_qua_gio(bl, ca)

        if bl.trang_thai == TT.CHO_VAO_THI:
            ds_de = await self.ca.de_cua_ca(ma_ca)
            if not ds_de:
                raise vi_pham("QT01", "Ca thi chưa có mã đề")
            bl.bat_dau_lam(_rng.choice(ds_de), now, ca.ket_thuc)  # phát 1 mã đề ngẫu nhiên
        elif bl.trang_thai in DANG_THI:
            # «extend» Tiếp tục phiên thi
            if not bl.con_thoi_gian(now):
                await self.s.commit()
                ket_qua = await self.nop_bai(bl.ma_bl)
                raise vi_pham("HET_GIO", "Đã hết giờ làm bài; hệ thống đã tự nộp phần đã lưu", ket_qua)
            if bl.trang_thai == TT.TAM_NGAT:
                bl.noi_lai()
        else:
            raise vi_pham("DA_NOP", "Bài làm đã kết thúc", {"trangThai": bl.trang_thai})
        await self.s.commit()

        # QT05: mỗi SV 1 phiên hoạt động; phiên ở máy khác bị khóa và báo giám thị (3a)
        phien_cu = await self.phien.dat_phien(ma_sv, ma_ca, session_id)
        if phien_cu and phien_cu != session_id:
            await self._ghi_da_phien(bl)
            await hub.phat(phong_bai_lam(bl.ma_bl), "phien.bi-khoa", {"sessionId": phien_cu})

        nhap = await self.cache.lay_nhap(bl.ma_bl)
        tra_loi = {tl.ma_ch: tl.noi_dung for tl in bl.tra_loi} | nhap
        await hub.phat(phong_giam_thi(ma_ca), "phien.cap-nhat", {"maBL": bl.ma_bl, "maSV": ma_sv,
                                                                 "trangThai": bl.trang_thai})
        return {"maBL": bl.ma_bl, "maDe": bl.ma_de, "de": await self.de.de_cho_sinh_vien(bl.ma_de),
                "hanNop": bl.han_nop, "serverTime": clock.now(), "traLoi": tra_loi,
                "soLanViPham": bl.so_lan_vi_pham, "trangThai": bl.trang_thai}

    async def _ghi_da_phien(self, bl: BaiLam) -> None:
        self.su_kien.them(SuKienViPham(ma_bl=bl.ma_bl, loai=LoaiSuKien.DA_PHIEN, thoi_diem=clock.now(),
                                       ghi_chu="Đăng nhập trên thiết bị khác; phiên cũ bị khóa"))
        so_lan = await self.repo.tang_vi_pham(bl.ma_bl)
        await self.s.commit()
        await hub.phat(phong_giam_thi(bl.ma_ca), "vi-pham.canh-bao",
                       {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "loai": LoaiSuKien.DA_PHIEN, "soLanViPham": so_lan})

    async def kiem_tra_phien(self, ma_sv: str, ma_ca: int, session_id: str | None) -> None:
        if await self.phien.lay_phien(ma_sv, ma_ca) != session_id:
            raise vi_pham("QT05", "Phiên làm bài đã bị khóa do đăng nhập trên thiết bị khác")

    async def bai_dang_lam(self, ma_bl: int, ma_sv: str, session_id: str):
        """Kiểm tra chung cho luuTraLoi / ghiSuKien: đúng chủ bài, đúng phiên, bài còn mở, còn giờ."""
        bl = await self.repo.thong_tin_nhanh(ma_bl)
        if bl is None:
            raise khong_thay("Không thấy bài làm")
        if bl.ma_sv != ma_sv:
            raise cam("Không phải bài làm của bạn")
        await self.kiem_tra_phien(ma_sv, bl.ma_ca, session_id)
        if bl.trang_thai not in DANG_THI:
            raise vi_pham("TRANG_THAI", "Bài làm không còn mở", {"trangThai": bl.trang_thai})
        if clock.now() >= bl.han_nop:
            raise vi_pham("HET_GIO", "Đã hết giờ làm bài")
        return bl

    # ---- SSD 3: luuTraLoi(maBL, maCau, traLoi) ----
    async def luu_tra_loi(self, ma_sv: str, ma_bl: int, ma_ch: int, noi_dung: str | None, session_id: str) -> dict:
        bl = await self.bai_dang_lam(ma_bl, ma_sv, session_id)
        if not await self.repo.cau_thuoc_de(bl.ma_de, ma_ch):
            raise khong_thay("Câu hỏi không thuộc mã đề của bài làm")
        luc = clock.now()
        await self.cache.ghi_nhap(ma_bl, ma_ch, noi_dung, luc)  # ghi nháp vào Redis, không ghi PostgreSQL
        return {"daLuuLuc": luc}

    # ---- SSD 5: nopBai(maBL) ----
    async def nop_bai(self, ma_bl: int, ma_sv: str | None = None, session_id: str | None = None) -> dict:
        """Idempotent (NFR03): bài đã nộp thì trả kết quả cũ, không chấm lại [S24].

        ma_sv = None: hệ thống tự nộp khi hết giờ (QT06).
        SELECT … FOR UPDATE để SV bấm nộp đúng lúc job tự nộp chạy thì chỉ một lần chấm.
        """
        bl = await self.repo.tim_theo_ma(ma_bl, khoa=True)
        if bl is None:
            raise khong_thay("Không thấy bài làm")
        if ma_sv is not None and bl.ma_sv != ma_sv:
            raise cam("Không phải bài làm của bạn")
        cau = await self.de.cau_de_cham(bl.ma_de) if bl.ma_de else {}
        if bl.trang_thai in DA_NOP_TRO_DI:  # [bl đã "Đã nộp"] → trả kết quả cũ
            ket_qua = self._ket_qua_nop(bl, cau)
            await self.s.rollback()
            return ket_qua
        if bl.trang_thai not in DANG_THI:
            raise vi_pham("TRANG_THAI", "Bài làm không ở trạng thái đang làm", {"trangThai": bl.trang_thai})
        if ma_sv is not None:
            await self.kiem_tra_phien(ma_sv, bl.ma_ca, session_id)

        nhap = await self.cache.lay_nhap(ma_bl)  # layNhap(maBL) → dsTraLoi
        ds_tl: dict[int, str | None] = {c.ma_ch: None for nhom in cau.values() for c in nhom}
        ds_tl |= {tl.ma_ch: tl.noi_dung for tl in bl.tra_loi} | {k: v for k, v in nhap.items() if k in ds_tl}
        bl.nop(ds_tl, clock.now())  # bl.nop(dsTraLoi)

        th = cham_bai(cau, ds_tl)  # BoCham.cham(bl) → diem
        for tl in bl.tra_loi:
            tl.diem = th.diem_tung_cau.get(tl.ma_ch)
        bl.ghi_diem_tam(th.diem_tn, th.diem_tl)
        if not th.con_cho_gv:  # đề chỉ có trắc nghiệm → bỏ qua bước GV chấm
            hp = await self.hp.get((await self.ca.get(bl.ma_ca)).ma_hp)
            bl.cham_xong(tinh_diem_cuoi(th, hp.ty_le_trac_nghiem))
        await self.repo.luu(bl)  # luu(bl): BaiLam + TraLoi trong một transaction
        await self.s.commit()

        ket_qua = self._ket_qua_nop(bl, cau)
        await self.thong_bao_giam_thi(bl)  # sau khi commit
        return ket_qua

    @staticmethod
    def _ket_qua_nop(bl: BaiLam, cau) -> dict:
        tong_tn = sum((c.diem_toi_da for loai, ds in cau.items() if lay_bo_cham(loai).phan == "TRAC_NGHIEM"
                       for c in ds), start=0)
        return {"maBL": bl.ma_bl, "trangThai": TT.DA_NOP, "trangThaiChiTiet": bl.trang_thai,
                "nopLuc": bl.nop_luc, "diemTracNghiem": float(bl.diem_trac_nghiem or 0),
                "tongDiemTracNghiem": float(tong_tn)}

    async def thong_bao_giam_thi(self, bl: BaiLam) -> None:
        du_lieu = {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "trangThai": bl.trang_thai, "nopLuc": bl.nop_luc}
        await hub.phat(phong_giam_thi(bl.ma_ca), "bai-lam.da-nop", du_lieu)
        await hub.phat(phong_bai_lam(bl.ma_bl), "bai-lam.da-nop", du_lieu)

    # ---- Tạm ngắt / nối lại (QT06, đặc tả mục 9) ----
    # Mất WebSocket chưa đổi trạng thái ngay: chỉ ghi mốc. Quá tam_ngat_sau_giay mà vẫn không có kết nối
    # và không có luuTraLoi thì job tam_ngat_mat_ket_noi chuyển Tạm ngắt (đồng hồ vẫn chạy).
    async def cap_nhat_ket_noi(self, ma_bl: int, online: bool) -> None:
        key = f"online:{ma_bl}"
        so_ket_noi = await redis.incr(key) if online else await redis.decr(key)
        if so_ket_noi < 0:
            so_ket_noi = 0
            await redis.set(key, 0)
        await redis.expire(key, 24 * 3600)
        if not online:
            if so_ket_noi == 0:
                await redis.set(f"mat_ket_noi:{ma_bl}", clock.now().isoformat(), ex=24 * 3600)
            return
        if so_ket_noi != 1:
            return
        await redis.delete(f"mat_ket_noi:{ma_bl}")
        bl = await self.repo.tim_theo_ma(ma_bl, khoa=True)
        if bl is None or bl.trang_thai != TT.TAM_NGAT or not bl.con_thoi_gian(clock.now()):
            await self.s.rollback()  # hết giờ thì job tự nộp lo
            return
        bl.noi_lai()
        await self.s.commit()
        await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat",
                       {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "trangThai": bl.trang_thai})

    async def tam_ngat_mat_ket_noi(self) -> int:
        """Job: bài Đang làm mất kết nối quá N giây (không WebSocket, không lưu) → Tạm ngắt."""
        now, so = clock.now(), 0
        async for key in redis.scan_iter("mat_ket_noi:*"):
            ma_bl = int(key.split(":")[1])
            if int(await redis.get(f"online:{ma_bl}") or 0) > 0:
                await redis.delete(key)
                continue
            moc = datetime.fromisoformat(await redis.get(key) or now.isoformat())
            da_luu = await self.cache.da_luu_luc(ma_bl)
            if da_luu:
                moc = max(moc, datetime.fromisoformat(da_luu))
            if now - moc < timedelta(seconds=settings.tam_ngat_sau_giay):
                continue
            bl = await self.repo.tim_theo_ma(ma_bl, khoa=True)
            if bl is not None and bl.trang_thai == TT.DANG_LAM:
                bl.tam_ngat()
                await self.s.commit()
                await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat",
                               {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "trangThai": bl.trang_thai})
                so += 1
            else:
                await self.s.rollback()
            await redis.delete(key)
        return so

    async def dong_bo_nhap(self) -> int:
        """Đặc tả 7.3: định kỳ chép nháp Redis xuống TraLoi, giảm rủi ro mất Redis.

        Không đổi trạng thái bài làm. nopBai và Tiếp tục phiên thi gộp TraLoi trong DB với nháp Redis
        (Redis mới hơn thì ưu tiên). Bài đang bị nopBai giữ khóa dòng thì bỏ qua lượt này.
        """
        so = 0
        for ma_bl in await self.repo.ma_bl_dang_thi():
            da_luu = await self.cache.da_luu_luc(ma_bl)
            if not da_luu or da_luu == await self.cache.da_dong_bo_luc(ma_bl):
                continue  # không có thay đổi từ lần đồng bộ trước
            nhap = await self.cache.lay_nhap(ma_bl)
            if not await self.repo.khoa_neu_dang_thi(ma_bl):
                await self.s.rollback()
                continue
            await self.repo.ghi_nhap_xuong_db(ma_bl, nhap, clock.now())
            await self.s.commit()
            await self.cache.danh_dau_dong_bo(ma_bl, da_luu)
            so += 1
        return so

    # ---- job nền ----
    async def mo_ca_den_gio(self) -> int:
        """Ca chuyển Đang thi khi mở phòng; tạo bài làm Chờ vào thi cho mọi SV trong danh sách."""
        ds = await self.ca.can_mo(clock.now(), settings.vao_phong_truoc_phut)
        for ca in ds:
            ca.trang_thai = "DANG_THI"
            await self.repo.tao_cho_ca(ca.ma_ca)
        await self.s.commit()
        return len(ds)

    async def danh_dau_vang_thi(self) -> int:
        ds = await self.repo.qua_gio_vao_phong(clock.now(), settings.vao_phong_sau_phut)
        for bl in ds:
            bl.vang_thi()
        await self.s.commit()
        for bl in ds:
            await hub.phat(phong_giam_thi(bl.ma_ca), "phien.cap-nhat",
                           {"maBL": bl.ma_bl, "maSV": bl.ma_sv, "trangThai": bl.trang_thai})
        return len(ds)

    async def ket_thuc_ca(self) -> int:
        now, so = clock.now(), 0
        for ca in await self.ca.theo_trang_thai("DANG_THI"):
            if now >= max(ca.ket_thuc, self.dong_vao_luc(ca)) and await self.repo.dem_dang_mo(ca.ma_ca) == 0:
                ca.trang_thai = "DA_KET_THUC"
                so += 1
        await self.s.commit()
        return so


async def tu_nop_het_gio() -> int:
    """Job *a (QT06): tự nộp phần đã lưu cho mọi bài hết giờ. Mỗi bài một session riêng."""
    async with SessionLocal() as s:
        ds = await BaiLamRepository(s).ma_bl_het_gio(clock.now())
    for ma_bl in ds:
        try:
            async with SessionLocal() as s:
                await ExamService(s).nop_bai(ma_bl)
        except AppError as e:
            log.warning("Tự nộp bài %s không được: %s", ma_bl, e.thong_diep)
    return len(ds)
