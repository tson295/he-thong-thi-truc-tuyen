"""Tiêu chí nghiệm thu các UC khác + UC10 + NFR06 (đặc tả mục 14)."""
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core import clock
from app.db import SessionLocal
from app.grading import registry
from app.grading.base import BoCham, CauCham, KetQuaCham
from app.grading.diem import cham_bai
from app.models import BaiLam, CaThi, DeThi
from app.services.exam_service import tu_nop_het_gio
from tests.conftest import ca_demo, tua_toi

CAU_TN = {"noiDung": "Câu hỏi mới về UML?", "loai": "TRAC_NGHIEM", "chuong": 1, "doKho": "DE",
          "luaChon": [{"noiDung": "A"}, {"noiDung": "B"}]}


# ---- UC01 ----
async def test_uc01_chan_cau_chua_co_dap_an_va_canh_bao_trung(api):
    gv = await api.login("gv01")
    r = await api.c.post("/hoc-phan/IT3120/cau-hoi", headers=gv, json=CAU_TN)
    assert r.status_code == 422 and "đáp án đúng" in r.json()["thongDiep"]
    cau = {**CAU_TN, "luaChon": [{"noiDung": "A", "laDapAn": True}, {"noiDung": "B"}]}
    assert (await api.c.post("/hoc-phan/IT3120/cau-hoi", headers=gv, json=cau)).status_code == 201
    r = await api.c.post("/hoc-phan/IT3120/cau-hoi", headers=gv, json=cau)
    assert r.status_code == 409 and r.json()["ma"] == "TRUNG_NOI_DUNG"
    r = await api.c.post("/hoc-phan/IT3120/cau-hoi", headers=gv, json={**cau, "boQuaCanhBaoTrung": True})
    assert r.status_code == 201
    r = await api.c.post("/hoc-phan/IT3120/cau-hoi", headers=await api.login("20235001"), json=cau)
    assert r.status_code == 403  # RBAC


async def test_uc01_nhap_excel_bao_dong_loi(api):
    import io

    from openpyxl import Workbook
    gv = await api.login("gv01")
    wb = Workbook()
    wb.active.append(["noiDung", "loai", "chuong", "doKho", "A", "B", "C", "D", "dapAn"])
    wb.active.append(["Câu đúng mẫu?", "TRAC_NGHIEM", 1, "DE", "x", "y", "", "", "A"])
    wb.active.append(["Câu thiếu đáp án?", "TRAC_NGHIEM", 1, "DE", "x", "y", "", "", ""])
    buf = io.BytesIO()
    wb.save(buf)
    files = {"file": ("cau.xlsx", buf.getvalue())}
    r = await api.c.post("/hoc-phan/IT3120/cau-hoi/import", headers=gv, files=files)
    assert r.status_code == 422 and r.json()["chiTiet"] == [{"dong": 3, "loi": "Chưa chọn đáp án đúng"}]


# ---- UC02, UC08 ----
async def test_uc02_thieu_cau_bao_dung_o(api):
    gv = await api.login("gv01")
    body = {"maHP": "IT3120", "ten": "Đề thử", "soCau": 5, "soMaDe": 2,
            "maTran": [{"chuong": 1, "doKho": "KHO", "soCau": 3}, {"chuong": 2, "doKho": "DE", "soCau": 2}]}
    r = await api.c.post("/de-thi/sinh", headers=gv, json=body)
    assert r.status_code == 409 and r.json()["ma"] == "QT02"
    assert r.json()["chiTiet"] == [{"chuong": 1, "doKho": "KHO", "loai": "TRAC_NGHIEM", "can": 3, "co": 2}]
    r = await api.c.post("/de-thi/sinh", headers=gv, json={**body, "soCau": 4})
    assert r.status_code == 409 and r.json()["ma"] == "QT02"  # tổng ô ≠ số câu


