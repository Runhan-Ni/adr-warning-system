# ADR 上报与因果评价系统 — 阿里云部署与安全加固清单

> **方案：HTTPS + 公网 IP（自签名证书）** —— 按老师建议，不买域名、不做 DNS 解析，直接用弹性公网 EIP + 自签名证书实现 HTTPS。域名解析那 10 分老师已明确可以不要。
> 对应任务书评分表（调整后）：**前后端分离云端部署 25 分 + 防护·日志·备份 25 分 + Git 规范 10 分 = 60 分**；域名解析 10 分放弃；选题功能 15 + 报告演示 15 不变。
> 建议由「运维+文档」组员主责，另外两人第 2 周配合截图和录视频。
> 平台限定：**阿里云**。技术栈：ECS + VPC/交换机 + 安全组 + 弹性公网 EIP + nginx + MySQL + **自签名 SSL 证书** + OSS。

---

## 关于 HTTPS + IP 的先决说明（务必先读）

阿里云**免费证书（个人测试证书）只支持单域名，不支持公网 IP**；能给 IP 签发的只有付费 OV 证书。所以按老师要求走 IP 方案，只能用**自签名证书**：

- 加密通道是**真实有效**的（TLS 正常握手、数据加密传输，`curl -k` 可验证）；
- 但证书非可信 CA 签发，浏览器会显示 **"不安全"警告**，访问时需点"高级 → 继续访问"；
- 报告里要如实说明：这是教学演示环境的自签名证书，生产环境应改用 CA 签发的证书；
- **关键**：证书必须在 `subjectAltName`（SAN）里用 `IP:` 前缀写入**公网 EIP**，现代浏览器只认 SAN 不认 CN，漏了会报 `NET::ERR_CERT_COMMON_NAME_INVALID`。

> 演示时建议在浏览器先手动信任该证书（见第 6 步），这样地址栏能显示正常，截图更干净。

---

## 目录（按执行顺序）

