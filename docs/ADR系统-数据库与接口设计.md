# ADR 上报与因果评价系统 — 数据库与接口设计

> 版本 v1.0 ｜ 面向后端开发 ｜ 技术栈：MySQL 8.0 + SpringBoot/Flask + 前后端分离
> 数据约定：全部使用模拟/脱敏数据，禁止真实患者姓名、身份证、病历号。

---

## 一、技术约定

| 项目 | 约定 |
|---|---|
| 数据库 | MySQL 8.0，字符集 `utf8mb4`，排序规则 `utf8mb4_unicode_ci` |
| 表名前缀 | 业务表无前缀，系统表用 `sys_` |
| 主键 | 统一 `BIGINT AUTO_INCREMENT`，字段名 `id` |
| 时间字段 | `created_at` / `updated_at`，类型 `DATETIME`，默认值 `CURRENT_TIMESTAMP` |
| 密码存储 | BCrypt 加盐哈希，存 `password_hash`，**绝不存明文** |
| 认证方式 | JWT，请求头 `Authorization: Bearer <token>` |
| 统一响应 | `{ "code": 0, "message": "ok", "data": {...} }`，`code=0` 表示成功 |
| 分页参数 | `page`（从 1 开始）、`size`，响应带 `total` |

---

## 二、数据库设计

### 2.1 表关系总览

```
sys_user (用户)
   │ 1:N  reporter_id
   ▼
adr_report (ADR事件报告)  ──1:N──▶  naranjo_assessment (因果评价)
   │                                      ▲
   │ 关键操作                              │ assessor_id (评价人)
   ▼                                      │
operation_log (操作日志)  ◀──── 评价变更也记日志 ────┘
```

- 一个用户可上报多个事件、评价多条记录；
- 一个事件可有多个评价记录（保留修改历史，不覆盖）；
- 上报、修改、评价、评分变更等关键操作全部写入 `operation_log`。

### 2.2 建表语句（DDL）

#### 表 1：`sys_user` 用户表

```sql
CREATE TABLE sys_user (
  id             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  username       VARCHAR(50)  NOT NULL COMMENT '登录名',
  password_hash  VARCHAR(255) NOT NULL COMMENT '密码BCrypt加盐哈希',
  real_name      VARCHAR(50)  DEFAULT NULL COMMENT '姓名(内部人员，非患者)',
  role           TINYINT      NOT NULL DEFAULT 1 COMMENT '角色:1上报员 2药师 3管理员',
  status         TINYINT      NOT NULL DEFAULT 1 COMMENT '状态:1启用 0禁用',
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';
```

#### 表 2：`adr_report` ADR 事件报告表

```sql
CREATE TABLE adr_report (
  id             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  report_no      VARCHAR(32)  NOT NULL COMMENT '报告编号,如 ADR-2026-0001',
  patient_code   VARCHAR(64)  NOT NULL COMMENT '患者脱敏编号,如 P0023(禁真实身份信息)',
  patient_gender TINYINT      NOT NULL DEFAULT 0 COMMENT '性别:0未知 1男 2女',
  patient_age    SMALLINT     DEFAULT NULL COMMENT '年龄',
  drug_name      VARCHAR(100) NOT NULL COMMENT '可疑药品名称',
  drug_batch     VARCHAR(50)  DEFAULT NULL COMMENT '药品批号',
  reaction_desc  TEXT         NOT NULL COMMENT '不良反应描述',
  onset_date     DATE         NOT NULL COMMENT '反应发生日期',
  outcome        TINYINT      NOT NULL DEFAULT 1 COMMENT '转归:1治愈 2好转 3未好转 4有后遗症 5死亡',
  reporter_id    BIGINT       NOT NULL COMMENT '上报人ID',
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_report_no (report_no),
  KEY idx_drug (drug_name),
  KEY idx_onset (onset_date),
  KEY idx_reporter (reporter_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ADR事件报告主表';
```

#### 表 3：`naranjo_assessment` 因果评价表

> 答案编码：`1=是(Yes)`、`2=否(No)`、`3=不知道(Don't know)`。
> 总分与分级由后端计分函数计算后写入，前端不传分值和分级。

