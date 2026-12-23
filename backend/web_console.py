"""后端自带的 API 调试首页：浏览器打开根路径即可验证服务、登录并测试接口。

这不是面向最终用户的业务前端（那由前端组员开发），而是开发/演示阶段的接口自检台。
注册方式：在 app.py 中调用 register_home(app)。
"""
from flask import Response


HOME_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ADR 系统 · API 调试台</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
         background: #f5f6f8; color: #1f2430; line-height: 1.6; }
  .wrap { max-width: 900px; margin: 0 auto; padding: 32px 20px 60px; }
  h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
  .sub { color: #6b7280; font-size: 13px; margin-bottom: 20px; }
  .card { background: #fff; border: 1px solid #e5e7eb; border-radius: 10px;
          padding: 18px 20px; margin-bottom: 16px; }
  .card h2 { font-size: 15px; font-weight: 600; margin: 0 0 12px; }
  .badge { display: inline-flex; align-items: center; gap: 6px; font-size: 13px;
           background: #e7f7ee; color: #16794a; padding: 4px 10px; border-radius: 20px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #1db954; }
  .row { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
  input, select, textarea { font-family: "Consolas", "Courier New", monospace; font-size: 13px;
           border: 1px solid #d1d5db; border-radius: 6px; padding: 8px 10px; background: #fff; }
  input:focus, textarea:focus, select:focus { outline: 2px solid #93c5fd; border-color: #3b82f6; }
  button { font-size: 13px; border: 1px solid #d1d5db; background: #fff; color: #1f2430;
           border-radius: 6px; padding: 7px 14px; cursor: pointer; }
  button:hover { background: #f3f4f6; }
  button.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
  button.primary:hover { background: #1d4ed8; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 8px; }
  .grid button { text-align: left; font-size: 12px; }
  .tag { display: inline-block; font-size: 11px; font-weight: 600; padding: 1px 6px;
         border-radius: 4px; margin-right: 6px; }
  .get { background: #dbeafe; color: #1e40af; }
  .post { background: #dcfce7; color: #166534; }
  .put { background: #fef3c7; color: #92400e; }
  .delete { background: #fee2e2; color: #991b1b; }
  .token { margin-top: 10px; font-size: 12px; color: #6b7280; word-break: break-all; }
  .token b { color: #1f2430; }
  textarea { width: 100%; min-height: 72px; resize: vertical; margin-top: 8px; }
  .path { flex: 1; min-width: 300px; }
  pre { background: #f8fafc; border: 1px solid #e5e7eb; border-radius: 8px; padding: 14px;
        font-size: 12px; overflow: auto; max-height: 340px; margin: 0;
        font-family: "Consolas", "Courier New", monospace; }
  .status { font-size: 12px; margin-bottom: 8px; color: #6b7280; }
  .hint { font-size: 12px; color: #9ca3af; margin-top: 10px; }
  code { background: #eef1f5; padding: 1px 5px; border-radius: 4px; font-size: 12px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>ADR 上报与因果评价系统 · API 调试台</h1>
  <div class="sub">后端自检入口 · 业务页面由前端组员开发 · 基址 <code id="base">/api</code></div>

  <div class="card">
    <h2>服务状态</h2>
    <div class="row">
      <span class="badge"><span class="dot"></span><span id="healthText">检测中…</span></span>
      <button onclick="call('GET','/api/health')">重新检测</button>
    </div>
  </div>

  <div class="card">
    <h2>1. 登录获取 token</h2>
    <div class="row">
      <input id="username" value="pharm01" placeholder="用户名" style="width:130px">
      <input id="password" value="123456" placeholder="密码" style="width:130px">
      <button class="primary" onclick="login()">登录</button>
      <button onclick="call('POST','/api/auth/logout')">退出</button>
    </div>
    <div class="token" id="tokenBox">未登录。其余接口需带 token，登录后将自动注入。</div>
  </div>

  <div class="card">
    <h2>2. 快捷接口</h2>
    <div class="grid" id="quick"></div>
  </div>

  <div class="card">
    <h2>3. 自定义请求</h2>
    <div class="row">
      <select id="method">
        <option>GET</option><option>POST</option><option>PUT</option><option>DELETE</option>
      </select>
      <input id="path" class="path" value="/api/stats/overview" placeholder="/api/...">
      <button class="primary" onclick="send()">发送</button>
    </div>
    <textarea id="body" placeholder="JSON 请求体（GET/DELETE 可留空）">{}</textarea>
  </div>

  <div class="card">
    <h2>响应结果</h2>
    <div class="status" id="status">尚未发送请求</div>
    <pre id="result">—</pre>
    <div class="hint">提示：提交评价只传 q1~q10（1是/2否/3不知道）与 comment，分数由后端计算。</div>
  </div>
</div>

<script>
let TOKEN = "";
const QUICK = [
  ["GET", "/api/auth/me", "当前用户"],
  ["GET", "/api/stats/overview", "统计总览"],
  ["GET", "/api/stats/by-grade", "分级分布"],
  ["GET", "/api/stats/by-drug?limit=10", "药品排名"],
  ["GET", "/api/stats/trend?months=6", "时间趋势"],
  ["GET", "/api/reports?page=1&size=5", "报告列表"],
  ["GET", "/api/logs?page=1&size=5", "操作日志"],
];

const $ = (id) => document.getElementById(id);

function show(status, text) {
  $("status").textContent = status;
  $("result").textContent = text;
}

async function request(method, path, body) {
  const headers = {};
  if (TOKEN) headers["Authorization"] = "Bearer " + TOKEN;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const opt = { method, headers };
  if (body !== undefined) opt.body = JSON.stringify(body);
  try {
    const res = await fetch(path, opt);
    const json = await res.json();
    show("HTTP " + res.status + " · code " + json.code, JSON.stringify(json, null, 2));
    return json;
  } catch (e) {
    show("请求失败", String(e));
    return null;
  }
}

async function call(method, path, body) {
  return await request(method, path, body);
}

async function login() {
  const json = await request("POST", "/api/auth/login", {
    username: $("username").value, password: $("password").value
  });
  if (json && json.code === 0) {
    TOKEN = json.data.token;
    $("tokenBox").innerHTML = "<b>已登录</b> " + json.data.user.realName +
      "（role=" + json.data.user.role + "）· token: " + TOKEN.slice(0, 40) + "…";
  } else {
    TOKEN = "";
    $("tokenBox").textContent = "登录失败，其余接口将返回 401。";
  }
}

async function send() {
  const method = $("method").value;
  const path = $("path").value;
  let body;
  if (method === "POST" || method === "PUT") {
    try { body = JSON.parse($("body").value || "{}"); }
    catch (e) { show("JSON 格式错误", String(e)); return; }
    await call(method, path, body);
  } else {
    await call(method, path);
  }
}

async function checkHealth() {
  const json = await request("GET", "/api/health");
  if (json && json.code === 0) $("healthText").textContent = "服务运行中 · " + json.data.service;
  else $("healthText").textContent = "服务异常";
}

(function init() {
  const grid = $("quick");
  QUICK.forEach(([m, p, label]) => {
    const b = document.createElement("button");
    b.innerHTML = '<span class="tag ' + m.toLowerCase() + '">' + m + '</span>' + label;
    b.onclick = () => { $("method").value = m; $("path").value = p; call(m, p); };
    grid.appendChild(b);
  });
  checkHealth();
})();
</script>
</body>
</html>
"""


def register_home(app):
    """把一个 API 调试首页挂到根路径 /。"""
    @app.get("/")
    def home():
        return Response(HOME_HTML.encode("utf-8"), content_type="text/html; charset=utf-8")