- [第 0 步：开工前决策](#第-0-步开工前决策)
- [第 1 步：Git 远程仓库与分支规范（10 分）](#第-1-步git-远程仓库与分支规范)
- [第 2 步：VPC 网络与 ECS 创建](#第-2-步vpc-网络与-ecs-创建)
- [第 3 步：安全组最小权限（22/80/443）](#第-3-步安全组最小权限)
- [第 4 步：SSH 密钥登录 + 禁用口令（安全加固）](#第-4-步ssh-密钥登录-禁用口令)
- [第 5 步：部署数据库与后端](#第-5-步部署数据库与后端)
- [第 6 步：自签名证书 + nginx 反向代理 + HTTPS（25 分核心）](#第-6-步自签名证书--nginx-反向代理--https)
- [第 7 步：日志配置与轮转（25 分之一）](#第-7-步日志配置与轮转)
- [第 8 步：数据库备份 + 快照策略 + 恢复演练（25 分之二）](#第-8-步数据库备份--快照策略--恢复演练)
- [第 9 步：证据材料清单（验收必备）](#第-9-步证据材料清单)
- [避坑与红线](#避坑与红线)

---

## 第 0 步：开工前决策

- **地域**：因为不用域名、不备案，地域随便选，选离自己近的（如杭州/北京）延迟低即可。
- **公网入口**：分配**弹性公网 IP（EIP）**绑定 ECS，后面 HTTPS 证书就绑这个 IP，最终访问地址形如 `https://47.xx.xx.xx`。
- **计费**：一律**按量付费**，演示完及时释放 ECS/EIP/OSS，别欠费（任务书红线）。
- **EIP 会变**：按量付费的 EIP 释放后重新分配 IP 会变，证书要跟着重签；演示期间保持实例和 EIP 不释放即可。

---

## 第 1 步：Git 远程仓库与分支规范（10 分）

评分观测点："用好 git，有版本控制"。原文硬要求：**本地提交须写明改动内容，禁止 "update"/"fix" 一类空泛信息；建立 master 与 dev 分支，功能在 dev 上开发后合并；用 .gitignore 排除密钥、依赖和日志；全组累计不少于 20 次有效提交，能看出迭代过程。**

```bash
# 1. GitHub 或 Gitee 建远程仓库（建议私有库，避免密钥/证书私钥泄露）
git clone <仓库地址>
cd adr-project

# 2. 建 dev 分支，日常在 dev 上开发，完成后合并回 master
git checkout -b dev
# ... 开发 ...
git add .
git commit -m "完成ADR事件上报接口与参数化查询"   # ✅ 写明改动内容
git push origin dev
# 合并
git checkout master
git merge dev
git push origin master
```

**验收要点**
- [ ] 远程仓库可访问，仓库链接写进报告
- [ ] 有 `master` 和 `dev` 两个分支，提交历史显示 dev → master 的迭代
- [ ] **全组累计 ≥ 20 次有效提交**（三人分摊，别一个人刷）
- [ ] 提交信息全部是具体描述，**没有** "update"/"fix"/"提交" 这类空泛词
- [ ] `.gitignore` 已排除：`.env`、`*.key`、`*.crt`、`*.csr`、`*.cnf`、`__pycache__/`、`node_modules/`、`.venv/`、`*.log`
      > ⚠️ 自签名私钥 `server.key` 尤其不能进仓库，必须排除！

---

## 第 2 步：VPC 网络与 ECS 创建

1. 控制台 → **专有网络 VPC** → 新建 VPC（如 `adr-vpc`，网段 `192.168.0.0/16`）和交换机（如 `192.168.1.0/24`）。
2. 控制台 → **ECS** → 新建实例：
   - 网络：选刚建的 VPC 和交换机
   - 镜像：Ubuntu 22.04 或 Alibaba Cloud Linux 3
   - 规格：2 核 4G 足够课设
   - 登录凭证：**密钥对**（此处创建，供第 4 步用）
   - 公网 IP：分配**弹性公网 EIP**并绑定实例，记下这个 IP（后面证书要绑它）
3. 安全组：创建时按第 3 步配置。

**验收**：ECS 运行中，EIP 已绑定，能从本地用密钥 ssh 登录。记下 EIP，下文记为 `<公网IP>`。

---

## 第 3 步：安全组最小权限

安全组**入方向**只开放三个端口（任务书原文："仅 22、80、443"）：

| 端口 | 协议 | 授权对象 | 用途 |
|---|---|---|---|
| 22 | TCP | 你的本地公网 IP（不要 0.0.0.0/0） | SSH 管理 |
| 80 | TCP | 0.0.0.0/0 | HTTP（跳转 HTTPS） |
| 443 | TCP | 0.0.0.0/0 | HTTPS |

- 出方向保持默认放通。
- **不要把 22 端口对全网开放**——截图里要能看到 22 的授权对象是具体 IP。

**验收截图**：安全组入方向规则列表（三个端口清晰可见）。

---

## 第 4 步：SSH 密钥登录 + 禁用口令（安全加固）

任务书原文："SSH 改用密钥登录并禁用口令登录，修改数据库默认端口与弱口令，用户密码加盐哈希，对输入做参数化处理以防注入。"

本地用私钥登录 ECS 后，编辑 `/etc/ssh/sshd_config`：

```bash
sudo vim /etc/ssh/sshd_config
```
修改为：
```
PasswordAuthentication no     # 禁用口令登录
PubkeyAuthentication yes      # 启用密钥登录
PermitRootLogin prohibit-password
```
```bash
sudo systemctl restart sshd
```

**四项加固对照**（前两项在 ECS 上，后两项后端已实现）：

| 加固项 | 落实位置 | 状态 |
|---|---|---|
| SSH 改密钥、禁口令 | ECS sshd_config | 本节操作 |
| 数据库改默认端口 + 强口令 | MySQL my.cnf + 用户密码 | 第 5 步 |
| 用户密码加盐哈希 | 后端 BCrypt（`utils/security.py`） | ✅ 已实现 |
| 输入参数化防注入 | 后端全部 SQL 用 `%s` 占位符（`utils/db.py`） | ✅ 已实现 |

**验收截图**：`sshd_config` 关键配置行 + 密钥登录成功画面。

---

## 第 5 步：部署数据库与后端

```bash
# 1. 安装 MySQL 8.0 与依赖
sudo apt update
sudo apt install mysql-server nginx python3-pip python3-venv openssl -y

# 2. MySQL 安全加固：改默认端口 + 强口令
sudo vim /etc/mysql/mysql.conf.d/mysqld.cnf
#   port = 3307                      # 改默认端口
#   bind-address = 127.0.0.1         # 只监听本地，不暴露公网
sudo systemctl restart mysql
sudo mysql -e "ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY '你的强口令';"

# 3. 上传项目代码（用 scp 或 git clone）
scp -r adr-backend/ user@<公网IP>:/home/user/
cd /home/user/adr-backend

# 4. 建 venv、装依赖
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt gunicorn

# 5. 用环境变量配置（密码不进代码，对齐任务书）
export DB_HOST=127.0.0.1 DB_PORT=3307 DB_USER=root
export DB_PASSWORD='你的强口令' DB_NAME=adr_system
export JWT_SECRET_KEY='一个随机长字符串' SECRET_KEY='另一个随机长字符串'
export CORS_ORIGINS='*'    # IP 方案无固定域名，联调阶段可放开；报告说明

# 6. 建表 + 灌数据
mysql -u root -p -P 3307 < database.sql
python seed.py

# 7. 用 gunicorn 启动（生产不用 Flask 开发服务器）
gunicorn -w 2 -b 127.0.0.1:5000 app:app &
```
> 后端只监听 `127.0.0.1`，由 nginx 反向代理，**不直接暴露公网**。

---

## 第 6 步：自签名证书 + nginx 反向代理 + HTTPS（25 分核心）

### 6.1 生成带 SAN 的自签名证书（关键：SAN 里写公网 IP）

```bash
sudo mkdir -p /etc/nginx/cert && cd /etc/nginx/cert

# 写配置文件，把 <公网IP> 换成你的 EIP
sudo tee san.cnf << 'EOF'
[req]
default_bits       = 2048
prompt             = no
default_md         = sha256
distinguished_name = dn
x509_extensions    = v3_req

[dn]
C  = CN
ST = Zhejiang
L  = Hangzhou
O  = ADR-Lab
CN = ADR-System

[v3_req]
subjectAltName = IP:<公网IP>,IP:127.0.0.1
keyUsage       = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
EOF

# 生成私钥和自签名证书（有效期 365 天）
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout server.key -out server.crt -config san.cnf

# 验证 SAN 里确实写入了公网 IP（必须看到 IP Address=<公网IP>）
sudo openssl x509 -in server.crt -text -noout | grep -A1 "Subject Alternative Name"

# 私钥只允许 root 读
sudo chmod 600 server.key
```

> 若浏览器仍报 `ERR_CERT_COMMON_NAME_INVALID`，多半是 SAN 里 IP 填错（写成内网 IP 或漏了 `IP:` 前缀），对照访问的 `https://<公网IP>` 重签。

### 6.2 配置 nginx

新建 `/etc/nginx/sites-available/adr`：

```nginx
# HTTP 强制跳转 HTTPS
server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
}

# HTTPS（公网 IP 直连）
server {
    listen 443 ssl;
    server_name _;
    ssl_certificate     /etc/nginx/cert/server.crt;
    ssl_certificate_key /etc/nginx/cert/server.key;
    ssl_protocols       TLSv1.2 TLSv1.3;

    # Web 日志：访问日志 + 错误日志（对齐"日志"评分点）
    access_log /var/log/nginx/adr_access.log;
    error_log  /var/log/nginx/adr_error.log;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/adr /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

### 6.3 验证 HTTPS

```bash
# 命令行验证（-k 忽略自签名警告，能看到 JSON 说明 TLS 握手成功）
curl -k -i https://<公网IP>/api/health
```
浏览器访问 `https://<公网IP>` 会先出现警告页 → 点 **高级 → 继续前往**。为了让截图更干净，可把 `server.crt` 导入本机"受信任的根证书颁发机构"（Chrome/Edge 在设置→隐私→证书管理），导入后地址栏显示正常锁标志。

**验收截图**：`curl -k` 返回 JSON + 浏览器 HTTPS 访问成功页面 + 证书详情（显示 SAN 里是公网 IP）。

---

## 第 7 步：日志配置与轮转（25 分之一）

任务书原文："记录 Web 访问日志、错误日志与应用关键操作日志，配置日志轮转与保留期限。"

**三层日志都要有**：

1. **Web 访问/错误日志**：上一步 nginx 的 `adr_access.log` / `adr_error.log`。
2. **应用关键操作日志**：后端 `operation_log` 表 + gunicorn 日志，已实现（上报、评价、评分变更、登录都记录）。
3. **日志轮转 + 保留期**：用 `logrotate` 配置 `/etc/logrotate.d/adr`：

```
/var/log/nginx/adr_*.log /home/user/adr-backend/gunicorn.log {
    daily
    rotate 14           # 保留 14 天
    compress
    missingok
    notifempty
    create 0640 www-data adm
    sharedscripts
    postrotate
        systemctl reload nginx >/dev/null 2>&1 || true
    endscript
}
```
```bash
sudo logrotate -d /etc/logrotate.d/adr   # 调试模式先验证
```

**验收截图**：`logrotate` 配置 + `tail /var/log/nginx/adr_access.log` 真实访问记录 + 应用操作日志表查询截图。

---

## 第 8 步：数据库备份 + 快照策略 + 恢复演练（25 分之二）

任务书原文："数据库每日定时备份，备份文件存放到 OSS 或另一台机器……完成一次恢复演练"；评分观测点还要求"**有快照策略**"。

**三件事缺一不可**：

### 8.1 每日定时备份到 OSS

```bash
#!/bin/bash
# /home/user/backup.sh —— 安装 ossutil 并配置 AccessKey 后使用
DATE=$(date +%F)
mysqldump -u root -p'强口令' -P 3307 adr_system > /tmp/adr_$DATE.sql
gzip /tmp/adr_$DATE.sql
ossutil cp /tmp/adr_$DATE.sql.gz oss://你的bucket/backup/
rm -f /tmp/adr_$DATE.sql.gz
```
```bash
crontab -e
0 2 * * * /bin/bash /home/user/backup.sh >> /home/user/backup.log 2>&1   # 每天凌晨2点
```

### 8.2 ECS 快照策略（评分观测点，别漏）

控制台 → **ECS → 快照 → 快照策略** → 创建策略：每天自动快照、保留 7 天、绑定系统盘和数据盘。这是独立得分点。

### 8.3 恢复演练（必须有记录）

```bash
ossutil cp oss://你的bucket/backup/adr_2026-12-15.sql.gz /tmp/
gunzip /tmp/adr_2026-12-15.sql.gz
mysql -u root -p -P 3307 -e "CREATE DATABASE adr_restore_test;"
mysql -u root -p -P 3307 adr_restore_test < /tmp/adr_2026-12-15.sql
mysql -u root -p -P 3307 -e "SELECT COUNT(*) FROM adr_restore_test.adr_report;"
```
把恢复成功的条数**截图**保存，这是"备份可恢复"的直接证据。

**验收截图**：备份脚本 + crontab + OSS 文件列表 + 快照策略控制台 + 恢复演练结果（五张图最稳）。

---

## 第 9 步：证据材料清单（验收必备）

任务书交付物要求"证据材料，含控制台截图、DNS 解析截图、日志样例和恢复演练记录"。本方案无域名，DNS 解析项替换为 HTTPS/证书证据。按下面清单归档到 `evidence/` 目录，报告里引用：

| # | 证据 | 对应评分项 |
|---|---|---|
| 1 | ECS 实例运行画面 + EIP 绑定 | 云端部署 |
| 2 | VPC 拓扑 / 交换机配置 | 云端部署·架构合理 |
| 3 | 安全组入方向规则（22/80/443） | 防护 |
| 4 | sshd_config 禁口令 + 密钥登录成功 | 防护 |
| 5 | MySQL 改端口/强口令配置 | 防护 |
| 6 | 浏览器 `https://<公网IP>` 访问成功 + 证书详情（SAN 含 IP） | HTTPS 有效 |
| 7 | `curl -k https://<IP>/api/health` 返回 JSON | HTTPS 有效 |
| 8 | nginx 访问日志/错误日志样例 | 日志可用 |
| 9 | logrotate 配置（轮转+保留期） | 日志可用 |
| 10 | 应用操作日志表（含评分变更记录） | 日志可用 |
| 11 | 备份脚本 + crontab + OSS 文件列表 | 备份 |
| 12 | ECS 快照策略配置 | 快照策略 |
| 13 | 恢复演练成功结果 | 备份可恢复 |
| 14 | Git 仓库分支图 + 提交历史（≥20 次） | Git 规范 |
| 15 | 自签名证书说明（报告文字，注明仅教学演示用） | HTTPS 有效性说明 |

> 由于用了自签名证书，报告"HTTPS"一节务必主动说明：证书为自签名、教学演示用途、加密通道有效但需手动信任、生产环境应换 CA 证书。主动说明比被问到更能得分。

---

## 避坑与红线

1. **证书 SAN 必须含公网 IP**：用 `IP:` 前缀写 EIP，否则浏览器报 `ERR_CERT_COMMON_NAME_INVALID`。
2. **私钥不进仓库**：`server.key`、`*.cnf` 加入 `.gitignore`，权限 `chmod 600`。
3. **按量付费**：演示完释放 ECS/EIP/OSS，别欠费。
4. **EIP 变动要重签证书**：释放后 IP 变了，证书 SAN 要跟着改。
5. **提交信息**：任务书**禁止** `update`/`fix` 空泛信息，必须写具体改动内容。
6. **22 端口**：安全组授权对象写具体 IP，不要 `0.0.0.0/0`。
7. **禁真实患者数据**：全部用模拟/脱敏数据，报告学术诚信一节写明 AI 辅助情况。
8. **后端只监听本地**：`gunicorn -b 127.0.0.1:5000`，公网入口只走 nginx 443。
9. **debug 关闭**：生产环境 `FLASK_DEBUG=0`（后端已默认关闭）。
10. **自签名证书如实说明**：报告里写清是教学演示用途，别伪装成 CA 证书。

---

## 建议执行节奏（第 2 周）

| 天 | 任务 | 主责 |
|---|---|---|
| 第 1 天 | Git 仓库/分支、VPC/ECS/EIP、安全组、SSH 加固 | 运维 |
| 第 2 天 | 部署数据库+后端、自签名证书+nginx HTTPS | 运维 |
| 第 3 天 | 日志轮转、备份脚本+快照策略、恢复演练 | 运维 |
| 第 4 天 | 前后端联调、逐项截图存证、浏览器导入证书 | 全员 |
| 第 5 天 | 写报告、录 5–8 分钟演示视频、检查交付 5 项 | 全员 |

> 交付 5 项复核：①仓库链接 ②线上 URL（此处为 `https://公网IP`）③项目报告 docx ④证据材料 ⑤演示视频。
> 域名解析 10 分老师已同意放弃，最终访问入口就是 `https://<公网IP>`。
