"""记录追溯接口：全局操作日志 / 某报告的操作历史。"""
from flask import Blueprint, request

from utils import db
from utils.response import fail, ok, page
from utils.security import token_required

logs_bp = Blueprint("logs", __name__, url_prefix="/api")


@logs_bp.get("/logs")
@token_required
def list_logs():
    p_no = max(1, int(request.args.get("page", 1)))
    size = min(100, max(1, int(request.args.get("size", 20))))
    operator_id = request.args.get("operatorId")
    module = (request.args.get("module") or "").strip()
    start = request.args.get("startDate")
    end = request.args.get("endDate")

    where, params = ["1=1"], []
    if operator_id:
        where.append("operator_id = %s")
        params.append(int(operator_id))
    if module:
        where.append("module = %s")
        params.append(module)
    if start:
        where.append("created_at >= %s")
        params.append(start + " 00:00:00")
    if end:
        where.append("created_at <= %s")
        params.append(end + " 23:59:59")
    where_sql = " AND ".join(where)

    total = db.query_one(f"SELECT COUNT(*) AS n FROM operation_log WHERE {where_sql}",
                         tuple(params))["n"]
    rows = db.query_all(
        f"""SELECT id, operator_id, operator_name, module, operation,
                   target_type, target_id, detail, ip, created_at
            FROM operation_log WHERE {where_sql}
            ORDER BY id DESC LIMIT %s OFFSET %s""",
        tuple(params + [size, (p_no - 1) * size]),
    )
    return ok(page(total, rows, p_no, size))


@logs_bp.get("/reports/<int:rid>/logs")
@token_required
def report_logs(rid):
    if not db.query_one("SELECT id FROM adr_report WHERE id = %s", (rid,)):
        return fail(404, "报告不存在", 404)
    rows = db.query_all(
        """SELECT id, operator_name, module, operation, detail, ip, created_at
           FROM operation_log
           WHERE (target_type = 'report' AND target_id = %s)
              OR (target_type = 'assessment' AND target_id IN (
                    SELECT id FROM naranjo_assessment WHERE report_id = %s))
           ORDER BY id DESC""",
        (rid, rid),
    )
    return ok(rows)
