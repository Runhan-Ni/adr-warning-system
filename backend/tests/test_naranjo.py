"""Naranjo 计分函数单元测试。

运行：python -m unittest discover -s tests -v

各题分值（是/否/不知道）：
  Q1 +1/0/0   Q2 +2/-1/0  Q3 +1/0/0   Q4 +2/-1/0  Q5 -1/+2/0
  Q6 -1/+1/0  Q7 +1/0/0   Q8 +1/0/0   Q9 +1/0/0   Q10 +1/0/0
分级：≥9 肯定(1) / 5-8 很可能(2) / 1-4 可能(3) / ≤0 可疑(4)
"""
import unittest

from utils.naranjo import calc, grade_name


def answers(**kwargs):
    """生成 10 题答案，默认全为"不知道"(3)，再用关键字覆盖。"""
    base = {f"q{i}": 3 for i in range(1, 11)}
    base.update(kwargs)
    return base


class TestNaranjo(unittest.TestCase):
    def test_all_unknown_is_doubtful(self):
        """全"不知道" → 0 分 → 可疑。"""
        self.assertEqual(calc(answers()), (0, 4))

    def test_max_score_is_13_definite(self):
        """所有加分项拉满 → 13 分 → 肯定。"""
        a = answers(q1=1, q2=1, q3=1, q4=1, q5=2, q6=2,
                    q7=1, q8=1, q9=1, q10=1)
        self.assertEqual(calc(a), (13, 1))

    def test_grade_boundary_9_definite(self):
        """9 分（肯定下界）：2+2+2+1+1+1。"""
        a = answers(q1=1, q2=1, q3=1, q4=1, q5=2, q6=2)
        self.assertEqual(calc(a), (9, 1))

    def test_grade_boundary_8_probable(self):
        """8 分（很可能上界）：2+2+2+1+1。"""
        a = answers(q1=1, q2=1, q4=1, q5=2, q6=2)
        self.assertEqual(calc(a), (8, 2))

    def test_grade_boundary_5_probable(self):
        """5 分（很可能下界）：2+2+1。"""
        a = answers(q2=1, q4=1, q6=2)
        self.assertEqual(calc(a), (5, 2))

    def test_grade_boundary_4_possible(self):
        """4 分（可能上界）：2+2。"""
        a = answers(q2=1, q4=1)
        self.assertEqual(calc(a), (4, 3))

    def test_grade_boundary_1_possible(self):
        """1 分（可能下界）：Q1 是。"""
        self.assertEqual(calc(answers(q1=1)), (1, 3))

    def test_negative_score_doubtful(self):
        """负分 → 可疑：Q2 答否 = -1。"""
        self.assertEqual(calc(answers(q2=2)), (-1, 4))

    def test_alternative_causes_inverted(self):
        """Q5/Q6 反向计分：答"否"加分，答"是"减分。"""
        self.assertEqual(calc(answers(q5=2, q6=2))[0], 3)   # +2 +1
        self.assertEqual(calc(answers(q5=1, q6=1))[0], -2)  # -1 -1

    def test_invalid_answer_rejected(self):
        """非法答案或缺题应被拒绝。"""
        with self.assertRaises(ValueError):
            calc(answers(q1=9))
        with self.assertRaises(ValueError):
            calc({"q1": 1})

    def test_answer_string_coerced(self):
        """前端传字符串数字应被规整为 int。"""
        total, grade = calc({f"q{i}": "3" for i in range(1, 11)})
        self.assertEqual((total, grade), (0, 4))

    def test_grade_name_mapping(self):
        self.assertEqual([grade_name(i) for i in range(1, 5)],
                         ["肯定", "很可能", "可能", "可疑"])


if __name__ == "__main__":
    unittest.main()
