"""ScheduleService — F04 Lập kỳ thi & ca thi, gán đề; F05 Gán SV, chặn trùng lịch (UC03)."""
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.email import IEmailService, email_service
from app.adapters.training import ITrainingSystem, training_system
from app.core import clock
from app.core.errors import du_lieu_sai, khong_thay, vi_pham
from app.models import CaThi, KyThi
from app.models.enums import TrangThaiDe
from app.repositories.ca_thi_repo import CaThiRepository
from app.repositories.de_thi_repo import DeThiRepository
from app.repositories.hoc_phan_repo import HocPhanRepository
from app.repositories.nguoi_dung_repo import NguoiDungRepository
from app.schemas import CaThiVao, SuaCaThiVao


class ScheduleService:
    def __init__(self, s: AsyncSession, dao_tao: ITrainingSystem = training_system,
                 email: IEmailService = email_service):
        self.s = s
        self.repo = CaThiRepository(s)
        self.de = DeThiRepository(s)
        self.hp = HocPhanRepository(s)
        self.nd = NguoiDungRepository(s)
        self.dao_tao, self.email = dao_tao, email

    # ---- kỳ thi ----
    async def tao_ky_thi(self, ten_ky: str, hoc_ky: str) -> KyThi:
        ky = KyThi(ten_ky=ten_ky, hoc_ky=hoc_ky)
        self.repo.them(ky)
        await self.s.commit()
        return ky

    async def danh_sach_ky_thi(self) -> list[KyThi]:
        return await self.repo.tat_ca_ky_thi()

    async def _ky(self, ma_ky: int) -> KyThi:
        ky = await self.repo.ky_thi(ma_ky)
        if ky is None:
            raise khong_thay("Không thấy kỳ thi")
        return ky

    # ---- ca thi ----
    async def tao_ca(self, ma_ky: int, v: CaThiVao) -> CaThi:
        await self._ky(ma_ky)
        if await self.hp.get(v.ma_hp) is None:
            raise khong_thay("Không thấy học phần")
        self._kiem_tra_gio(v.bat_dau)
        ca = CaThi(ma_ky=ma_ky, ma_hp=v.ma_hp, bat_dau=v.bat_dau, thoi_luong=v.thoi_luong, phong=v.phong,
                   trang_thai="CHUA_MO", da_cong_bo_lich=False, da_cong_bo_diem=False)
        self.repo.them(ca)
        await self.s.commit()
        return ca

    @staticmethod
    def _kiem_tra_gio(bat_dau: datetime) -> None:
        if bat_dau.tzinfo is None:
            raise du_lieu_sai("Giờ bắt đầu phải kèm múi giờ (ISO 8601, ví dụ 2027-01-15T08:00:00+07:00)")
        if bat_dau <= clock.now():
            raise du_lieu_sai("Giờ bắt đầu phải ở tương lai")

    async def lay_ca(self, ma_ca: int, khoa: bool = False) -> CaThi:
        ca = await self.repo.get(ma_ca, khoa=khoa)
        if ca is None:
            raise khong_thay("Không thấy ca thi")
        return ca

    async def ca_theo_ky(self, ma_ky: int) -> list[CaThi]:
        await self._ky(ma_ky)
        return await self.repo.theo_ky(ma_ky)

    def _chua_bat_dau(self, ca: CaThi) -> None:
        if ca.da_bat_dau(clock.now()):
            raise vi_pham("QT01", "Ca thi đã bắt đầu, không thay đổi được")

    async def sua_ca(self, ma_ca: int, v: SuaCaThiVao) -> CaThi:
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        bat_dau = v.bat_dau or ca.bat_dau
        thoi_luong = v.thoi_luong or ca.thoi_luong
        if v.bat_dau:
            self._kiem_tra_gio(v.bat_dau)
        if (bat_dau, thoi_luong) != (ca.bat_dau, ca.thoi_luong):
            ds_sv = [sv.ma_sv for sv in await self.repo.sinh_vien_cua_ca(ma_ca)]
            await self.repo.khoa_sinh_vien(ds_sv)
            trung = await self.repo.ca_trung_gio(ma_ca, bat_dau, bat_dau + timedelta(minutes=thoi_luong), ds_sv)
            if trung:
                raise vi_pham("QT03", "Giờ mới làm sinh viên bị trùng lịch", self._trung_dto(trung))
        ca.bat_dau, ca.thoi_luong = bat_dau, thoi_luong
        if v.phong is not None:
            ca.phong = v.phong
        await self.s.commit()
        return ca

    async def chi_tiet(self, ma_ca: int) -> dict:
        ca = await self.lay_ca(ma_ca)
        ds_gv = [await self.nd.giang_vien(m) for m in await self.repo.giam_thi_cua_ca(ma_ca)]
        return {"ca": ca, "deThi": [await self.de.get(m) for m in await self.repo.de_cua_ca(ma_ca)],
                "giamThi": [g for g in ds_gv if g], "sinhVien": await self.repo.sinh_vien_cua_ca(ma_ca)}

    # ---- gán đề (QT01) ----
    async def gan_de(self, ma_ca: int, ds_ma_de: list[int]) -> list[int]:
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        for ma_de in ds_ma_de:
            de = await self.de.get(ma_de)
            if de is None:
                raise khong_thay(f"Không thấy mã đề {ma_de}")
            if de.trang_thai != TrangThaiDe.DA_DUYET:
                raise vi_pham("QT01", f"Mã đề {ma_de} chưa được duyệt, không gán được")
            if de.ma_hp != ca.ma_hp:
                raise vi_pham("QT01", f"Mã đề {ma_de} thuộc học phần khác")
        await self.repo.gan_de(ma_ca, ds_ma_de)
        await self.s.commit()
        return await self.repo.de_cua_ca(ma_ca)

    async def go_de(self, ma_ca: int, ma_de: int) -> None:
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        await self.repo.go_de(ma_ca, ma_de)
        await self.s.commit()

    # ---- giám thị ----
    async def gan_giam_thi(self, ma_ca: int, ds_ma_gv: list[str]) -> list[str]:
        await self.lay_ca(ma_ca)
        hop_le = {g.ma_gv for g in await self.nd.giang_vien_theo_vai_tro("proctor")}
        sai = [m for m in ds_ma_gv if m not in hop_le]
        if sai:
            raise du_lieu_sai(f"Không phải tài khoản giám thị: {', '.join(sai)}")
        for m in ds_ma_gv:
            await self.repo.phan_cong(ma_ca, m)
        await self.s.commit()
        return await self.repo.giam_thi_cua_ca(ma_ca)

    async def bo_giam_thi(self, ma_ca: int, ma_gv: str) -> None:
        await self.repo.bo_phan_cong(ma_ca, ma_gv)
        await self.s.commit()

    # ---- sinh viên (QT03) ----
    @staticmethod
    def _trung_dto(trung) -> list[dict]:
        return [{"maSV": sv, "maCaTrung": ca, "batDau": bd.isoformat()} for sv, ca, bd in trung]

    async def them_sinh_vien(self, ma_ca: int, ds_ma_sv: list[str]) -> dict:
        """Thêm SV không trùng lịch; từ chối và trả danh sách SV trùng (QT03)."""
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        ds_ma_sv = sorted(set(ds_ma_sv))
        co_tk = {sv.ma_sv for sv in await self.nd.sinh_vien_nhieu(ds_ma_sv)}
        khong_tk = [m for m in ds_ma_sv if m not in co_tk]
        ung_vien = [m for m in ds_ma_sv if m in co_tk]
        await self.repo.khoa_sinh_vien(ung_vien)
        trung = await self.repo.ca_trung_gio(ma_ca, ca.bat_dau, ca.ket_thuc, ung_vien)
        sv_trung = {t[0] for t in trung}
        them = [m for m in ung_vien if m not in sv_trung]
        await self.repo.them_sinh_vien(ma_ca, them)
        await self.s.commit()
        return {"daThem": them, "trungLich": self._trung_dto(trung), "khongCoTaiKhoan": khong_tk}

    async def nhap_tu_dao_tao(self, ma_ca: int) -> dict:
        ca = await self.lay_ca(ma_ca)
        ky = await self._ky(ca.ma_ky)
        ds = await self.dao_tao.lay_danh_sach_sinh_vien(ca.ma_hp, ky.hoc_ky)
        if not ds:
            raise vi_pham("DAO_TAO", f"Hệ thống đào tạo không có danh sách lớp {ca.ma_hp} kỳ {ky.hoc_ky}")
        return await self.them_sinh_vien(ma_ca, [sv.ma_sv for sv in ds])

    async def xoa_sinh_vien(self, ma_ca: int, ma_sv: str) -> None:
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        await self.repo.xoa_sinh_vien(ma_ca, ma_sv)
        await self.s.commit()

    # ---- công bố lịch ----
    async def cong_bo_lich(self, ma_ca: int) -> CaThi:
        ca = await self.lay_ca(ma_ca, khoa=True)
        self._chua_bat_dau(ca)
        if not await self.repo.de_cua_ca(ma_ca):
            raise vi_pham("QT01", "Ca thi chưa được gán mã đề đã duyệt")
        ds_sv = [sv.ma_sv for sv in await self.repo.sinh_vien_cua_ca(ma_ca)]
        if not ds_sv:
            raise vi_pham("CA_THI", "Ca thi chưa có sinh viên")
        ds_gv = await self.repo.giam_thi_cua_ca(ma_ca)
        if not ds_gv:
            raise vi_pham("CA_THI", "Ca thi chưa phân công giám thị")
        ca.da_cong_bo_lich = True
        await self.s.commit()
        nguoi_nhan = await self.nd.email_sinh_vien(ds_sv) + await self.nd.email_giang_vien(ds_gv)
        await self.email.gui_lich_thi(ma_ca, nguoi_nhan)
        return ca
