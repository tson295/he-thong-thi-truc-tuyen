"""Dữ liệu mẫu để demo. Mật khẩu mọi tài khoản: 123456.

- Ca demo IT3120 (bắt đầu sau vài phút, phòng đã mở) để chạy UC04, UC05.
- Ca IT3080 ngày mai (hiện "Chưa mở").
- Ca IT3080 đã thi và đã công bố 1 ngày trước — để demo kết quả, phúc khảo (UC07).
Ca mới cho buổi demo: python -m app.cli demo-ca
"""
import random
from datetime import timedelta
from decimal import Decimal

from app.core import clock
from app.core.security import hash_mat_khau
from app.db import SessionLocal
from app.grading.diem import cham_bai, tinh_diem_cuoi
from app.models import (BaiLam, CaThi, CaThiDeThi, CauHoi, DangKyThi, GiangVien, HocPhan, KyThi, LuaChon,
                        NguoiDung, PhanCongCoiThi, SinhVien, TraLoi)
from app.repositories.de_thi_repo import DeThiRepository
from app.schemas import OMaTran, SinhDeVao
from app.seed.cau_hoi import IT3080_TN, IT3120_TL, IT3120_TN
from app.services.exam_paper_service import ExamPaperService

MAT_KHAU = "123456"
SINH_VIEN = [
    ("20235001", "Nguyễn Văn An", "IT1-01"), ("20235002", "Trần Thị Bình", "IT1-01"),
    ("20235003", "Lê Minh Châu", "IT1-01"), ("20235004", "Phạm Quốc Dũng", "IT1-02"),
    ("20235005", "Hoàng Thu Hà", "IT1-02"), ("20235006", "Vũ Đức Khánh", "IT1-02"),
    ("20235007", "Đặng Ngọc Lan", "IT2-01"), ("20235008", "Bùi Thành Long", "IT2-01"),
    ("20235009", "Đỗ Phương Mai", "IT2-01"), ("20235010", "Ngô Gia Nam", "IT2-02"),
]


def _nd(ten, vai_tro, ho_ten, ph):
    return NguoiDung(ten_dang_nhap=ten, mat_khau_hash=ph, vai_tro=vai_tro, ho_ten=ho_ten,
                     email=f"{ten}@example.edu.vn", trang_thai="HOAT_DONG")


async def tao_ca_demo(s, ma_ky: int, ma_hp: str, ds_ma_de: list[int], bat_dau, thoi_luong=45, phong="P03",
                      giam_thi="GT01") -> CaThi:
    ca = CaThi(ma_ky=ma_ky, ma_hp=ma_hp, bat_dau=bat_dau, thoi_luong=thoi_luong, phong=phong,
               trang_thai="CHUA_MO", da_cong_bo_lich=True, da_cong_bo_diem=False)
    s.add(ca)
    await s.flush()
    s.add_all([CaThiDeThi(ma_ca=ca.ma_ca, ma_de=m) for m in ds_ma_de])
    s.add_all([DangKyThi(ma_ca=ca.ma_ca, ma_sv=m) for m, *_ in SINH_VIEN])
    s.add(PhanCongCoiThi(ma_ca=ca.ma_ca, ma_gv=giam_thi))
    await s.commit()
    return ca


