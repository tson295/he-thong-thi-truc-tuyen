from enum import StrEnum


class VaiTro(StrEnum):
    STUDENT = "student"
    LECTURER = "lecturer"
    PROCTOR = "proctor"
    OFFICER = "officer"
    ADMIN = "admin"


class LoaiCauHoi(StrEnum):
    TRAC_NGHIEM = "TRAC_NGHIEM"
    TU_LUAN = "TU_LUAN"


class DoKho(StrEnum):
    DE = "DE"
    TB = "TB"
    KHO = "KHO"


class TrangThaiDe(StrEnum):  # QT01
    NHAP = "NHAP"
    CHO_DUYET = "CHO_DUYET"
    DA_DUYET = "DA_DUYET"


class TrangThaiCa(StrEnum):
    CHUA_MO = "CHUA_MO"
    DANG_THI = "DANG_THI"
    DA_KET_THUC = "DA_KET_THUC"


class TrangThaiBaiLam(StrEnum):  # 9 trạng thái [S25]
    CHO_VAO_THI = "CHO_VAO_THI"
    DANG_LAM = "DANG_LAM"
    TAM_NGAT = "TAM_NGAT"
    DA_NOP = "DA_NOP"
    DA_CHAM = "DA_CHAM"
    DA_CONG_BO = "DA_CONG_BO"
    VANG_THI = "VANG_THI"
    DINH_CHI = "DINH_CHI"
    DANG_PHUC_KHAO = "DANG_PHUC_KHAO"


class LoaiSuKien(StrEnum):
    ROI_TAB = "ROI_TAB"
    THOAT_TOAN_MAN_HINH = "THOAT_TOAN_MAN_HINH"
    DA_PHIEN = "DA_PHIEN"


class TrangThaiPhucKhao(StrEnum):
    CHO_XU_LY = "CHO_XU_LY"
    DA_XU_LY = "DA_XU_LY"
