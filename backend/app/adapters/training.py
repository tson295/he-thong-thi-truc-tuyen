"""Hệ thống quản lý đào tạo «external» — bản đầu mô phỏng [S4, S20]."""
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.adapters.integration_log import ghi_log
from app.config import settings


@dataclass
class SinhVienDTO:
    ma_sv: str
    ho_ten: str
    lop: str | None = None


@dataclass
class DiemDTO:
    ma_sv: str
    diem: float | None
    trang_thai: str


class ITrainingSystem(ABC):
    @abstractmethod
    async def lay_danh_sach_sinh_vien(self, ma_hp: str, hoc_ky: str) -> list[SinhVienDTO]: ...  # UC03

    @abstractmethod
    async def day_diem(self, ma_ca: int, bang_diem: list[DiemDTO]) -> None: ...  # UC09


class MockTrainingSystem(ITrainingSystem):
    async def lay_danh_sach_sinh_vien(self, ma_hp: str, hoc_ky: str) -> list[SinhVienDTO]:
        data = json.loads(settings.training_seed.read_text(encoding="utf-8"))
        ds = data.get("lopHocPhan", {}).get(f"{ma_hp}|{hoc_ky}", [])
        sv = {s["maSV"]: s for s in data.get("sinhVien", [])}
        ghi_log("DaoTao", "layDanhSachSinhVien", {"maHP": ma_hp, "hocKy": hoc_ky, "soSV": len(ds)})
        return [SinhVienDTO(m, sv.get(m, {}).get("hoTen", m), sv.get(m, {}).get("lop")) for m in ds]

    async def day_diem(self, ma_ca: int, bang_diem: list[DiemDTO]) -> None:
        ghi_log("DaoTao", "dayDiem", {"maCa": ma_ca, "bangDiem": [d.__dict__ for d in bang_diem]})


training_system: ITrainingSystem = MockTrainingSystem()
