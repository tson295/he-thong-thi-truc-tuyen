"""Tiêu chí nghiệm thu UC04 (đặc tả mục 14)."""
import asyncio
import json
from datetime import timedelta

from sqlalchemy import select

from app.db import SessionLocal
from app.models import BaiLam, LuaChon, SuKienViPham
from app.redis_client import redis
from app.services.exam_service import tu_nop_het_gio
from tests.conftest import ca_demo, tua_toi

SV = "20235001"
SID_A = "thiet-bi-A-123"
SID_B = "thiet-bi-B-456"


async def bat_dau(api, ten=SV, sid=SID_A):
    h = await api.login(ten)
    ca = await ca_demo()
    tua_toi(ca.bat_dau, timedelta(seconds=5))
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers={**h, "X-Session-Id": sid})
    assert r.status_code == 200, r.text
    return h, ca, r.json()


async def dap_an_dung(ma_ch: int) -> str:
    async with SessionLocal() as s:
        return str((await s.execute(select(LuaChon.ma_lc).where(LuaChon.ma_ch == ma_ch, LuaChon.la_dap_an))).scalar_one())


async def test_lich_thi_va_quy_che(api):
    h = await api.login(SV)
    ca = await ca_demo()
    lich = (await api.c.get("/sinh-vien/lich-thi", headers=h)).json()
    assert {x["maCa"] for x in lich} >= {ca.ma_ca}
    r = await api.c.get(f"/ca-thi/{ca.ma_ca}/phong-thi", headers=h)  # phòng mở 15 phút trước
    assert r.status_code == 200 and r.json()["quyChe"] and r.json()["coTheBatDau"] is False


async def test_2a_khong_co_ten_hoac_chua_toi_gio(api):
    qt = await api.login("admin")
    r = await api.c.post("/admin/nguoi-dung", headers=qt, json={
        "tenDangNhap": "sv_ngoai", "matKhau": "123456", "vaiTro": "student", "hoTen": "SV ngoài", "maSV": "20239999"})
    assert r.status_code == 201
    ca = await ca_demo()
    r = await api.c.get(f"/ca-thi/{ca.ma_ca}/phong-thi", headers=await api.login("sv_ngoai"))
    assert r.status_code == 403
    tua_toi(ca.bat_dau, -timedelta(minutes=20))  # trước giờ mở phòng
    r = await api.c.get(f"/ca-thi/{ca.ma_ca}/phong-thi", headers=await api.login(SV))
    assert r.status_code == 403


async def test_2b_vao_sau_15_phut_la_vang_thi(api):
    h = await api.login(SV)
    ca = await ca_demo()
    tua_toi(ca.bat_dau, timedelta(minutes=16))
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers={**h, "X-Session-Id": SID_A})
    assert r.status_code == 409 and r.json()["ma"] == "QT04"
    async with SessionLocal() as s:
        bl = (await s.execute(select(BaiLam).where(BaiLam.ma_sv == SV, BaiLam.ma_ca == ca.ma_ca))).scalar_one()
        assert bl.trang_thai == "VANG_THI"


async def test_nfr02_de_truoc_gio_403_va_khong_co_dap_an(api):
    h = await api.login(SV)
    ca = await ca_demo()
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers={**h, "X-Session-Id": SID_A})
    assert r.status_code == 403  # ca chưa bắt đầu
    _, _, bai = await bat_dau(api)
    assert len(bai["de"]) == 18
    assert "laDapAn" not in json.dumps(bai, default=str) and "dapAn" not in json.dumps(bai, default=str)
    r = await api.c.get(f"/de-thi/{bai['maDe']}", headers=h)  # API xem đề có đáp án: chỉ giảng viên
    assert r.status_code == 403


async def test_3a_hai_thiet_bi_khoa_phien_cu(api):
    h, ca, bai = await bat_dau(api)
    pubsub = redis.pubsub()
    await pubsub.subscribe("ws-events")
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers={**h, "X-Session-Id": SID_B})
    assert r.status_code == 200 and r.json()["maBL"] == bai["maBL"]  # cùng bài, tiếp tục phiên
    cau = bai["de"][0]
    r = await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{cau['maCH']}", headers={**h, "X-Session-Id": SID_A},
                        json={"noiDung": "x"})
    assert r.status_code == 409 and r.json()["ma"] == "QT05"  # thiết bị cũ bị khóa
    events = []
    for _ in range(10):
        m = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.2)
        if m:
            events.append(json.loads(m["data"])["event"])
    await pubsub.close()
    assert "vi-pham.canh-bao" in events and "phien.bi-khoa" in events
    async with SessionLocal() as s:
        sk = (await s.execute(select(SuKienViPham).where(SuKienViPham.ma_bl == bai["maBL"]))).scalars().all()
        assert [x.loai for x in sk] == ["DA_PHIEN"]