async def test_uc02_uc08_tron_ma_de_duyet_tra_lai(api):
    gv, tbm = await api.login("gv01"), await api.login("tbm01")
    body = {"maHP": "IT3120", "ten": "Đề thử", "soCau": 4, "soMaDe": 3,
            "maTran": [{"chuong": 1, "doKho": "DE", "soCau": 2}, {"chuong": 3, "doKho": "TB", "soCau": 2}]}
    bo = (await api.c.post("/de-thi/sinh", headers=gv, json=body)).json()
    de = [(await api.c.get(f"/de-thi/{m}", headers=gv)).json() for m in bo["maDe"]]
    assert len({tuple(c["maCH"] for c in d["cauHoi"]) for d in de}) >= 1
    assert all(sorted(c["maCH"] for c in d["cauHoi"]) == sorted(c["maCH"] for c in de[0]["cauHoi"]) for d in de)
    ma_bo = bo["maBo"]
    assert (await api.c.post(f"/de-thi/bo/{ma_bo}/duyet", headers=tbm)).status_code == 409  # chưa gửi duyệt
    assert (await api.c.post(f"/de-thi/bo/{ma_bo}/gui-duyet", headers=gv)).status_code == 200
    assert (await api.c.post(f"/de-thi/bo/{ma_bo}/duyet", headers=gv)).status_code == 403  # không phải TBM
    r = await api.c.post(f"/de-thi/bo/{ma_bo}/tra-lai", headers=tbm, json={"lyDo": "  "})
    assert r.status_code == 422  # trả lại không ghi lý do
    r = await api.c.post(f"/de-thi/bo/{ma_bo}/tra-lai", headers=tbm, json={"lyDo": "Câu 2 trùng ý"})
    assert r.json()["trangThai"] == "NHAP"
    await api.c.post(f"/de-thi/bo/{ma_bo}/gui-duyet", headers=gv)
    assert (await api.c.post(f"/de-thi/bo/{ma_bo}/duyet", headers=tbm)).json()["trangThai"] == "DA_DUYET"


# ---- UC03 ----
async def tao_ca(api, kt, bat_dau: datetime, thoi_luong=60, ma_hp="IT3120") -> int:
    ky = (await api.c.get("/ky-thi", headers=kt)).json()[0]["maKy"]
    r = await api.c.post(f"/ky-thi/{ky}/ca-thi", headers=kt,
                         json={"maHP": ma_hp, "batDau": bat_dau.isoformat(), "thoiLuong": thoi_luong, "phong": "P10"})
    assert r.status_code == 201, r.text
    return r.json()["maCa"]


async def test_uc03_chan_de_chua_duyet_va_trung_lich(api):
    kt = await api.login("khaothi")
    async with SessionLocal() as s:
        cho_duyet = (await s.execute(select(DeThi.ma_de).where(DeThi.trang_thai == "CHO_DUYET"))).scalars().first()
    demo = await ca_demo()
    ma_ca = await tao_ca(api, kt, demo.bat_dau + timedelta(minutes=30))  # giao giờ với ca demo
    r = await api.c.post(f"/ca-thi/{ma_ca}/de-thi", headers=kt, json={"dsMaDe": [cho_duyet]})
    assert r.status_code == 409 and r.json()["ma"] == "QT01"
    r = await api.c.post(f"/ca-thi/{ma_ca}/sinh-vien/import", headers=kt)  # qua ITrainingSystem (mock)
    kq = r.json()
    assert kq["daThem"] == [] and len(kq["trungLich"]) == 10 and kq["trungLich"][0]["maCaTrung"] == demo.ma_ca
    ma_ca2 = await tao_ca(api, kt, demo.bat_dau + timedelta(hours=3))
    kq = (await api.c.post(f"/ca-thi/{ma_ca2}/sinh-vien", headers=kt, json={"dsMaSV": ["20235001", "khong-co"]})).json()
    assert kq["daThem"] == ["20235001"] and kq["khongCoTaiKhoan"] == ["khong-co"]
    # dời ca 2 vào giờ ca demo → trùng lịch
    r = await api.c.patch(f"/ca-thi/{ma_ca2}", headers=kt, json={"batDau": demo.bat_dau.isoformat()})
    assert r.status_code == 409 and r.json()["ma"] == "QT03"


async def test_uc03_ca_da_bat_dau_thi_khoa_de(api):
    kt, tbm = await api.login("khaothi"), await api.login("tbm01")
    demo = await ca_demo()
    async with SessionLocal() as s:
        de = (await s.execute(select(DeThi).where(DeThi.ma_hp == "IT3120"))).scalars().first()
    tua_toi(demo.bat_dau, timedelta(minutes=1))
    tbm = await api.login("tbm01")
    kt = await api.login("khaothi")
    r = await api.c.delete(f"/ca-thi/{demo.ma_ca}/de-thi/{de.ma_de}", headers=kt)
    assert r.status_code == 409 and r.json()["ma"] == "QT01"
    r = await api.c.post(f"/de-thi/bo/{de.ma_bo}/tra-lai", headers=tbm, json={"lyDo": "x"})
    assert r.status_code == 409 and r.json()["ma"] == "QT01"
    r = await api.c.put(f"/cau-hoi/{de.cau_hoi[0].ma_ch}", headers=await api.login("gv01"), json=CAU_TN)
    assert r.status_code == 409  # câu trong đề đã duyệt không sửa được


