# ADR 上报与因果评价系统 — 后端（Flask）

按《数据库与接口设计》实现的完整后端：MySQL + Flask + JWT + BCrypt + 参数化查询，18 个 REST 接口。

## 目录结构

```
adr-backend/
├── app.py                 应用入口（蓝图注册、CORS、错误处理、健康检查）
├── config.py              配置（全部从环境变量读取）
├── requirements.txt       依赖
├── database.sql           建表脚本（4 张表）
├── seed.py                生成模拟数据（3 用户 + 60 报告 + 评价 + 日志）
├── utils/
│   ├── db.py              数据库连接 + 参数化查询 + 事务封装
│   ├── response.py        统一响应
│   ├── security.py        JWT + BCrypt + 鉴权装饰器
│   └── naranjo.py         Naranjo 计分工具（核心业务）
├── routes/
│   ├── auth.py            认证接口
│   ├── reports.py         事件上报接口
│   ├── assessments.py     因果评价接口
│   ├── logs.py            记录追溯接口
│   └── stats.py           统计报表接口
└── tests/
    └── test_naranjo.py    计分函数单元测试（12 个）
```

## 一、本地运行

### 1. 安装依赖

```bash
# 建议用虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. 配置数据库

方式 A — 直接改 `config.py` 里的默认值（本地开发最省事）：

```python
DB_HOST = "127.0.0.1"
DB_USER = "root"
DB_PASSWORD = "你的MySQL密码"
DB_NAME = "adr_system"
```

方式 B — 用环境变量（部署到服务器推荐，密码不进代码）：

```bash
# Windows PowerShell
$env:DB_PASSWORD="你的密码"
$env:JWT_SECRET_KEY="换成一个随机长字符串"
# macOS / Linux
export DB_PASSWORD=你的密码
export JWT_SECRET_KEY=换成一个随机长字符串
```

### 3. 建表

```bash
mysql -u root -p < database.sql
```

脚本会创建 `adr_system` 库和 4 张表。

### 4. 生成模拟数据

```bash
python seed.py
```

会插入 3 个测试用户（密码都是 `123456`）、60 条模拟报告、评价和操作日志，四个评分等级都有样本。

### 5. 启动服务

```bash
python app.py
```

看到 `Running on http://127.0.0.1:5000` 即成功。验证：`curl http://127.0.0.1:5000/api/health`

### 6. 跑测试

```bash
python -m unittest discover -s tests -v
```

## 二、接口速查

所有接口（除登录）都要在请求头带 `Authorization: Bearer <token>`。
基址 `http://127.0.0.1:5000/api`。

| 分组 | 方法 | 路径 | 说明 |
|---|---|---|---|
| 认证 | POST | `/auth/login` | 登录拿 token |
| | POST | `/auth/logout` | 退出 |
| | GET | `/auth/me` | 当前用户 |
| 事件 | POST | `/reports` | 新建报告 |
| | GET | `/reports` | 列表（keyword/grade/startDate/endDate/page/size） |
| | GET | `/reports/<id>` | 详情（含评价历史） |
| | PUT | `/reports/<id>` | 修改 |
| | DELETE | `/reports/<id>` | 删除 |
| 评价 | POST | `/reports/<id>/assessments` | 提交评价（后端算分） |
| | GET | `/reports/<id>/assessments` | 评价历史 |
| | GET | `/assessments/<id>` | 单次评价详情 |
| | PUT | `/assessments/<id>` | 修改评价（记分变化日志） |
| 日志 | GET | `/logs` | 操作日志分页 |
| | GET | `/reports/<id>/logs` | 某报告操作历史 |
| 统计 | GET | `/stats/overview` | 总览指标 |
| | GET | `/stats/by-grade` | 分级分布 |
| | GET | `/stats/by-drug?limit=10` | 药品排名 |
| | GET | `/stats/trend?months=6` | 时间趋势 |

## 三、接口测试示例

### 登录

```bash
curl -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"pharm01","password":"123456"}'
```

响应里的 `data.token` 后面都要用。下面的命令把 token 存到变量（Linux/macOS）：

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"pharm01","password":"123456"}' | python -c "import sys,json;print(json.load(sys.stdin)['data']['token'])")
```

### 提交一条评价（前端只传 10 个答案码）

```bash
curl -X POST http://127.0.0.1:5000/api/reports/1/assessments \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"q1":1,"q2":1,"q3":1,"q4":1,"q5":2,"q6":2,"q7":3,"q8":3,"q9":3,"q10":3,"comment":"有时间关系和文献报道"}'
```

返回 `{"code":0,"data":{"totalScore":9,"grade":1,"gradeName":"肯定"}}` —— 分值后端算好了。

### 看统计报表

```bash
curl http://127.0.0.1:5000/api/stats/by-grade -H "Authorization: Bearer $TOKEN"
curl http://127.0.0.1:5000/api/stats/by-drug -H "Authorization: Bearer $TOKEN"
```

## 四、部署到阿里云（对应任务书评分点）

1. **密码不进代码**：用环境变量设置 `DB_PASSWORD`、`JWT_SECRET_KEY`、`SECRET_KEY`。
2. **生产关闭 debug**：`app.py` 里 `debug=True` 只用于本地，部署改为 `False`（或直接用 gunicorn）：
   ```bash
   gunicorn -w 2 -b 0.0.0.0:5000 app:app
   ```
3. **nginx 反向代理 + HTTPS**：nginx 监听 80/443，SSL 证书绑定域名，`proxy_pass http://127.0.0.1:5000;`。后端只监听本地，不直接暴露公网。
4. **安全组**：只开 22/80/443；SSH 改密钥登录、禁用口令。
5. **数据库**：密码改强口令、改默认端口；每日 `mysqldump` 备份到 OSS 并做恢复演练。
6. **CORS**：部署后 `CORS_ORIGINS` 设为你的域名，不要用 `*`。

## 五、评分点对应

- **参数化查询**：`utils/db.py` 所有 SQL 用 `%s` 占位符，无字符串拼接（防注入）。
- **密码加盐**：`utils/security.py` 用 BCrypt，每次 salt 不同。
- **关键操作日志**：上报/修改/评价/评分变更/登录全部写 `operation_log`，评分修改记录"总分 5→8"这种变化。
- **事务**：提交和修改评价时"写评价 + 写日志"在同一事务，日志不丢。
- **前后端分离**：统一 JSON 响应 + JWT 鉴权，前端只调接口。