```sql
CREATE TABLE naranjo_assessment (
  id           BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
  report_id    BIGINT      NOT NULL COMMENT '所属报告ID',
  assessor_id  BIGINT      NOT NULL COMMENT '评价人ID',
  q1           TINYINT     NOT NULL COMMENT 'Q1 既往有确定性报道 1是2否3不知道',
  q2           TINYINT     NOT NULL COMMENT 'Q2 反应出现在给药之后',
  q3           TINYINT     NOT NULL COMMENT 'Q3 停药或给拮抗剂后好转',
  q4           TINYINT     NOT NULL COMMENT 'Q4 再次给药后反应重现',
  q5           TINYINT     NOT NULL COMMENT 'Q5 存在其他可单独致病原因',
  q6           TINYINT     NOT NULL COMMENT 'Q6 给安慰剂后反应重现',
  q7           TINYINT     NOT NULL COMMENT 'Q7 体液中有毒浓度证据',
  q8           TINYINT     NOT NULL COMMENT 'Q8 增量加重/减量减轻',
  q9           TINYINT     NOT NULL COMMENT 'Q9 既往有类似反应',
  q10          TINYINT     NOT NULL COMMENT 'Q10 有客观证据证实',
  total_score  SMALLINT    NOT NULL COMMENT '总分,范围-4~13,由计分函数计算',
  grade        TINYINT     NOT NULL COMMENT '分级:1肯定 2很可能 3可能 4可疑',
  comment      VARCHAR(500) DEFAULT NULL COMMENT '评价备注',
  created_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_report (report_id),
  KEY idx_grade (grade)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Naranjo因果评价表(保留多次评价历史)';
```

#### 表 4：`operation_log` 操作日志表

```sql
CREATE TABLE operation_log (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator_id   BIGINT       NOT NULL COMMENT '操作人ID',
  operator_name VARCHAR(50)  NOT NULL COMMENT '操作人姓名(冗余,防改名丢历史)',
  module        VARCHAR(50)  NOT NULL COMMENT '模块:report/assessment/auth',
  operation     VARCHAR(100) NOT NULL COMMENT '操作描述,如"修改评价评分"',
  target_type   VARCHAR(50)  DEFAULT NULL COMMENT '对象类型',
  target_id     BIGINT       DEFAULT NULL COMMENT '对象ID',
  detail        TEXT         DEFAULT NULL COMMENT '变更详情,如"总分5→8,分级可能→很可能"',
  ip            VARCHAR(50)  DEFAULT NULL COMMENT '操作IP',
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_operator (operator_id),
  KEY idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='关键操作日志表';
```

> 可选扩展表 `drug_catalog`（药品字典）：若要把药品做成下拉选择、规范统计口径，可加一张 `id / drug_name / category` 的字典表；课设阶段也可直接在报告表冗余存药品名，先不做。

### 2.3 Naranjo 计分规则（核心，后端实现）

计分表来源：Naranjo CA et al., *Clin Pharmacol Ther*. 1981;30(2):239-245；参见 NCBI LiverTox、PubMed 公开资料。报告里注明出处即可。

| 题号 | 问题（简） | 是(1) | 否(2) | 不知道(3) |
|---|---|:--:|:--:|:--:|
| 1 | 既往有该反应的确定性报道？ | +1 | 0 | 0 |
| 2 | 不良反应出现在给药之后？ | +2 | −1 | 0 |
| 3 | 停药或给拮抗剂后反应好转？ | +1 | 0 | 0 |
| 4 | 再次给药后反应重现？ | +2 | −1 | 0 |
| 5 | 存在其他可单独导致该反应的原因？ | −1 | +2 | 0 |
| 6 | 给安慰剂后反应重现？ | −1 | +1 | 0 |
| 7 | 血液/体液中有已知有毒浓度证据？ | +1 | 0 | 0 |
| 8 | 增量时反应加重 / 减量时减轻？ | +1 | 0 | 0 |
| 9 | 既往对相同或类似药物有类似反应？ | +1 | 0 | 0 |
| 10 | 有客观证据证实该事件？ | +1 | 0 | 0 |

**分级阈值**：总分 ≥9 → 肯定(1)；5–8 → 很可能(2)；1–4 → 可能(3)；≤0 → 可疑(4)。

计分函数伪代码（前端只传 10 个答案码，分值由后端算）：

```python
SCORE_TABLE = {
    1:  {1: 1,  2: 0,  3: 0},
    2:  {1: 2,  2: -1, 3: 0},
    3:  {1: 1,  2: 0,  3: 0},
    4:  {1: 2,  2: -1, 3: 0},
    5:  {1: -1, 2: 2,  3: 0},
    6:  {1: -1, 2: 1,  3: 0},
    7:  {1: 1,  2: 0,  3: 0},
    8:  {1: 1,  2: 0,  3: 0},
    9:  {1: 1,  2: 0,  3: 0},
    10: {1: 1,  2: 0,  3: 0},
}

def calc(answers):              # answers: {"q1":1, "q2":2, ... "q10":3}
    total = sum(SCORE_TABLE[i][answers[f"q{i}"]] for i in range(1, 11))
    if   total >= 9: grade = 1  # 肯定
    elif total >= 5: grade = 2  # 很可能
    elif total >= 1: grade = 3  # 可能
    else:            grade = 4  # 可疑
    return total, grade
```

---

## 三、接口清单

### 3.1 通用约定