# ---- UC06, UC09, UC07 ----
async def lam_va_nop(api, ma_sv: str, ca: CaThi, viet_tu_luan=True) -> int:
    h = {**await api.login(ma_sv), "X-Session-Id": f"sid-{ma_sv}"}
    bai = (await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers=h)).json()
    for cau in bai["de"]:
        nd = (str(cau["luaChon"][0]["maLC"]) if cau["loai"] == "TRAC_NGHIEM"
              else ("Bài viết" if viet_tu_luan else None))
        await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{cau['maCH']}", headers=h, json={"noiDung": nd})
    assert (await api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers=h)).status_code == 200
    return bai["maBL"]


async def test_uc06_uc09_uc07_cham_cong_bo_phuc_khao(api):
    ca = await ca_demo()
    tua_toi(ca.bat_dau, timedelta(minutes=1))
    ma_bl = await lam_va_nop(api, "20235001", ca)
    kt = await api.login("khaothi")
    assert (await api.c.post(f"/ca-thi/{ca.ma_ca}/cong-bo", headers=kt)).json()["ma"] == "CHUA_KET_THUC"
    tua_toi(ca.bat_dau, timedelta(minutes=ca.thoi_luong, seconds=5))
    await tu_nop_het_gio()  # 9 SV còn lại: Vắng thi / tự nộp
    async with SessionLocal() as s:
        for bl in (await s.execute(select(BaiLam).where(BaiLam.ma_ca == ca.ma_ca,
                                                        BaiLam.trang_thai == "CHO_VAO_THI"))).scalars():
            bl.vang_thi()
        await s.commit()
    kt = await api.login("khaothi")
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/cong-bo", headers=kt)
    assert r.status_code == 409 and r.json()["ma"] == "CHUA_CHAM_XONG"  # còn bài chưa chấm

    gv = await api.login("gv01")
    ct = (await api.c.get(f"/bai-lam/{ma_bl}/chi-tiet", headers=gv)).json()
    tu_luan = [c for c in ct["cauHoi"] if not c["tuCham"]]
    assert len(tu_luan) == 2 and all(c["diem"] is None for c in tu_luan)
    assert (await api.c.post(f"/bai-lam/{ma_bl}/gui-diem", headers=gv)).json()["ma"] == "CHUA_CHAM_XONG"
    r = await api.c.put(f"/tra-loi/{tu_luan[0]['maTL']}/diem", headers=gv, json={"diem": 1.5})
    assert r.status_code == 409 and r.json()["ma"] == "DIEM"  # vượt thang điểm câu (1.0)
    for c in tu_luan:
        assert (await api.c.put(f"/tra-loi/{c['maTL']}/diem", headers=gv, json={"diem": 0.5})).status_code == 200
    kq = (await api.c.post(f"/bai-lam/{ma_bl}/gui-diem", headers=gv)).json()
    # diem = 0.8 * (TN/8*10) + 0.2 * (1/2*10)
    tn = ct["diemTracNghiem"]
    assert kq["diem"] == float((Decimal("0.8") * Decimal(str(tn)) / 8 * 10 + Decimal("0.2") * 5).quantize(Decimal("0.01")))

    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/cong-bo", headers=kt)
    assert r.status_code == 200, r.text
    assert (await api.c.put(f"/tra-loi/{tu_luan[0]['maTL']}/diem", headers=gv, json={"diem": 1})).status_code == 409

    sv = await api.login("20235001")
    kq_sv = next(x for x in (await api.c.get("/sinh-vien/ket-qua", headers=sv)).json() if x["maBL"] == ma_bl)
    assert kq_sv["coThePhucKhao"] and kq_sv["diem"] == kq["diem"]
    assert (await api.c.post(f"/bai-lam/{ma_bl}/phuc-khao", headers=sv, json={"lyDo": "Câu tự luận 2"})).status_code == 201
    r = await api.c.post(f"/bai-lam/{ma_bl}/phuc-khao", headers=sv, json={"lyDo": "lần 2"})
    assert r.status_code == 409 and r.json()["ma"] == "QT08"
    pk = (await api.c.get("/phuc-khao?trangThai=CHO_XU_LY", headers=gv)).json()[0]
    await api.c.put(f"/tra-loi/{tu_luan[1]['maTL']}/diem", headers=gv, json={"diem": 1})
    xl = (await api.c.post(f"/phuc-khao/{pk['maPK']}/xu-ly", headers=gv, json={"phanHoi": "Cộng 0,5 câu 2"})).json()
    assert xl["diemCu"] == kq["diem"] and xl["diemMoi"] == round(kq["diem"] + 0.5, 2)  # tự luận 1.0→1.5/2: 0.2 × 2,5 = +0,5
    kq_sv = next(x for x in (await api.c.get("/sinh-vien/ket-qua", headers=sv)).json() if x["maBL"] == ma_bl)
    assert kq_sv["diem"] == xl["diemMoi"] and kq_sv["phucKhao"]["diemCu"] == kq["diem"]


