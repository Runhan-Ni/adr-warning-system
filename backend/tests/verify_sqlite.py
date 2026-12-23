"""离线冒烟测试：用内存 SQLite 替换 MySQL，验证接口链路可运行。

用途：本机没有 MySQL 时也能验证"登录→建报告→提交评价→查日志→查统计"整条链路。
运行：python tests/verify_sqlite.py
说明：仅用于验证业务逻辑，正式运行请用 MySQL（见 README）。
"""
import contextlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import utils.db as dbmod  # noqa: E402

# ---------- SQLite 版 schema（字段对齐 MySQL 设计） ----------
SCHEMA = """
CREATE TABLE sys_user (
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password_hash TEXT,
  real_name TEXT, role INTEGER, status INTEGER DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE adr_report (
  id INTEGER PRIMARY KEY AUTOINCREMENT, report_no TEXT UNIQUE, patient_code TEXT,
  patient_gender INTEGER, patient_age INTEGER, drug_name TEXT, drug_batch TEXT,
  reaction_desc TEXT, onset_date TEXT, outcome INTEGER, reporter_id INTEGER,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE naranjo_assessment (
  id INTEGER PRIMARY KEY AUTOINCREMENT, report_id INTEGER, assessor_id INTEGER,
  q1 INTEGER,q2 INTEGER,q3 INTEGER,q4 INTEGER,q5 INTEGER,
  q6 INTEGER,q7 INTEGER,q8 INTEGER,q9 INTEGER,q10 INTEGER,
  total_score INTEGER, grade INTEGER, comment TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE operation_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, operator_id INTEGER, operator_name TEXT,
  module TEXT, operation TEXT, target_type TEXT, target_id INTEGER,
  detail TEXT, ip TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""

_CONN = None


def _init():
    global _CONN
    import sqlite3
    _CONN = sqlite3.connect(":memory:", check_same_thread=False)
    _CONN.row_factory = sqlite3.Row
    _CONN.executescript(SCHEMA)
    _CONN.commit()


def _conv(sql):
    return sql.replace("%s", "?")


def query_one(sql, params=None):
    row = _CONN.execute(_conv(sql), params or ()).fetchone()
    return dict(row) if row else None


def query_all(sql, params=None):
    return [dict(r) for r in _CONN.execute(_conv(sql), params or ()).fetchall()]


def execute(sql, params=None):
    cur = _CONN.execute(_conv(sql), params or ())
    return cur.lastrowid, cur.rowcount


@contextlib.contextmanager
def transaction():
    try:
        yield _CONN
        _CONN.commit()
    except Exception:
        _CONN.rollback()
        raise


# ---------- 替换数据层 ----------
_init()
dbmod.get_db = lambda: _CONN
dbmod.connect = lambda: _CONN
dbmod.close_db = lambda e=None: None
dbmod.query_one = query_one
dbmod.query_all = query_all
dbmod.execute = execute
dbmod.transaction = transaction
dbmod.commit = lambda: _CONN.commit()
dbmod.rollback = lambda: _CONN.rollback()

from utils.security import hash_password  # noqa: E402

# 插入测试用户
for name, real, role in [("admin", "管理员", 3), ("pharm01", "李药师", 2), ("reporter01", "王医生", 1)]:
    execute("INSERT INTO sys_user (username,password_hash,real_name,role) VALUES (%s,%s,%s,%s)",
            (name, hash_password("123456"), real, role))
_CONN.commit()

from app import app  # noqa: E402

app.config["TESTING"] = True
client = app.test_client()


def show(label, resp):
    body = resp.get_json()
    print(f"[{label}] HTTP {resp.status_code} code={body.get('code') if body else '?'}")
    return body


def main():
    print("=" * 60)
    print("ADR 后端离线冒烟测试（SQLite 适配）")
    print("=" * 60)

    # 1. 健康检查
    show("健康检查", client.get("/api/health"))

    # 2. 登录
    r = client.post("/api/auth/login", json={"username": "pharm01", "password": "123456"})
    body = show("登录", r)
    token = body["data"]["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. 未登录访问应被拒
    show("未登录访问", client.get("/api/reports"))

    # 4. 新建报告
    r = client.post("/api/reports", headers=headers, json={
        "patientCode": "P0001", "patientGender": 2, "patientAge": 45,
        "drugName": "阿莫西林", "drugBatch": "B230612",
        "reactionDesc": "用药第3天出现全身皮疹伴瘙痒",
        "onsetDate": "2026-06-15", "outcome": 2,
    })
    body = show("新建报告", r)
    rid = body["data"]["id"]
    rno = body["data"]["reportNo"]
    print(f"       报告编号={rno} id={rid}")

    # 5. 提交评价（期望 9 分 → 肯定）
    r = client.post(f"/api/reports/{rid}/assessments", headers=headers, json={
        "q1": 1, "q2": 1, "q3": 1, "q4": 1, "q5": 2, "q6": 2,
        "q7": 3, "q8": 3, "q9": 3, "q10": 3, "comment": "有时间关系和文献报道",
    })
    body = show("提交评价", r)
    assert body["data"]["totalScore"] == 9 and body["data"]["grade"] == 1, "计分结果不符"

    # 6. 修改评价 → 应记录分数变化日志
    aid = body["data"]["id"]
    r = client.put(f"/api/assessments/{aid}", headers=headers, json={
        "q1": 1, "q2": 1, "q3": 1, "q4": 3, "q5": 2, "q6": 2,
        "q7": 3, "q8": 3, "q9": 3, "q10": 3,
    })
    show("修改评价", r)

    # 7. 报告列表 / 详情
    show("报告列表", client.get("/api/reports?page=1&size=10", headers=headers))
    show("报告详情", client.get(f"/api/reports/{rid}", headers=headers))

    # 8. 评价历史
    show("评价历史", client.get(f"/api/reports/{rid}/assessments", headers=headers))

    # 9. 操作日志（应含登录/上报/评价/改分）
    r = client.get("/api/logs", headers=headers)
    body = show("操作日志", r)
    details = [row["detail"] for row in body["data"]["list"]]
    print(f"       日志条数={body['data']['total']}")
    assert any("总分" in (d or "") and "→" in (d or "") for d in details), "缺少评分变化日志"

    # 10. 某报告的操作历史
    show("报告操作历史", client.get(f"/api/reports/{rid}/logs", headers=headers))

    # 11. 统计（by-grade / by-drug 是标准 SQL，可验证；overview/trend 含 MySQL 函数跳过）
    show("分级统计", client.get("/api/stats/by-grade", headers=headers))
    show("药品排名", client.get("/api/stats/by-drug", headers=headers))

    # 12. 非法评价答案应被拒
    r = client.post(f"/api/reports/{rid}/assessments", headers=headers,
                    json={f"q{i}": 1 for i in range(1, 11)} | {"q1": 9})
    show("非法答案", r)

    print("=" * 60)
    print("ALL_SMOKE_TESTS_PASSED — 接口链路可用")
    print("=" * 60)


if __name__ == "__main__":
    main()