async def test_4a_mat_ket_noi_vao_lai_khong_mat_cau(api):
    h, ca, bai = await bat_dau(api)
    hs = {**h, "X-Session-Id": SID_A}
    chon = {}
    for cau in bai["de"][:5]:
        if cau["loai"] == "TRAC_NGHIEM":
            chon[cau["maCH"]] = str(cau["luaChon"][1]["maLC"])
            r = await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{cau['maCH']}", headers=hs,
                                json={"noiDung": chon[cau["maCH"]]})
            assert r.status_code == 200 and r.json()["daLuuLuc"]
    # vào lại (Tiếp tục phiên thi) trả đủ câu đã lưu
    r = await api.c.post(f"/ca-thi/{ca.ma_ca}/bai-lam", headers=hs)
    assert {int(k): v for k, v in r.json()["traLoi"].items() if v} == chon


async def test_4b_roi_tab_lan_3_bao_giam_thi(api):
    h, ca, bai = await bat_dau(api)
    hs = {**h, "X-Session-Id": SID_A}
    kq = [(await api.c.post(f"/bai-lam/{bai['maBL']}/su-kien", headers=hs, json={"loai": "ROI_TAB"})).json()
          for _ in range(3)]
    assert [k["soLanViPham"] for k in kq] == [1, 2, 3]
    assert [k["baoGiamThi"] for k in kq] == [False, False, True]


async def test_cham_trac_nghiem_ngay_khi_nop(api):
    h, ca, bai = await bat_dau(api)
    hs = {**h, "X-Session-Id": SID_A}
    for cau in bai["de"]:
        nd = await dap_an_dung(cau["maCH"]) if cau["loai"] == "TRAC_NGHIEM" else "Bài viết tự luận"
        assert (await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{cau['maCH']}", headers=hs,
                                json={"noiDung": nd})).status_code == 200
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers=hs)
    assert r.status_code == 200, r.text
    assert r.json()["trangThai"] == "DA_NOP"
    assert r.json()["diemTracNghiem"] == 8.0 and r.json()["tongDiemTracNghiem"] == 8.0
    r2 = await api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers=hs)  # idempotent
    assert r2.json() == r.json()
    r = await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{bai['de'][0]['maCH']}", headers=hs, json={"noiDung": "1"})
    assert r.status_code == 409  # bài đã khóa


async def test_star_a_het_gio_tu_nop_phan_da_luu(api):
    h, ca, bai = await bat_dau(api)
    cau = next(c for c in bai["de"] if c["loai"] == "TRAC_NGHIEM")
    dung = await dap_an_dung(cau["maCH"])
    await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{cau['maCH']}", headers={**h, "X-Session-Id": SID_A},
                    json={"noiDung": dung})
    tua_toi(ca.bat_dau, timedelta(minutes=ca.thoi_luong, seconds=1))
    assert await tu_nop_het_gio() == 1
    async with SessionLocal() as s:
        bl = await s.get(BaiLam, bai["maBL"])
        # câu tự luận bỏ trống được 0 điểm nên không còn câu chờ GV chấm → Đã chấm ngay
        assert bl.trang_thai == "DA_CHAM" and float(bl.diem_trac_nghiem) == cau["diem"]
        assert {tl.ma_ch: tl.noi_dung for tl in bl.tra_loi}[cau["maCH"]] == dung
        assert len(bl.tra_loi) == 18  # mọi câu của đề đều có bản ghi trả lời


async def test_nop_dong_thoi_voi_job_tu_nop_chi_cham_mot_lan(api):
    h, ca, bai = await bat_dau(api)
    hs = {**h, "X-Session-Id": SID_A}
    tua_toi(ca.bat_dau, timedelta(minutes=ca.thoi_luong, seconds=1))
    ket_qua = await asyncio.gather(api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers=hs),
                                   api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers=hs), tu_nop_het_gio())
    r1, r2, _ = ket_qua
    assert r1.status_code == r2.status_code == 200
    assert r1.json()["nopLuc"] == r2.json()["nopLuc"]  # cùng một lần nộp


async def test_cong_gio_keo_dai_han_nop(api):
    h, ca, bai = await bat_dau(api)
    gt = await api.login("giamthi01")
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/cong-gio", headers=gt, json={"phut": 10, "lyDo": "Mất điện"})
    assert r.status_code == 200
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/cong-gio", headers=gt, json={"phut": 6, "lyDo": "Lỗi mạng"})
    assert r.status_code == 409 and r.json()["ma"] == "QT07"  # tổng > 15 phút
    tua_toi(ca.bat_dau, timedelta(minutes=ca.thoi_luong + 5))
    assert await tu_nop_het_gio() == 0  # còn giờ nhờ cộng 10 phút
    r = await api.c.put(f"/bai-lam/{bai['maBL']}/tra-loi/{bai['de'][0]['maCH']}",
                        headers={**h, "X-Session-Id": SID_A}, json={"noiDung": "1"})
    assert r.status_code == 200


