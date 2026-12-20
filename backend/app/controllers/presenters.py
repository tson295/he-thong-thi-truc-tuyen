"""Chuyển entity → JSON camelCase cho API."""
from app.grading.registry import lay_bo_cham
from app.models import CaThi, CauHoi, DeThi, GiangVien, KyThi, NguoiDung, PhucKhao, SinhVien, SuKienViPham


def _f(d):
    return float(d) if d is not None else None


def nguoi_dung(nd: NguoiDung) -> dict:
    return {"maND": nd.ma_nd, "tenDangNhap": nd.ten_dang_nhap, "vaiTro": nd.vai_tro, "hoTen": nd.ho_ten,
            "email": nd.email, "trangThai": nd.trang_thai,
            "maSV": nd.sinh_vien.ma_sv if nd.sinh_vien else None, "lop": nd.sinh_vien.lop if nd.sinh_vien else None,
            "maGV": nd.giang_vien.ma_gv if nd.giang_vien else None,
            "boMon": nd.giang_vien.bo_mon if nd.giang_vien else None,
            "laTruongBoMon": bool(nd.giang_vien and nd.giang_vien.la_truong_bo_mon)}


def cau_hoi(ch: CauHoi) -> dict:
    """Có đáp án — chỉ trả cho giảng viên."""
    return {"maCH": ch.ma_ch, "maHP": ch.ma_hp, "maGV": ch.ma_gv, "noiDung": ch.noi_dung, "loai": ch.loai,
            "tenLoai": lay_bo_cham(ch.loai).ten_hien_thi, "chuong": ch.chuong, "doKho": ch.do_kho,
            "ngayTao": ch.ngay_tao,
            "luaChon": [{"maLC": lc.ma_lc, "noiDung": lc.noi_dung, "laDapAn": lc.la_dap_an} for lc in ch.lua_chon]}


def de_thi(de: DeThi, chi_tiet: bool = False) -> dict:
    d = {"maDe": de.ma_de, "maBo": de.ma_bo, "maHP": de.ma_hp, "ten": de.ten, "trangThai": de.trang_thai,
         "maGVTao": de.ma_gv_tao, "maGVDuyet": de.ma_gv_duyet, "lyDoTraLai": de.ly_do_tra_lai,
         "thoiLuongGoiY": de.thoi_luong_goi_y, "ngayTao": de.ngay_tao, "ngayDuyet": de.ngay_duyet,
         "soCau": len(de.cau_hoi), "tongDiem": _f(sum(c.diem for c in de.cau_hoi))}
    if chi_tiet:  # xem trước có đáp án — chỉ giảng viên / trưởng bộ môn
        d["cauHoi"] = []
        for dch in de.cau_hoi:
            theo_ma = {lc.ma_lc: lc for lc in dch.cau_hoi.lua_chon}
            thu_tu = dch.thu_tu_lua_chon or list(theo_ma)
            d["cauHoi"].append({
                "maCH": dch.ma_ch, "thuTu": dch.thu_tu, "diem": _f(dch.diem), "noiDung": dch.cau_hoi.noi_dung,
                "loai": dch.cau_hoi.loai, "chuong": dch.cau_hoi.chuong, "doKho": dch.cau_hoi.do_kho,
                "luaChon": [{"maLC": m, "noiDung": theo_ma[m].noi_dung, "laDapAn": theo_ma[m].la_dap_an}
                            for m in thu_tu if m in theo_ma]})
    return d


def bo_de(ds: list[DeThi]) -> dict:
    return {"maBo": ds[0].ma_bo, "trangThai": ds[0].trang_thai, "maDe": [d.ma_de for d in ds],
            "deThi": [de_thi(d) for d in ds]}


def ky_thi(k: KyThi) -> dict:
    return {"maKy": k.ma_ky, "tenKy": k.ten_ky, "hocKy": k.hoc_ky}


def ca_thi(c: CaThi) -> dict:
    return {"maCa": c.ma_ca, "maKy": c.ma_ky, "maHP": c.ma_hp, "batDau": c.bat_dau, "thoiLuong": c.thoi_luong,
            "ketThuc": c.ket_thuc, "phong": c.phong, "trangThai": c.trang_thai, "daCongBoLich": c.da_cong_bo_lich,
            "daCongBoDiem": c.da_cong_bo_diem, "ngayCongBoDiem": c.ngay_cong_bo_diem}


def sinh_vien(s: SinhVien) -> dict:
    return {"maSV": s.ma_sv, "hoTen": s.ho_ten, "lop": s.lop}


def giang_vien(g: GiangVien) -> dict:
    return {"maGV": g.ma_gv, "hoTen": g.ho_ten, "boMon": g.bo_mon, "laTruongBoMon": g.la_truong_bo_mon}


def phuc_khao(p: PhucKhao) -> dict:
    return {"maPK": p.ma_pk, "maBL": p.ma_bl, "lyDo": p.ly_do, "trangThai": p.trang_thai, "diemCu": _f(p.diem_cu),
            "diemMoi": _f(p.diem_moi), "phanHoi": p.phan_hoi, "guiLuc": p.gui_luc, "xuLyLuc": p.xu_ly_luc}


def su_kien(s: SuKienViPham) -> dict:
    return {"maSK": s.ma_sk, "loai": s.loai, "thoiDiem": s.thoi_diem, "ghiChu": s.ghi_chu}