async def test_uc07_qua_3_ngay_bi_tu_choi(api):
    async with SessionLocal() as s:
        ca = (await s.execute(select(CaThi).where(CaThi.da_cong_bo_diem.is_(True)))).scalar_one()
        bl = (await s.execute(select(BaiLam).where(BaiLam.ma_ca == ca.ma_ca, BaiLam.ma_sv == "20235002"))).scalar_one()
    tua_toi(ca.ngay_cong_bo_diem, timedelta(days=3, minutes=1))
    r = await api.c.post(f"/bai-lam/{bl.ma_bl}/phuc-khao", headers=await api.login("20235002"), json={"lyDo": "x"})
    assert r.status_code == 409 and r.json()["ma"] == "QT08"


# ---- UC10 ----
async def test_uc10_quan_ly_tai_khoan(api):
    qt = await api.login("admin")
    body = {"tenDangNhap": "gv01", "matKhau": "123456", "vaiTro": "lecturer", "hoTen": "Trùng", "maGV": "GV99"}
    r = await api.c.post("/admin/nguoi-dung", headers=qt, json=body)
    assert r.status_code == 409  # trùng tên đăng nhập
    ds = (await api.c.get("/admin/nguoi-dung?vaiTro=lecturer", headers=qt)).json()
    gv01 = next(x for x in ds if x["tenDangNhap"] == "gv01")
    token_cu = await api.login("gv01")
    r = await api.c.patch(f"/admin/nguoi-dung/{gv01['maND']}", headers=qt, json={"trangThai": "KHOA"})
    assert r.json()["trangThai"] == "KHOA"
    assert (await api.c.get("/auth/me", headers=token_cu)).status_code == 401  # JWT đang dùng bị vô hiệu
    r = await api.c.post("/auth/login", json={"tenDangNhap": "gv01", "matKhau": "123456"})
    assert r.status_code == 401  # tài khoản khóa không đăng nhập được
    await api.c.patch(f"/admin/nguoi-dung/{gv01['maND']}", headers=qt, json={"trangThai": "HOAT_DONG"})
    assert (await api.c.post("/auth/login", json={"tenDangNhap": "gv01", "matKhau": "123456"})).status_code == 200
    # cờ trưởng bộ môn: token cũ hết hiệu lực, đăng nhập lại mới có quyền UC08
    gv_cu = await api.login("gv01")
    clock.set_offset(timedelta(seconds=2))
    await api.c.patch(f"/admin/nguoi-dung/{gv01['maND']}", headers=qt, json={"laTruongBoMon": True})
    assert (await api.c.get("/auth/me", headers=gv_cu)).status_code == 401
    clock.set_offset(timedelta(seconds=4))
    assert (await api.c.get("/de-thi?trangThai=CHO_DUYET", headers=await api.login("gv01"))).status_code == 200
    # quản trị viên không tự khóa mình
    toi = (await api.c.get("/auth/me", headers=qt)).json()
    r = await api.c.patch(f"/admin/nguoi-dung/{toi['maND']}", headers=qt, json={"trangThai": "KHOA"})
    assert r.status_code == 409
    assert (await api.c.get("/admin/nguoi-dung", headers=await api.login("khaothi"))).status_code == 403


# ---- NFR06 ----
class BoChamDungSaiNhieuY(BoCham):
    """Loại 'Đúng/Sai nhiều ý': mỗi ý đúng được chia đều điểm câu. Chỉ thêm lớp này + đăng ký."""
    loai, phan, ten_hien_thi, tu_cham = "DUNG_SAI_NHIEU_Y", "TRAC_NGHIEM", "Đúng/Sai nhiều ý", True

    def cham(self, cau: list[CauCham], tra_loi: dict) -> KetQuaCham:
        kq = {}
        for c in cau:
            chon = set((tra_loi.get(c.ma_ch) or "").split(","))
            kq[c.ma_ch] = c.diem_toi_da if chon == c.dap_an else Decimal("0")
        return KetQuaCham(kq)

    def kiem_tra_cau_hoi(self, lua_chon):
        if len(lua_chon) < 2:
            raise self._loi("Cần ít nhất 2 ý")


def test_nfr06_them_loai_cau_chi_bang_mot_lop():
    registry._BO_CHAM["DUNG_SAI_NHIEU_Y"] = BoChamDungSaiNhieuY()
    try:
        cau = {"TRAC_NGHIEM": [CauCham(1, Decimal("1"), {"11"})],
               "DUNG_SAI_NHIEU_Y": [CauCham(2, Decimal("2"), {"21", "23"})]}
        th = cham_bai(cau, {1: "11", 2: "21,23"})
        assert th.diem_tn == Decimal("3") and th.tong_tn == Decimal("3") and not th.con_cho_gv
    finally:
        del registry._BO_CHAM["DUNG_SAI_NHIEU_Y"]