- 基址：`https://<你的域名>/api`
- 所有接口（除登录）请求头带 `Authorization: Bearer <token>`
- 响应统一格式：`{ "code": 0, "message": "ok", "data": {...} }`
- 分页响应 `data`：`{ "list": [...], "total": 100, "page": 1, "size": 10 }`
- 错误码：`401` 未登录、`403` 无权限、`404` 不存在、`400` 参数错误、`500` 服务端错误（放 `code` 字段）

### 3.2 认证接口

| 方法 | 路径 | 说明 | 请求体 |
|---|---|---|---|
| POST | `/auth/login` | 登录，返回 token | `{username, password}` |
| POST | `/auth/logout` | 退出（前端清 token 即可） | — |
| GET | `/auth/me` | 当前用户信息 | — |

登录成功响应示例：

```json
{ "code": 0, "message": "ok", "data": { "token": "eyJhbGci...", "user": { "id": 1, "username": "pharm01", "realName": "李药师", "role": 2 } } }
```

### 3.3 事件上报接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/reports` | 新建报告 |
| GET | `/reports` | 分页列表（支持筛选） |
| GET | `/reports/{id}` | 详情（含评价历史） |
| PUT | `/reports/{id}` | 修改报告 |
| DELETE | `/reports/{id}` | 删除报告（建议软删除或仅管理员） |

列表筛选参数：`keyword`（药品名/报告编号）、`grade`（评价分级）、`startDate`、`endDate`、`page`、`size`。

新建请求体示例：

```json
{
  "patientCode": "P0023", "patientGender": 2, "patientAge": 45,
  "drugName": "阿莫西林", "drugBatch": "A230612",
  "reactionDesc": "用药第3天出现全身皮疹伴瘙痒",
  "onsetDate": "2026-06-15", "outcome": 2
}
```

> `report_no` 由后端按规则生成（如 `ADR-` + 年份 + 4 位序号），不由前端传。创建时写一条 `operation_log`。

### 3.4 因果评价接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/reports/{id}/assessments` | 提交评价：后端算分分级、落库、写日志 |
| GET | `/reports/{id}/assessments` | 某报告的评价历史列表 |
| GET | `/assessments/{id}` | 单次评价详情 |
| PUT | `/assessments/{id}` | 修改评价：重新算分、写日志（记录分数变化） |

提交评价请求体示例：

```json
{
  "q1": 1, "q2": 1, "q3": 1, "q4": 3, "q5": 2,
  "q6": 3, "q7": 3, "q8": 3, "q9": 3, "q10": 1,
  "comment": "有时间关系且有文献报道"
}
```

响应示例：

```json
{ "code": 0, "message": "ok", "data": { "id": 12, "totalScore": 8, "grade": 2, "gradeName": "很可能" } }
```

> 修改评价时，`operation_log.detail` 记录如 `总分 5→8，分级 可能→很可能`——这条正好作为"关键操作日志"的评分证据。

### 3.5 记录追溯接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/logs` | 操作日志分页列表，支持 `operatorId`、`module`、`startDate`、`endDate` 筛选 |
| GET | `/reports/{id}/logs` | 某报告的完整操作历史 |

### 3.6 统计报表接口

| 方法 | 路径 | 说明 | 返回 data |
|---|---|---|---|
| GET | `/stats/overview` | 总览指标 | `{totalReports, assessedCount, avgScore, definiteCount, thisMonthCount}` |
| GET | `/stats/by-grade` | 分级分布 | `[{grade, gradeName, count}]` |
| GET | `/stats/by-drug?limit=10` | 药品报告数 TOP N | `[{drugName, count}]` |
| GET | `/stats/trend?months=6` | 近 N 月报告量趋势 | `[{month:"2026-07", count}]` |

统计口径全部基于 `adr_report` + `naranjo_assessment` 做 `GROUP BY`，用 ECharts 在前端出图。

---

## 四、给后端的落地建议

1. **先建表、再写接口**：按上面 DDL 一次性建好 4 张表，插入 2–3 个测试用户和 30–80 条模拟报告（患者编号用 P0001 形式）。
2. **计分函数单独成一个工具类**：`NaranjoUtil.calc(answers)`，只依赖分值表，方便写单元测试验证边界（如全"是"=13、全"否"的分数、全"不知道"=0）。
3. **事务控制**：提交/修改评价时，"写评价表 + 写操作日志"放在同一事务里，保证日志不丢。
4. **SQL 一律用 PreparedStatement / 参数化查询**：这是任务书明确的评分点，拼接 SQL 会在报告里失分。
5. **密码 BCrypt**：注册/初始化用户时用 BCrypt 加密，登录时 `matches` 校验。
6. **接口先行**：后端把接口路径和请求/响应结构固定后同步给前端，前端按此mock数据，联调时零摩擦。可用 Swagger/Knife4j 自动生成接口文档，截图还能当交付证据。
