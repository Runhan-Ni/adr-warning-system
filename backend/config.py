"""应用配置。所有敏感项从环境变量读取，本地开发可用默认值。"""
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    # Flask（默认密钥仅用于本地开发，部署时务必用环境变量覆盖）
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production-please-use-random-32bytes")

    # MySQL
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
    DB_NAME = os.getenv("DB_NAME", "adr_system")
    DB_CHARSET = "utf8mb4"

    # JWT（默认密钥仅用于本地开发，部署时务必用环境变量覆盖）
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-me-use-random-32bytes-min")
    JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

    # CORS：逗号分隔的来源，本地开发默认放开
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
