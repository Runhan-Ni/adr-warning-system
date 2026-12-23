"""事件上报接口：新建 / 列表 / 详情 / 修改 / 删除。"""
from flask import Blueprint, request

from utils import db
from utils.response import fail, ok, page
from utils.security import current_uid, current_username, token_required

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")

# 新建报告允许的前端字段
CREATE_FIELDS = {
    "patientCode": "patient_code",
    "patientGender": "patient_gender",
    "patientAge": "patient_age",
    "drugName": "drug_name",
    "drugBatch": "drug_batch",
    "reactionDesc": "reaction_desc",
    "onsetDate": "onset_date",
    "outcome": "outcome",
}
REQUIRED = ("patientCode", "drugName", "reactionDesc", "onsetDate")


def _next_report_no():
    """生成报告编号 ADR-<年份>-<4位序号>，在事务内调用保证连续。"""
    year = __import__("datetime").date.today().year
    prefix = f"ADR-{year}-"
    row = db.query_one(
        "SELECT report_no FROM adr_report WHERE report_no LIKE %s ORDER BY report_no DESC LIMIT 1",
        (prefix + "%",),
    )
    seq = 1
    if row:
        try:
            seq = int(row["report_no"].rsplit("-", 1)[1]) + 1
        except (ValueError, IndexError):
            seq = 1
    return f"{prefix}{seq:04d}"


@reports_bp.post("")
@token_required
def create_report():
    data = request.get_json(silent=True) or {}
    for key in REQUIRED:
        if not data.get(key):
            return fail(400, f"缺少必填字段：{key}")

    try:
        with db.transaction():
            report_no = _next_report_no()
            cols = ["report_no", "reporter_id"] + [CREATE_FIELDS[k] for k in CREATE_FIELDS if k in data]
            vals = [report_no, current_uid()] + [data[k] for k in CREATE_FIELDS if k in data]
            placeholders = ",".join(["%s"] * len(cols))
            rid, _ = db.execute(
                f"INSERT INTO adr_report ({','.join(cols)}) VALUES ({placeholders})",
                tuple(vals),
            )
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (current_uid(), current_username(), "report", "上报ADR事件", "report", rid,
                 f"报告编号 {report_no}，药品 {data.get('drugName')}", request.remote_addr),
            )
    except Exception as exc:
        return fail(500, f"创建失败：{exc}", 500)
    return ok({"id": rid, "reportNo": report_no}, "创建成功")


@reports_bp.get("")
@token_required
def list_reports():
    p_no = max(1, int(request.args.get("page", 1)))
    size = min(100, max(1, int(request.args.get("size", 10))))
    keyword = (request.args.get("keyword") or "").strip()
    grade = request.args.get("grade")
    start = request.args.get("startDate")
    end = request.args.get("endDate")

    where, params = ["1=1"], []
    if keyword:
        where.append("(r.drug_name LIKE %s OR r.report_no LIKE %s OR r.patient_code LIKE %s)")
        kw = f"%{keyword}%"
        params += [kw, kw, kw]
    if start:
        where.append("r.onset_date >= %s")
        params.append(start)
    if end:
        where.append("r.onset_date <= %s")
        params.append(end)
    if grade:
        # 按"最新一次评价"的分级筛选
        where.append("a.grade = %s")
        params.append(int(grade))
    where_sql = " AND ".join(where)

    total = db.query_one(
        f"""SELECT COUNT(*) AS n FROM adr_report r
            LEFT JOIN naranjo_assessment a ON a.id = (
                SELECT id FROM naranjo_assessment WHERE report_id = r.id ORDER BY id DESC LIMIT 1)
            WHERE {where_sql}""",
        tuple(params),
    )["n"]

    rows = db.query_all(
        f"""SELECT r.id, r.report_no, r.patient_code, r.drug_name, r.onset_date,
                   r.outcome, r.created_at, a.total_score, a.grade
            FROM adr_report r
            LEFT JOIN naranjo_assessment a ON a.id = (
                SELECT id FROM naranjo_assessment WHERE report_id = r.id ORDER BY id DESC LIMIT 1)
            WHERE {where_sql}
            ORDER BY r.id DESC LIMIT %s OFFSET %s""",
        tuple(params + [size, (p_no - 1) * size]),
    )
    return ok(page(total, rows, p_no, size))


@reports_bp.get("/<int:rid>")
@token_required
def get_report(rid):
    report = db.query_one("SELECT * FROM adr_report WHERE id = %s", (rid,))
    if not report:
        return fail(404, "报告不存在", 404)
    assessments = db.query_all(
        """SELECT id, total_score, grade, comment, created_at
           FROM naranjo_assessment WHERE report_id = %s ORDER BY id DESC""",
        (rid,),
    )
    report["assessments"] = assessments
    return ok(report)


@reports_bp.put("/<int:rid>")
@token_required
def update_report(rid):
    report = db.query_one("SELECT id FROM adr_report WHERE id = %s", (rid,))
    if not report:
        return fail(404, "报告不存在", 404)
    data = request.get_json(silent=True) or {}
    updates = {CREATE_FIELDS[k]: data[k] for k in CREATE_FIELDS if k in data}
    if not updates:
        return fail(400, "没有可更新的字段")

    try:
        with db.transaction():
            sets = ",".join(f"{col} = %s" for col in updates)
            db.execute(
                f"UPDATE adr_report SET {sets} WHERE id = %s",
                tuple(list(updates.values()) + [rid]),
            )
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (current_uid(), current_username(), "report", "修改ADR事件", "report", rid,
                 f"修改字段：{','.join(updates.keys())}", request.remote_addr),
            )
    except Exception as exc:
        return fail(500, f"更新失败：{exc}", 500)
    return ok(message="更新成功")


@reports_bp.delete("/<int:rid>")
@token_required
def delete_report(rid):
    report = db.query_one("SELECT id FROM adr_report WHERE id = %s", (rid,))
    if not report:
        return fail(404, "报告不存在", 404)
    try:
        with db.transaction():
            # 先删子表评价，再删主表，保持引用完整
            db.execute("DELETE FROM naranjo_assessment WHERE report_id = %s", (rid,))
            db.execute("DELETE FROM adr_report WHERE id = %s", (rid,))
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (current_uid(), current_username(), "report", "删除ADR事件", "report", rid,
                 f"删除报告 id={rid} 及其评价记录", request.remote_addr),
            )
    except Exception as exc:
        return fail(500, f"删除失败：{exc}", 500)
    return ok(message="删除成功")
