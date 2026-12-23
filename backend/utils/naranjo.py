"""Naranjo 药物不良反应概率量表计分工具。

来源：Naranjo CA, Busto U, Sellers EM, et al. A method for estimating the
probability of adverse drug reactions. Clin Pharmacol Ther. 1981;30(2):239-245.
参见 NCBI LiverTox 与 PubMed 公开资料。

答案编码：1=是(Yes)，2=否(No)，3=不知道(Don't know)。
"""
# 题号 -> {答案码: 分值}
SCORE_TABLE = {
    1: {1: 1, 2: 0, 3: 0},
    2: {1: 2, 2: -1, 3: 0},
    3: {1: 1, 2: 0, 3: 0},
    4: {1: 2, 2: -1, 3: 0},
    5: {1: -1, 2: 2, 3: 0},
    6: {1: -1, 2: 1, 3: 0},
    7: {1: 1, 2: 0, 3: 0},
    8: {1: 1, 2: 0, 3: 0},
    9: {1: 1, 2: 0, 3: 0},
    10: {1: 1, 2: 0, 3: 0},
}

# 分级码 -> 名称
GRADE_NAME = {1: "肯定", 2: "很可能", 3: "可能", 4: "可疑"}

QUESTION_TEXT = {
    1: "既往有该反应的确定性文献报道",
    2: "不良反应出现在给药之后",
    3: "停药或给予拮抗剂后反应好转",
    4: "再次给药后反应重现",
    5: "存在其他可单独导致该反应的原因",
    6: "给予安慰剂后反应重现",
    7: "血液或体液中有已知有毒浓度证据",
    8: "增量时反应加重或减量时减轻",
    9: "既往对相同或类似药物有类似反应",
    10: "有客观证据证实该事件",
}


def validate(answers: dict) -> None:
    """校验 10 题答案是否齐全合法。不合法抛出 ValueError。"""
    for i in range(1, 11):
        key = f"q{i}"
        if key not in answers:
            raise ValueError(f"缺少答案：{key}")
        value = answers[key]
        try:
            value = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{key} 答案必须是整数 1/2/3")
        if value not in (1, 2, 3):
            raise ValueError(f"{key} 答案只能是 1(是)/2(否)/3(不知道)")
        answers[key] = value  # 就地规整为 int


def calc(answers: dict) -> tuple[int, int]:
    """计算总分与分级。

    :param answers: {"q1": 1, "q2": 2, ..., "q10": 3}
    :return: (total_score, grade)，grade ∈ {1肯定,2很可能,3可能,4可疑}
    """
    validate(answers)
    total = sum(SCORE_TABLE[i][answers[f"q{i}"]] for i in range(1, 11))
    if total >= 9:
        grade = 1
    elif total >= 5:
        grade = 2
    elif total >= 1:
        grade = 3
    else:
        grade = 4
    return total, grade


def grade_name(grade: int) -> str:
    """分级码转中文名称。"""
    return GRADE_NAME.get(grade, "未知")
