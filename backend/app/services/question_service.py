"""QuestionService — F01 Quản lý câu hỏi, thống kê độ khó (UC01)."""
import io

from openpyxl import Workbook, load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError, cam, du_lieu_sai, khong_thay, vi_pham
from app.grading.registry import lay_bo_cham
from app.models import CauHoi, LuaChon
from app.repositories.cau_hoi_repo import CauHoiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.schemas import CauHoiVao, LuaChonVao

COT_MAU = ["noiDung", "loai", "chuong", "doKho", "A", "B", "C", "D", "dapAn"]


class QuestionService:
    def __init__(self, s: AsyncSession):
        self.s = s
        self.repo = CauHoiRepository(s)
        self.hp = HocPhanRepository(s)

    async def _hoc_phan(self, ma_hp: str):
        hp = await self.hp.get(ma_hp)
        if hp is None:
            raise khong_thay("Không thấy học phần")
        return hp

    async def danh_sach(self, ma_hp: str, chuong=None, do_kho=None, loai=None) -> list[CauHoi]:
        await self._hoc_phan(ma_hp)
        return await self.repo.loc(ma_hp, chuong, do_kho, loai)

    def _kiem_tra(self, v: CauHoiVao) -> None:
        # Mỗi loại câu tự kiểm tra cấu trúc của mình (Strategy) — không if/switch theo loại ở đây
        lay_bo_cham(v.loai).kiem_tra_cau_hoi([(lc.noi_dung, lc.la_dap_an) for lc in v.lua_chon])

    async def _canh_bao_trung(self, ma_hp: str, v: CauHoiVao, bo_qua: int | None = None) -> None:
        if v.bo_qua_canh_bao_trung:
            return
        trung = await self.repo.trung_noi_dung(ma_hp, v.noi_dung, bo_qua)
        if trung:
            raise AppError(409, "TRUNG_NOI_DUNG", "Đã có câu hỏi trùng nội dung trong học phần. Gửi lại với "
                           "boQuaCanhBaoTrung = true nếu vẫn muốn lưu.", {"maCH": trung.ma_ch})

    @staticmethod
    def _lua_chon(ds: list[LuaChonVao]) -> list[LuaChon]:
        return [LuaChon(noi_dung=lc.noi_dung, la_dap_an=lc.la_dap_an, thu_tu=i + 1) for i, lc in enumerate(ds)]

    async def them(self, ma_hp: str, ma_gv: str, v: CauHoiVao) -> CauHoi:
        await self._hoc_phan(ma_hp)
        self._kiem_tra(v)
        await self._canh_bao_trung(ma_hp, v)
        ch = CauHoi(ma_hp=ma_hp, ma_gv=ma_gv, noi_dung=v.noi_dung, loai=v.loai, chuong=v.chuong,
                    do_kho=v.do_kho, an=False, lua_chon=self._lua_chon(v.lua_chon))
        self.repo.them(ch)
        await self.s.commit()
        return ch

    async def _cua_toi(self, ma_ch: int, ma_gv: str) -> CauHoi:
        ch = await self.repo.get(ma_ch)
        if ch is None or ch.an:
            raise khong_thay("Không thấy câu hỏi")
        if ch.ma_gv != ma_gv:
            raise cam("Chỉ người soạn mới sửa, ẩn được câu hỏi")
        return ch

    async def sua(self, ma_ch: int, ma_gv: str, v: CauHoiVao) -> CauHoi:
        ch = await self._cua_toi(ma_ch, ma_gv)
        if await self.repo.dang_dung_trong_de(ma_ch):
            raise vi_pham("QT01", "Câu hỏi đã nằm trong đề chờ duyệt hoặc đã duyệt, không sửa được. "
                                  "Hãy ẩn câu này và thêm câu mới.")
        self._kiem_tra(v)
        await self._canh_bao_trung(ch.ma_hp, v, bo_qua=ma_ch)
        ch.noi_dung, ch.loai, ch.chuong, ch.do_kho = v.noi_dung, v.loai, v.chuong, v.do_kho
        ch.lua_chon = self._lua_chon(v.lua_chon)
        await self.s.commit()
        return ch

    async def an(self, ma_ch: int, ma_gv: str) -> None:
        """Ẩn (không xóa) để đề cũ vẫn tham chiếu được."""
        ch = await self._cua_toi(ma_ch, ma_gv)
        ch.an = True
        await self.s.commit()

    # ---- nhập từ file Excel mẫu ----
    @staticmethod
    def file_mau() -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "CauHoi"
        ws.append(COT_MAU)
        ws.append(["Biểu đồ nào mô tả tương tác theo thời gian?", "TRAC_NGHIEM", 3, "DE",
                   "Biểu đồ lớp", "Biểu đồ trình tự", "Biểu đồ gói", "Biểu đồ triển khai", "B"])
        ws.append(["Trình bày ưu, nhược điểm của kiến trúc phân tầng.", "TU_LUAN", 4, "KHO", "", "", "", "", ""])
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    async def nhap_excel(self, ma_hp: str, ma_gv: str, noi_dung_file: bytes) -> dict:
        await self._hoc_phan(ma_hp)
        try:
            ws = load_workbook(io.BytesIO(noi_dung_file), read_only=True).active
            rows = list(ws.iter_rows(values_only=True))
        except Exception:
            raise du_lieu_sai("File không phải Excel (.xlsx) hợp lệ") from None
        if not rows or [str(c).strip() if c is not None else "" for c in rows[0][:len(COT_MAU)]] != COT_MAU:
            raise du_lieu_sai(f"File sai mẫu: dòng 1 phải là {', '.join(COT_MAU)}")
        loi, hop_le = [], []
        for so_dong, row in enumerate(rows[1:], start=2):
            cot = [("" if c is None else str(c).strip()) for c in (list(row) + [None] * 9)[:9]]
            if not any(cot):
                continue
            nd, loai, chuong, do_kho, *dap, dap_an = cot
            try:
                lua_chon = [LuaChonVao(noi_dung=x, la_dap_an=(chr(65 + i) == dap_an.upper()))
                            for i, x in enumerate(dap) if x]
                v = CauHoiVao(noi_dung=nd, loai=loai, chuong=int(float(chuong)), do_kho=do_kho,
                              lua_chon=lua_chon, bo_qua_canh_bao_trung=True)
                self._kiem_tra(v)
                if await self.repo.trung_noi_dung(ma_hp, nd):
                    raise du_lieu_sai("Trùng nội dung với câu đã có")
                hop_le.append(v)
            except AppError as e:
                loi.append({"dong": so_dong, "loi": e.thong_diep})
            except Exception as e:  # sai kiểu dữ liệu (chương không phải số, độ khó sai…)
                loi.append({"dong": so_dong, "loi": f"Dữ liệu không hợp lệ: {str(e).splitlines()[0]}"})
        if loi:  # báo dòng lỗi, không nhập phần nào để người dùng sửa file rồi nhập lại
            raise du_lieu_sai(f"File có {len(loi)} dòng lỗi, chưa nhập câu nào", loi)
        for v in hop_le:
            self.repo.them(CauHoi(ma_hp=ma_hp, ma_gv=ma_gv, noi_dung=v.noi_dung, loai=v.loai, chuong=v.chuong,
                                  do_kho=v.do_kho, an=False, lua_chon=self._lua_chon(v.lua_chon)))
        await self.s.commit()
        return {"soCauDaNhap": len(hop_le)}

    async def thong_ke(self, ma_hp: str) -> list[dict]:
        """PP8: tỷ lệ đúng theo câu để chỉnh độ khó."""
        cau = {c.ma_ch: c for c in await self.repo.loc(ma_hp, ca_an=True)}
        ket_qua = []
        for ma_ch, so_luot, so_dung in await self.repo.thong_ke(ma_hp):
            c = cau.get(ma_ch)
            if c is None:
                continue
            ty_le = so_dung / so_luot if so_luot else 0
            goi_y = "Quá dễ" if ty_le > 0.85 else "Quá khó" if ty_le < 0.2 else "Phù hợp"
            ket_qua.append({"maCH": ma_ch, "noiDung": c.noi_dung, "chuong": c.chuong, "doKho": c.do_kho,
                            "loai": c.loai, "soLuot": so_luot, "soDung": so_dung,
                            "tyLeDung": round(ty_le, 3), "nhanXet": goi_y})
        return sorted(ket_qua, key=lambda r: r["tyLeDung"])
