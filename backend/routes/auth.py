"""认证接口：登录 / 退出 / 当前用户。"""
from flask import Blueprint, g, request

from utils import db
from utils.response import fail, ok
from utils.security import check_password, current_uid, issue_token, token_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not username or not password:
        return fail(400, "用户名或密码不能为空")

    user = db.query_one("SELECT * FROM sys_user WHERE username = %s", (username,))
    if not user:
        return fail(401, "用户名或密码错误", 401)
    if user["status"] != 1:
        return fail(403, "账号已被禁用", 403)
    if not check_password(password, user["password_hash"]):
        return fail(401, "用户名或密码错误", 401)

    token = issue_token(user)
    # 登录成功也记一笔（认证相关日志）
    try:
        with db.transaction():
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (user["id"], user["real_name"] or user["username"], "auth", "用户登录",
                 "user", user["id"], "JWT 登录成功", request.remote_addr),
            )
    except Exception:
        pass  # 日志写入失败不影响登录主流程

    return ok({
        "token": token,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "realName": user["real_name"],
            "role": user["role"],
        },
    })


@auth_bp.post("/logout")
@token_required
def logout():
    # JWT 无状态，服务端无需真正销毁；前端清除 token 即可。
    return ok(message="已退出登录")


@auth_bp.get("/me")
@token_required
def me():
    user = db.query_one(
        "SELECT id, username, real_name, role, status FROM sys_user WHERE id = %s",
        (current_uid(),),
    )
    if not user:
        return fail(404, "用户不存在", 404)
    return ok({
        "id": user["id"],
        "username": user["username"],
        "realName": user["real_name"],
        "role": user["role"],
    })
