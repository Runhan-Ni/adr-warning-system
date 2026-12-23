# ADR 上报与因果评价系统 — 前端接口对接文档

> 面向前端组员：照这份文档调后端接口即可，计时按 18 个接口实现页面。
> 后端基址：`http://127.0.0.1:5000/api`（部署后换成域名）
> 测试账号：`admin` / `pharm01` / `reporter01`，密码均为 `123456`

---

## 一、通用约定（先看这个）

### 1. 统一响应格式

所有接口都返回 JSON，结构固定：

```json
{ "code": 0, "message": "ok", "data": ... }
```

- `code = 0` 表示成功，`data` 是业务数据
- `code ≠ 0` 表示失败，`data` 为 `null`，`message` 是错误提示（可直接 toast 给用户）
- 前端判断成功的唯一标准：`res.code === 0`

### 2. 鉴权

除登录外，所有接口都必须在请求头带 token：

```
Authorization: Bearer <token>
```

- token 从登录接口拿，存到 `localStorage`（键名建议 `adr_token`）
- 后端校验失败返回 HTTP 401 + `code=401`，前端应清除 token 并跳回登录页
- 建议用 axios 拦截器统一注入 token、统一处理 401

### 3. 分页结构

列表类接口的 `data` 是：

```json
{ "total": 60, "page": 1, "size": 10, "list": [ ... ] }
```

### 4. 日期格式

- 传给后端的日期用 `YYYY-MM-DD`（如 `2026-12-15`）
- 后端返回的 `created_at` 是 GMT 格式字符串（如 `Tue, 15 Dec 2026 21:13:14 GMT`），前端用 `new Date(str)` 解析后格式化显示

---

## 二、接口清单（18 个）

### 组 A：认证

#### A1. 登录 `POST /auth/login`（无需 token）

请求体：
```json
{ "username": "pharm01", "password": "123456" }
```
响应：
```json
{
  "code": 0,
  "message": "ok",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "user": { "id": 2, "username": "pharm01", "realName": "李药师", "role": 2 }
  }
}
```
> `role`：1=上报员，2=药师，3=管理员。可用于菜单权限控制。

#### A2. 当前用户 `GET /auth/me`
响应 `data`：`{ "id": 2, "username": "pharm01", "realName": "李药师", "role": 2 }`

#### A3. 退出 `POST /logout`
响应 `data`：`null`，message=`已退出登录`。前端清除本地 token 即可。

---

### 组 B：事件上报

#### B1. 新建报告 `POST /reports`

请求体字段（**加粗为必填**）：

| 字段 | 类型 | 说明 |
|---|---|---|
| **patientCode** | string | 患者脱敏编号，如 `P0023`（禁填真实身份信息） |
| **drugName** | string | 可疑药品名称 |
| **reactionDesc** | string | 不良反应描述 |
| **onsetDate** | string | 反应发生日期 `YYYY-MM-DD` |
| patientGender | int | 0未知 1男 2女 |
| patientAge | int | 年龄 |
| drugBatch | string | 药品批号 |
| outcome | int | 1治愈 2好转 3未好转 4有后遗症 5死亡 |

响应 `data`：`{ "id": 61, "reportNo": "ADR-2026-0061" }`
> `reportNo` 由后端生成，前端不要传。

#### B2. 报告列表 `GET /reports`

查询参数（均可省略）：

| 参数 | 说明 |
|---|---|
| page | 页码，默认 1 |
| size | 每页条数，默认 10，最大 100 |
| keyword | 模糊搜索：药品名/报告编号/患者编号 |
| grade | 按最新评价分级筛选：1肯定 2很可能 3可能 4可疑 |
| startDate / endDate | 反应发生日期范围 `YYYY-MM-DD` |

响应 `data.list` 每项：
```json
{
  "id": 60, "report_no": "ADR-2026-0060", "patient_code": "P0060",
  "drug_name": "氟雷他定", "onset_date": "...", "outcome": 4,
  "created_at": "...", "total_score": 9, "grade": 1
}
```
> 字段名是**下划线风格**（`drug_name` 而非 `drugName`），列表接口按后端原样渲染即可。

#### B3. 报告详情 `GET /reports/<id>`
响应 `data`：报告全部字段 + `assessments` 数组（该报告的评价历史，按 id 倒序）。

#### B4. 修改报告 `PUT /reports/<id>`
请求体：只传要改的字段（同 B1 的字段名）。响应 `data`：`null`。

#### B5. 删除报告 `DELETE /reports/<id>`
响应 `data`：`null`。会级联删除该报告的评价记录。

---

### 组 C：因果评价（系统核心）

#### C1. 提交评价 `POST /reports/<id>/assessments`

> **关键**：前端只传 10 个答案码和备注，**不要传分数和分级**——分值由后端按 Naranjo 量表计算，防止前端伪造。

请求体：
```json
{
  "q1": 1, "q2": 1, "q3": 1, "q4": 1, "q5": 2,
  "q6": 2, "q7": 3, "q8": 3, "q9": 3, "q10": 3,
  "comment": "有时间关系和文献报道"
}
```
- 每题取值：`1`=是，`2`=否，`3`=不知道（缺任一题后端返回 400）

