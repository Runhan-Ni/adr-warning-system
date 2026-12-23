"""统计报表接口：总览 / 分级分布 / 药品排名 / 时间趋势。

数据全部基于 adr_report + naranjo_assessment 做 GROUP BY，前端用 ECharts 出图。
"""
from flask import Blueprint, request

from utils import db
from utils.naranjo import grade_name
from utils.response import ok
from utils.security import token_required

stats_bp = Blueprint("stats", __name__, url_prefix="/api/stats")


@stats_bp.get("/overview")
@token_required
def overview():
    total = db.query_one("SELECT COUNT(*) AS n FROM adr_report")["n"]
    assessed = db.query_one(
        "SELECT COUNT(DISTINCT report_id) AS n FROM naranjo_assessment")["n"]
    avg = db.query_one("SELECT ROUND(AVG(total_score),2) AS v FROM naranjo_assessment")["v"]
    # 最新评价为"肯定"的报告数
    definite = db.query_one(
        """SELECT COUNT(*) AS n FROM naranjo_assessment a
           WHERE a.grade = 1 AND a.id = (
             SELECT MAX(id) FROM naranjo_assessment WHERE report_id = a.report_id)""")["n"]
    this_month = db.query_one(
        """SELECT COUNT(*) AS n FROM adr_report
           WHERE DATE_FORMAT(created_at, '%%Y-%%m') = DATE_FORMAT(CURDATE(), '%%Y-%%m')""")["n"]
    return ok({
        "totalReports": total,
        "assessedCount": assessed,
        "avgScore": avg,
        "definiteCount": definite,
        "thisMonthCount": this_month,
    })


@stats_bp.get("/by-grade")
@token_required
def by_grade():
    """按每份报告的"最新评价"分级统计，避免重复评价导致重复计数。"""
    rows = db.query_all(
        """SELECT a.grade AS grade, COUNT(*) AS count
           FROM naranjo_assessment a
           WHERE a.id = (SELECT MAX(id) FROM naranjo_assessment WHERE report_id = a.report_id)
           GROUP BY a.grade ORDER BY a.grade""")
    data = [{"grade": r["grade"], "gradeName": grade_name(r["grade"]), "count": r["count"]}
            for r in rows]
    return ok(data)


@stats_bp.get("/by-drug")
@token_required
def by_drug():
    limit = min(50, max(1, int(request.args.get("limit", 10))))
    rows = db.query_all(
        """SELECT drug_name AS drugName, COUNT(*) AS count
           FROM adr_report GROUP BY drug_name
           ORDER BY count DESC LIMIT %s""",
        (limit,),
    )
    return ok(rows)


@stats_bp.get("/trend")
@token_required
def trend():
    months = min(24, max(1, int(request.args.get("months", 6))))
    rows = db.query_all(
        """SELECT DATE_FORMAT(onset_date, '%%Y-%%m') AS month, COUNT(*) AS count
           FROM adr_report
           WHERE onset_date >= DATE_SUB(CURDATE(), INTERVAL %s MONTH)
           GROUP BY DATE_FORMAT(onset_date, '%%Y-%%m')
           ORDER BY month""",
        (months,),
    )
    return ok(rows)
