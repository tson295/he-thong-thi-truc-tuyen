"""Lỗi nghiệp vụ. 409 kèm mã quy tắc (QT01…QT08) theo đặc tả mục 11.9."""
from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, status: int, ma: str, thong_diep: str, chi_tiet=None):
        self.status, self.ma, self.thong_diep, self.chi_tiet = status, ma, thong_diep, chi_tiet


def vi_pham(ma: str, thong_diep: str, chi_tiet=None) -> AppError:
    return AppError(409, ma, thong_diep, chi_tiet)


def khong_thay(thong_diep: str = "Không tìm thấy") -> AppError:
    return AppError(404, "KHONG_THAY", thong_diep)


def cam(thong_diep: str = "Không có quyền") -> AppError:
    return AppError(403, "KHONG_CO_QUYEN", thong_diep)


def du_lieu_sai(thong_diep: str, chi_tiet=None) -> AppError:
    return AppError(422, "DU_LIEU_SAI", thong_diep, chi_tiet)


async def app_error_handler(_: Request, exc: AppError):
    body = {"ma": exc.ma, "thongDiep": exc.thong_diep}
    if exc.chi_tiet is not None:
        body["chiTiet"] = exc.chi_tiet
    return JSONResponse(status_code=exc.status, content=body)
