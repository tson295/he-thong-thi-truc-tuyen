from datetime import timedelta

import bcrypt
import jwt

from app.config import settings
from app.core import clock


def hash_mat_khau(mat_khau: str) -> str:
    return bcrypt.hashpw(mat_khau.encode(), bcrypt.gensalt()).decode()


def kiem_tra_mat_khau(mat_khau: str, mat_khau_hash: str) -> bool:
    return bcrypt.checkpw(mat_khau.encode(), mat_khau_hash.encode())


def tao_jwt(claims: dict) -> str:
    t = clock.now()
    payload = {**claims, "iat": int(t.timestamp()),
               "exp": int((t + timedelta(minutes=settings.jwt_expire_minutes)).timestamp())}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def doc_jwt(token: str) -> dict:
    """Kiểm hạn theo đồng hồ máy chủ (clock), cùng nguồn giờ với mọi quy tắc thời gian."""
    claims = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"],
                        options={"verify_exp": False, "verify_iat": False, "require": ["exp", "iat", "sub"]})
    if int(claims["exp"]) <= clock.now().timestamp():
        raise jwt.ExpiredSignatureError("Token đã hết hạn")
    return claims
