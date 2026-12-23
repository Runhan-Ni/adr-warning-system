"""认证与密码安全：JWT 签发/校验 + BCrypt 加盐哈希。"""
from datetime import datetime, timedelta
from functools import wraps

import bcrypt
import jwt
from flask import g, request

from config import Config
from utils.response import fail


def hash_password(plain: str) -> str:
    """BCrypt 加盐哈希。每次 salt 不同，同一明文得到不同哈希。"""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_password(plain: str, hashed: str) -> bool:
    """校验明文与哈希是否匹配。"""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def issue_token(user: dict) -> str:
    """签发 JWT。payload 放用户 id 与角色，不放敏感信息。"""
    now = datetime.utcnow()
    payload = {
        "uid": user["id"],
        "username": user["username"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(hours=Config.JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> dict:
    """校验并解析 JWT，失败抛出 jwt.PyJWTError。"""
    return jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=["HS256"])


def _token_from_request() -> str | None:
    """从 Authorization: Bearer <token> 中提取 token。"""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth.split(" ", 1)[1].strip()
    return None


def token_required(fn):
    """装饰器：要求携带有效 JWT，解析后把当前用户放入 g.current_user。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _token_from_request()
        if not token:
            return fail(401, "未提供认证令牌", 401)
        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            return fail(401, "令牌已过期，请重新登录", 401)
        except jwt.PyJWTError:
            return fail(401, "令牌无效", 401)
        g.current_user = payload
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles: int):
    """装饰器：要求当前用户角色在 roles 内。须放在 @token_required 之后（下方）。"""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if user is None or user.get("role") not in roles:
                return fail(403, "无权限执行此操作", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def current_uid() -> int:
    """当前登录用户 id。"""
    return g.current_user["uid"]


def current_username() -> str:
    """当前登录用户名。"""
    return g.current_user.get("username", "unknown")
