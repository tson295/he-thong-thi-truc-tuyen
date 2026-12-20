"""BoCham là interface (Strategy, NFR06) [S23].

Thêm loại câu hỏi mới = thêm 1 lớp con của BoCham và đăng ký trong registry.py.
ExamService, GradingService, QuestionService không có if/switch theo loại câu.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.core.errors import du_lieu_sai


@dataclass
class CauCham:
    """Một câu trong mã đề, kèm đáp án — chỉ dùng ở máy chủ (NFR02)."""
    ma_ch: int
    diem_toi_da: Decimal
    dap_an: set[str]   # maLC đúng (dạng chuỗi); rỗng với câu tự luận


@dataclass
class KetQuaCham:
    diem_tung_cau: dict[int, Decimal | None]  # None = chờ giảng viên chấm

    @property
    def con_cho_gv(self) -> bool:
        return any(d is None for d in self.diem_tung_cau.values())


class BoCham(ABC):
    loai: str
    # Điểm của loại câu này tính vào phần nào của điểm cuối (tỷ lệ trắc nghiệm / tự luận của học phần)
    phan: Literal["TRAC_NGHIEM", "TU_LUAN"]
    ten_hien_thi: str
    tu_cham: bool  # False: câu chờ giảng viên chấm (UC06)

    @abstractmethod
    def cham(self, cau: list[CauCham], tra_loi: dict[int, str | None]) -> KetQuaCham: ...

    @abstractmethod
    def kiem_tra_cau_hoi(self, lua_chon: list[tuple[str, bool]]) -> None:
        """UC01: kiểm tra cấu trúc câu hỏi trước khi lưu; sai thì raise du_lieu_sai."""

    @staticmethod
    def _loi(thong_diep: str):
        return du_lieu_sai(thong_diep)
