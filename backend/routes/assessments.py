"""因果评价接口：提交 / 历史 / 详情 / 修改。

核心业务：调用 NaranjoUtil 计分，分值由后端算，前端只传 10 个答案码。
提交与修改都在事务内完成——写评价表 + 写操作日志要么全成功要么全回滚。
"""
from flask import Blueprint, request

from utils import db
from utils.naranjo import calc, grade_name
from utils.response import fail, ok, page
from utils.security import current_uid, current_username, token_required

assessments_bp = Blueprint("assessments", __name__, url_prefix="/api")

Q_FIELDS = [f"q{i}" for i in range(1, 11)]


def _answers_from(data):
    """从请求体抽取 q1~q10 答案字典。"""
    return {q: data.get(q) for q in Q_FIELDS}


@assessments_bp.post("/reports/<int:rid>/assessments")
@token_required
def create_assessment(rid):
    report = db.query_one("SELECT id, report_no FROM adr_report WHERE id = %s", (rid,))
    if not report:
        return fail(404, "报告不存在", 404)
    data = request.get_json(silent=True) or {}
    answers = _answers_from(data)
    try:
        total, grade = calc(answers)  # 计分函数内含答案合法性校验
    except ValueError as exc:
        return fail(400, str(exc))

    try:
        with db.transaction():
            cols = ["report_id", "assessor_id"] + Q_FIELDS + ["total_score", "grade", "comment"]
            vals = ([rid, current_uid()] + [answers[q] for q in Q_FIELDS]
                    + [total, grade, (data.get("comment") or "")[:500]])
            placeholders = ",".join(["%s"] * len(cols))
            aid, _ = db.execute(
                f"INSERT INTO naranjo_assessment ({','.join(cols)}) VALUES ({placeholders})",
                tuple(vals),
            )
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (current_uid(), current_username(), "assessment", "提交因果评价",
                 "assessment", aid,
                 f"报告 {report['report_no']}：总分 {total}，分级 {grade_name(grade)}",
                 request.remote_addr),
            )
    except Exception as exc:
        return fail(500, f"提交评价失败：{exc}", 500)
    return ok({"id": aid, "totalScore": total, "grade": grade, "gradeName": grade_name(grade)},
              "评价成功")


@assessments_bp.get("/reports/<int:rid>/assessments")
@token_required
def list_assessments(rid):
    rows = db.query_all(
        """SELECT a.id, a.total_score, a.grade, a.comment, a.created_at,
                  u.real_name AS assessor_name
           FROM naranjo_assessment a
           LEFT JOIN sys_user u ON u.id = a.assessor_id
           WHERE a.report_id = %s ORDER BY a.id DESC""",
        (rid,),
    )
    for r in rows:
        r["gradeName"] = grade_name(r["grade"])
    return ok(rows)


@assessments_bp.get("/assessments/<int:aid>")
@token_required
def get_assessment(aid):
    row = db.query_one(
        """SELECT a.*, u.real_name AS assessor_name
           FROM naranjo_assessment a
           LEFT JOIN sys_user u ON u.id = a.assessor_id
           WHERE a.id = %s""",
        (aid,),
    )
    if not row:
        return fail(404, "评价记录不存在", 404)
    row["gradeName"] = grade_name(row["grade"])
    return ok(row)


@assessments_bp.put("/assessments/<int:aid>")
@token_required
def update_assessment(aid):
    old = db.query_one("SELECT * FROM naranjo_assessment WHERE id = %s", (aid,))
    if not old:
        return fail(404, "评价记录不存在", 404)
    data = request.get_json(silent=True) or {}
    answers = _answers_from(data)
    try:
        total, grade = calc(answers)
    except ValueError as exc:
        return fail(400, str(exc))

    try:
        with db.transaction():
            sets = ",".join(f"{q} = %s" for q in Q_FIELDS)
            vals = [answers[q] for q in Q_FIELDS] + [total, grade, aid]
            db.execute(
                f"UPDATE naranjo_assessment SET {sets}, total_score = %s, grade = %s WHERE id = %s",
                tuple(vals),
            )
            # 关键：把评分变化写进日志，作为"记录追溯"的证据
            detail = (f"总分 {old['total_score']}→{total}，"
                      f"分级 {grade_name(old['grade'])}→{grade_name(grade)}")
            db.execute(
                """INSERT INTO operation_log
                   (operator_id,operator_name,module,operation,target_type,target_id,detail,ip)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (current_uid(), current_username(), "assessment", "修改评价评分",
                 "assessment", aid, detail, request.remote_addr),
            )
    except Exception as exc:
        return fail(500, f"修改评价失败：{exc}", 500)
    return ok({"id": aid, "totalScore": total, "grade": grade, "gradeName": grade_name(grade)},
              "修改成功")