async def seed() -> None:
    ph = hash_mat_khau(MAT_KHAU)
    now = clock.now()
    async with SessionLocal() as s:
        # ---- người dùng: đủ 6 actor ----
        s.add(_nd("admin", "admin", "Quản trị hệ thống", ph))
        s.add(_nd("khaothi", "officer", "Cán bộ Khảo thí", ph))
        for ma, ten, ho_ten, vai, tbm in [("GV01", "gv01", "TS. Trần Văn Giảng", "lecturer", False),
                                          ("GV02", "gv02", "ThS. Phạm Thị Hoa", "lecturer", False),
                                          ("TBM01", "tbm01", "PGS. Nguyễn Hữu Trưởng", "lecturer", True),
                                          ("GT01", "giamthi01", "Cán bộ coi thi Lê Văn Giám", "proctor", False),
                                          ("GT02", "giamthi02", "Cán bộ coi thi Đỗ Thu Trang", "proctor", False)]:
            nd = _nd(ten, vai, ho_ten, ph)
            nd.giang_vien = GiangVien(ma_gv=ma, ho_ten=ho_ten, bo_mon="Hệ thống thông tin", la_truong_bo_mon=tbm)
            s.add(nd)
        for ma_sv, ho_ten, lop in SINH_VIEN:
            nd = _nd(ma_sv, "student", ho_ten, ph)
            nd.sinh_vien = SinhVien(ma_sv=ma_sv, ho_ten=ho_ten, lop=lop)
            s.add(nd)

        # ---- học phần, ngân hàng câu hỏi ----
        s.add(HocPhan(ma_hp="IT3120", ten_hp="Phân tích thiết kế hệ thống", ty_le_trac_nghiem=Decimal("0.8")))
        s.add(HocPhan(ma_hp="IT3080", ten_hp="Mạng máy tính", ty_le_trac_nghiem=Decimal("1")))
        await s.flush()
        for ma_hp, ds in (("IT3120", IT3120_TN), ("IT3080", IT3080_TN)):
            for chuong, do_kho, nd_cau, lc, dung in ds:
                s.add(CauHoi(ma_hp=ma_hp, ma_gv="GV01", noi_dung=nd_cau, loai="TRAC_NGHIEM", chuong=chuong,
                             do_kho=do_kho, an=False,
                             lua_chon=[LuaChon(noi_dung=x, la_dap_an=(i == dung), thu_tu=i + 1) for i, x in enumerate(lc)]))
        for chuong, do_kho, nd_cau in IT3120_TL:
            s.add(CauHoi(ma_hp="IT3120", ma_gv="GV01", noi_dung=nd_cau, loai="TU_LUAN", chuong=chuong,
                         do_kho=do_kho, an=False, lua_chon=[]))
        ky = KyThi(ten_ky="Thi cuối kỳ 2026.1", hoc_ky="2026.1")
        s.add(ky)
        await s.commit()
        ma_ky = ky.ma_ky

    # ---- đề thi: sinh qua ExamPaperService (QT02), gửi duyệt và duyệt (QT01) ----
    async with SessionLocal() as s:
        svc = ExamPaperService(s)
        ma_tran = [OMaTran(chuong=c, do_kho=d, so_cau=n, diem_moi_cau=Decimal("0.5"))
                   for c in (1, 2, 3, 4) for d, n in (("DE", 2), ("TB", 1), ("KHO", 1))]
        ma_tran += [OMaTran(chuong=2, do_kho="TB", loai="TU_LUAN", so_cau=1, diem_moi_cau=Decimal("1")),
                    OMaTran(chuong=4, do_kho="KHO", loai="TU_LUAN", so_cau=1, diem_moi_cau=Decimal("1"))]
        de_3120 = await svc.sinh_de("GV01", SinhDeVao(ma_hp="IT3120", ten="Đề thi cuối kỳ IT3120", so_cau=18,
                                                      ma_tran=ma_tran, so_ma_de=4, thoi_luong_goi_y=45))
        await svc.gui_duyet(de_3120[0].ma_bo, "GV01")
        await svc.duyet(de_3120[0].ma_bo, "TBM01")
        ma_tran = [OMaTran(chuong=1, do_kho="DE", so_cau=2), OMaTran(chuong=1, do_kho="TB", so_cau=2),
                   OMaTran(chuong=2, do_kho="DE", so_cau=2), OMaTran(chuong=2, do_kho="TB", so_cau=2),
                   OMaTran(chuong=3, do_kho="TB", so_cau=1), OMaTran(chuong=3, do_kho="KHO", so_cau=1)]
        de_3080 = await svc.sinh_de("GV02", SinhDeVao(ma_hp="IT3080", ten="Đề thi giữa kỳ IT3080", so_cau=10,
                                                      ma_tran=ma_tran, so_ma_de=2, thoi_luong_goi_y=30))
        await svc.gui_duyet(de_3080[0].ma_bo, "GV02")
        await svc.duyet(de_3080[0].ma_bo, "TBM01")
        # Một bộ đề đang chờ duyệt để demo UC08
        de_cho = await svc.sinh_de("GV02", SinhDeVao(ma_hp="IT3080", ten="Đề thi cuối kỳ IT3080", so_cau=4,
                                                     ma_tran=ma_tran[:2], so_ma_de=2, thoi_luong_goi_y=20))
        await svc.gui_duyet(de_cho[0].ma_bo, "GV02")
        ma_3120, ma_3080 = [d.ma_de for d in de_3120], [d.ma_de for d in de_3080]

    async with SessionLocal() as s:
        await tao_ca_demo(s, ma_ky, "IT3120", ma_3120, now + timedelta(minutes=3))
        await tao_ca_demo(s, ma_ky, "IT3080", ma_3080, (now + timedelta(days=1)).replace(hour=6, minute=30, second=0,
                                                                                             microsecond=0),
                          thoi_luong=30, phong="P05", giam_thi="GT02")
        await _ca_da_cong_bo(s, ma_ky, ma_3080, now)

    print("Seed xong. Tài khoản (mật khẩu 123456): admin, khaothi, gv01, gv02, tbm01 (trưởng bộ môn), "
          "giamthi01, giamthi02, sinh viên 20235001…20235010")