async def test_giam_thi_khong_thuoc_ca_va_dinh_chi_hai_buoc(api):
    h, ca, bai = await bat_dau(api)
    r = await api.c.get(f"/ca-thi/{ca.ma_ca}/phien", headers=await api.login("giamthi02"))
    assert r.status_code == 403
    gt = await api.login("giamthi01")
    phien = (await api.c.get(f"/ca-thi/{ca.ma_ca}/phien", headers=gt)).json()["phien"]
    assert len(phien) == 10 and any(p["trangThai"] == "DANG_LAM" for p in phien)
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/dinh-chi", headers=gt, json={"lyDo": "Dùng tài liệu"})
    assert r.json()["canXacNhan"] is True
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/dinh-chi?xacNhan=true", headers=gt, json={"lyDo": "Dùng tài liệu"})
    assert r.status_code == 200 and r.json()["trangThai"] == "DINH_CHI"
    r = await api.c.post(f"/bai-lam/{bai['maBL']}/nop", headers={**h, "X-Session-Id": SID_A})
    assert r.status_code == 409


async def _trang_thai(ma_bl: int) -> str:
    async with SessionLocal() as s:
        return (await s.get(BaiLam, ma_bl)).trang_thai


async def test_4a_mat_ket_noi_qua_30_giay_moi_tam_ngat(api):
    """Đặc tả mục 9: TAM_NGAT khi mất WebSocket quá 30 giây mà không có luuTraLoi; nối lại → DANG_LAM."""
    from app.services.exam_service import ExamService
    h, ca, bai = await bat_dau(api)
    ma_bl, hs = bai["maBL"], {**h, "X-Session-Id": SID_A}

    async def chay(ham, *a):
        async with SessionLocal() as s:
            return await getattr(ExamService(s), ham)(*a)

    await chay("cap_nhat_ket_noi", ma_bl, True)
    await chay("cap_nhat_ket_noi", ma_bl, False)  # mất WebSocket lúc +5s
    assert await chay("tam_ngat_mat_ket_noi") == 0 and await _trang_thai(ma_bl) == "DANG_LAM"

    tua_toi(ca.bat_dau, timedelta(seconds=25))  # vẫn lưu bài qua HTTP → chưa tạm ngắt
    cau = bai["de"][0]
    assert (await api.c.put(f"/bai-lam/{ma_bl}/tra-loi/{cau['maCH']}", headers=hs,
                            json={"noiDung": "x"})).status_code == 200
    tua_toi(ca.bat_dau, timedelta(seconds=45))
    assert await chay("tam_ngat_mat_ket_noi") == 0 and await _trang_thai(ma_bl) == "DANG_LAM"

    tua_toi(ca.bat_dau, timedelta(seconds=60))  # 35 giây không kết nối, không lưu
    assert await chay("tam_ngat_mat_ket_noi") == 1 and await _trang_thai(ma_bl) == "TAM_NGAT"
    await chay("cap_nhat_ket_noi", ma_bl, True)
    assert await _trang_thai(ma_bl) == "DANG_LAM"


async def test_dong_bo_nhap_dinh_ky_mat_redis_van_con_bai(api):
    """Đặc tả 7.3: nháp Redis được chép xuống TraLoi định kỳ; mất Redis vẫn chấm đúng phần đã đồng bộ."""
    from app.services.exam_service import ExamService
    h, ca, bai = await bat_dau(api)
    ma_bl, hs = bai["maBL"], {**h, "X-Session-Id": SID_A}
    cau = next(c for c in bai["de"] if c["luaChon"])
    assert (await api.c.put(f"/bai-lam/{ma_bl}/tra-loi/{cau['maCH']}", headers=hs,
                            json={"noiDung": await dap_an_dung(cau["maCH"])})).status_code == 200
    async with SessionLocal() as s:
        assert await ExamService(s).dong_bo_nhap() == 1
    async with SessionLocal() as s:
        assert await ExamService(s).dong_bo_nhap() == 0  # không có gì mới thì không ghi lại
    await redis.delete(f"draft:{ma_bl}", f"draft:{ma_bl}:meta")  # giả lập mất Redis
    r = await api.c.post(f"/bai-lam/{ma_bl}/nop", headers=hs)
    assert r.status_code == 200 and r.json()["diemTracNghiem"] > 0