响应：
```json
{
  "code": 0,
  "data": { "id": 61, "totalScore": 9, "grade": 1, "gradeName": "肯定" },
  "message": "评价成功"
}
```

**Naranjo 十题文案**（渲染评价表单时用，答案码统一 1/2/3）：

| 题号 | 问题 |
|---|---|
| q1 | 既往有该反应的确定性文献报道 |
| q2 | 不良反应出现在给药之后 |
| q3 | 停药或给予拮抗剂后反应好转 |
| q4 | 再次给药后反应重现 |
| q5 | 存在其他可单独导致该反应的原因 |
| q6 | 给予安慰剂后反应重现 |
| q7 | 血液或体液中有已知有毒浓度证据 |
| q8 | 增量时反应加重或减量时减轻 |
| q9 | 既往对相同或类似药物有类似反应 |
| q10 | 有客观证据证实该事件 |

分级规则（后端算好返回，前端只展示）：`≥9 肯定` / `5–8 很可能` / `1–4 可能` / `≤0 可疑`

#### C2. 评价历史 `GET /reports/<id>/assessments`
响应 `data` 数组，每项含 `id / total_score / grade / gradeName / comment / created_at / assessor_name`。

#### C3. 评价详情 `GET /assessments/<id>`
响应 `data` 含全部字段（含 q1~q10 各答案码）。

#### C4. 修改评价 `PUT /assessments/<id>`
请求体同 C1（传全部 10 题答案）。响应同 C1。
> 后端会把评分变化记入操作日志（如"总分 5→8，分级 可能→很可能"），这是"记录追溯"功能的证据。

---

### 组 D：记录追溯

#### D1. 全局操作日志 `GET /logs`

查询参数（均可省略）：`page` / `size`（默认 20）/ `operatorId` / `module`（report/assessment/auth）/ `startDate` / `endDate`

响应 `data.list` 每项：
```json
{
  "id": 122, "operator_name": "李药师", "module": "auth",
  "operation": "用户登录", "target_type": "user", "target_id": 2,
  "detail": "JWT 登录成功", "ip": "127.0.0.1", "created_at": "..."
}
```

#### D2. 某报告的操作历史 `GET /reports/<id>/logs`
响应 `data` 为数组（**不分页**），含该报告及其所有评价的操作记录，按 id 倒序。

---

### 组 E：统计报表（ECharts 用）

#### E1. 总览指标 `GET /stats/overview`
响应 `data`：
```json
{
  "totalReports": 60, "assessedCount": 60,
  "avgScore": "5.48", "definiteCount": 10, "thisMonthCount": 60
}
```
> 可做 4~5 个数字卡片：报告总数、已评价数、平均分、肯定例数、本月新增。

#### E2. 分级分布 `GET /stats/by-grade`
响应 `data` 数组：`[{ "grade": 1, "gradeName": "肯定", "count": 10 }, ...]`
> 饼图 / 环形图。

#### E3. 药品排名 `GET /stats/by-drug?limit=10`
响应 `data` 数组：`[{ "drugName": "氟雷他定", "count": 9 }, ...]`
> 横向柱状图，取 Top N。

#### E4. 时间趋势 `GET /stats/trend?months=6`
响应 `data` 数组：`[{ "month": "2026-07", "count": 12 }, ...]`
> 折线图，按月份展示报告量。

---

## 三、错误码

| HTTP | code | 含义 | 前端处理 |
|---|---|---|---|
| 400 | 400 | 参数错误/缺字段/答案非法 | toast `message` |
| 401 | 401 | 未登录或 token 过期 | 清 token 跳登录页 |
| 403 | 403 | 账号被禁用 | toast 提示 |
| 404 | 404 | 资源不存在 | toast 提示 |
| 500 | 500 | 服务端错误 | toast "服务器内部错误" |

---

## 四、前端开发建议（页面 ↔ 接口）

| 页面 | 调用的接口 |
|---|---|
| 登录页 | A1 |
| 首页/仪表盘 | E1 + E2 + E3 + E4（四个图表卡片） |
| 报告列表页 | B2（搜索/筛选/分页）、B5（删除） |
| 新建报告页 | B1（表单校验：4 个必填） |
| 报告详情页 | B3 + C2 + D2（基本信息 + 评价历史 + 操作历史） |
| 评价表单页 | C1 / C4（10 题单选 1/2/3 + 备注） |
| 日志审计页 | D1（筛选 + 分页） |

**技术要点**
- 用 axios 建一个实例：配 `baseURL`、`Authorization` 请求拦截器、401 响应拦截器
- 路由建议：`/login` `/dashboard` `/reports` `/reports/:id` `/reports/:id/assess` `/logs`
- ECharts 四个图直接用上面 E1~E4 的返回结构，无需二次加工
- 所有列表页注意：`data.list` 才是数组，`data` 本身是分页对象

联调时后端服务地址若不是本机，把 `baseURL` 换成对应 IP/域名即可。需要 Postman 集合或 mock 数据 JSON 我可以再补。