async def _ca_da_cong_bo(s, ma_ky: int, ds_ma_de: list[int], now) -> None:
    """Ca đã thi 2 ngày trước, công bố 1 ngày trước: bài làm chấm bằng chính bộ chấm của hệ thống."""
    rng = random.Random(19)
    bat_dau = now - timedelta(days=2)
    ca = CaThi(ma_ky=ma_ky, ma_hp="IT3080", bat_dau=bat_dau, thoi_luong=30, phong="P07", trang_thai="DA_KET_THUC",
               da_cong_bo_lich=True, da_cong_bo_diem=True, ngay_cong_bo_diem=now - timedelta(days=1))
    s.add(ca)
    await s.flush()
    s.add_all([CaThiDeThi(ma_ca=ca.ma_ca, ma_de=m) for m in ds_ma_de])
    s.add_all([DangKyThi(ma_ca=ca.ma_ca, ma_sv=m) for m, *_ in SINH_VIEN])
    s.add(PhanCongCoiThi(ma_ca=ca.ma_ca, ma_gv="GT02"))
    de_repo = DeThiRepository(s)
    for i, (ma_sv, *_) in enumerate(SINH_VIEN):
        ma_de = ds_ma_de[i % len(ds_ma_de)]
        cau = await de_repo.cau_de_cham(ma_de)
        de = await de_repo.get(ma_de)
        tl = {}
        for dch in de.cau_hoi:  # 75% chọn đúng
            dung = [lc.ma_lc for lc in dch.cau_hoi.lua_chon if lc.la_dap_an]
            sai = [lc.ma_lc for lc in dch.cau_hoi.lua_chon if not lc.la_dap_an]
            tl[dch.ma_ch] = str(dung[0] if rng.random() < 0.75 else rng.choice(sai))
        th = cham_bai(cau, tl)
        bl = BaiLam(ma_sv=ma_sv, ma_ca=ca.ma_ca, ma_de=ma_de, trang_thai="DA_CONG_BO", bat_dau_luc=bat_dau,
                    han_nop=bat_dau + timedelta(minutes=30), cong_gio_phut=0,
                    nop_luc=bat_dau + timedelta(minutes=25), diem_trac_nghiem=th.diem_tn, diem_tu_luan=th.diem_tl,
                    diem=tinh_diem_cuoi(th, Decimal("1")), so_lan_vi_pham=0,
                    tra_loi=[TraLoi(ma_ch=k, noi_dung=v, diem=th.diem_tung_cau[k], cap_nhat_luc=bat_dau) for k, v in tl.items()])
        s.add(bl)
    await s.commit()
