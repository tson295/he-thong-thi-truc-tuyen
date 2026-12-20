"""Dịch vụ Email «external» (SMTP) — bản đầu mô phỏng."""
from abc import ABC, abstractmethod

from app.adapters.integration_log import ghi_log


class IEmailService(ABC):
    @abstractmethod
    async def gui_lich_thi(self, ma_ca: int, nguoi_nhan: list[str]) -> None: ...  # UC03: SV và giám thị

    @abstractmethod
    async def bao_co_ket_qua(self, ma_ca: int, nguoi_nhan: list[str]) -> None: ...  # UC09: không chứa điểm


class MockEmailService(IEmailService):
    async def gui_lich_thi(self, ma_ca: int, nguoi_nhan: list[str]) -> None:
        ghi_log("Email", "guiLichThi", {"maCa": ma_ca, "nguoiNhan": nguoi_nhan})

    async def bao_co_ket_qua(self, ma_ca: int, nguoi_nhan: list[str]) -> None:
        ghi_log("Email", "baoCoKetQua", {"maCa": ma_ca, "nguoiNhan": nguoi_nhan})


email_service: IEmailService = MockEmailService()
