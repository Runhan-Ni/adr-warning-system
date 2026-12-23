"""ADR 上报与因果评价系统 - Flask 应用入口。

启动：python app.py
默认监听 0.0.0.0:5000，可用环境变量 PORT 修改。
"""
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config import Config
from routes import assessments, auth, logs, reports, stats
from utils import db
from utils.response import fail, ok
from web_console import register_home


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 跨域：生产环境把 CORS_ORIGINS 设为你的域名，不要用 *
    CORS(app, origins=Config.CORS_ORIGINS.split(",") if Config.CORS_ORIGINS != "*" else "*")

    # 注册蓝图
    app.register_blueprint(auth.auth_bp)
    app.register_blueprint(reports.reports_bp)
    app.register_blueprint(assessments.assessments_bp)
    app.register_blueprint(logs.logs_bp)
    app.register_blueprint(stats.stats_bp)

    # 请求结束关闭数据库连接
    app.teardown_appcontext(db.close_db)

    # 首页：开发/演示用的 API 调试台（业务前端由前端组员另行开发）
    register_home(app)

    # 健康检查：部署后验证服务是否存活，截图可当证据
    @app.get("/api/health")
    def health():
        return ok({"status": "up", "service": "adr-backend"})

    # 统一错误处理：所有异常返回统一格式，避免把堆栈暴露给前端
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return fail(e.code, e.description, e.code)

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        app.logger.exception("未处理的异常")
        return fail(500, "服务器内部错误", 500)

    return app


app = create_app()

if __name__ == "__main__":
    import os
    # 默认关闭 debug（部署要求）；本地需要热重载时设 FLASK_DEBUG=1
    debug_mode = os.getenv("FLASK_DEBUG", "0") == "1"
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=debug_mode,
        use_reloader=False,
    )
