"""生成初始化数据：3 个测试用户 + 60 条模拟 ADR 报告 + 评价 + 操作日志。

数据全部为模拟生成，患者编号用 P0001 形式，绝不含真实身份信息。
运行前先执行 database.sql 建表，再运行：python seed.py

设计要点：故意构造出四个评分等级都有样本，演示统计报表时图表才好看。
"""
import random
from datetime import date, timedelta

from utils import db
from utils.naranjo import calc
from utils.security import hash_password

random.seed(2026)

# ---------- 用户 ----------
USERS = [
    ("admin", "管理员", 3),
    ("pharm01", "李药师", 2),
    ("reporter01", "王医生", 1),
]

# ---------- 药品与反应池 ----------
DRUGS = [
    ("阿莫西林", "皮疹、瘙痒"),
    ("头孢曲松", "恶心、呕吐"),
    ("布洛芬", "胃部不适、黑便"),
    ("对乙酰氨基酚", "肝酶升高"),
    ("氯雷他定", "嗜睡、乏力"),
    ("二甲双胍", "腹泻、食欲减退"),
    ("阿托伐他汀", "肌肉酸痛"),
    ("奥美拉唑", "头痛、头晕"),
    ("万古霉素", "寒战、发热"),
    ("胰岛素", "低血糖、出汗"),
]
OUTCOMES = {1: "治愈", 2: "好转", 3: "未好转", 4: "有后遗症"}

# 四组答案模板，分别落在四个等级（校验过分值）
ANSWER_TEMPLATES = {
    # 肯定 definite：2+2+2+1+1+1 = 9
    1: {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 3, 9: 3, 10: 3},
    # 很可能 probable：2+2+2+1+1 = 8
    2: {1: 1, 2: 1, 4: 1, 5: 2, 6: 2, 3: 3, 7: 3, 8: 3, 9: 3, 10: 3},
    # 可能 possible：2+2 = 4
    3: {2: 1, 4: 1, 1: 3, 3: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 3, 10: 3},
    # 可疑 doubtful：全不知道 = 0
    4: {i: 3 for i in range(1, 11)},
}


def make_answers(base):
    """在模板基础上对 1~2 题做轻微扰动，保持等级基本稳定，数据更自然。"""
    a = dict(base)
    for _ in range(random.randint(0, 2)):
        q = random.randint(1, 10)
        if q in (2, 4, 5, 6):  # 这几题扰动大，少动
            continue
        a[q] = random.choice([1, 2, 3])
    return {f"q{i}": a[i] for i in range(1, 11)}


def write_log(conn, uid, name, module, operation, target_type, target_id, detail):
    """直接复用 seed 自己的连接写日志（不依赖 Flask 上下文的 db.execute）。"""
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO operation_log
               (operator_id, operator_name, module, operation, target_type, target_id, detail, ip)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (uid, name, module, operation, target_type, target_id, detail, "127.0.0.1"),
        )


def main():
    conn = db.connect()
    try:
        # 清空旧数据（顺序：子表先删），便于重复运行
        with conn.cursor() as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for t in ("operation_log", "naranjo_assessment", "adr_report", "sys_user"):
                cur.execute(f"TRUNCATE TABLE {t}")
            cur.execute("SET FOREIGN_KEY_CHECKS=1")

        # 1. 用户
        user_ids = []
        for username, real_name, role in USERS:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO sys_user (username,password_hash,real_name,role) VALUES (%s,%s,%s,%s)",
                    (username, hash_password("123456"), real_name, role),
                )
                user_ids.append(cur.lastrowid)
        conn.commit()
        print(f"[OK] 用户 {len(user_ids)} 个，密码均为 123456")

        # 2. 报告 + 评价 + 日志
        grade_plan = [1] * 12 + [2] * 18 + [3] * 18 + [4] * 12  # 60 条，四等级分布
        random.shuffle(grade_plan)
        today = date.today()
        n_report, n_assess = 0, 0

        for idx, target_grade in enumerate(grade_plan, start=1):
            drug, reaction = random.choice(DRUGS)
            onset = today - timedelta(days=random.randint(1, 180))
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO adr_report
                       (report_no,patient_code,patient_gender,patient_age,drug_name,
                        drug_batch,reaction_desc,onset_date,outcome,reporter_id)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        f"ADR-{today.year}-{idx:04d}",
                        f"P{idx:04d}",
                        random.choice([0, 1, 2]),
                        random.randint(18, 80),
                        drug,
                        f"B{random.randint(1000,9999)}",
                        f"使用该药品后出现{reaction}（模拟数据）",
                        onset,
                        random.choice(list(OUTCOMES.keys())),
                        user_ids[2],  # reporter01 上报
                    ),
                )
                report_id = cur.lastrowid
            n_report += 1

            # 该报告的评价（用模板，扰动后重算真实分级）
            answers = make_answers(ANSWER_TEMPLATES[target_grade])
            total, grade = calc(answers)
            qvals = tuple(answers[f"q{i}"] for i in range(1, 11))
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO naranjo_assessment
                       (report_id,assessor_id,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10,total_score,grade,comment)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (report_id, user_ids[1], *qvals, total, grade, "系统模拟评价"),
                )
            n_assess += 1

            # 关键操作日志：上报 + 评价各一条
            write_log(conn, user_ids[2], "王医生", "report", "上报ADR事件", "report", report_id,
                      f"报告编号 ADR-{today.year}-{idx:04d}，可疑药品 {drug}")
            write_log(conn, user_ids[1], "李药师", "assessment", "提交因果评价", "assessment", report_id,
                      f"总分 {total}，分级 {grade}")
        conn.commit()
        print(f"[OK] 报告 {n_report} 条，评价 {n_assess} 条，操作日志 {n_report * 2} 条")
        print("[OK] 四等级分布：肯定12 / 很可能18 / 可能18 / 可疑12（扰动后略有浮动）")
        print("[DONE] 你现在可以用 admin / pharm01 / reporter01（密码 123456）登录。")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
