from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # BioStar2
    BIOSTAR2_URL: str = "https://localhost:443"
    BIOSTAR2_USER: str = "admin"
    BIOSTAR2_PASSWORD: str = "password"
    BIOSTAR2_VERIFY_SSL: bool = False

    # Face matching
    MATCH_THRESHOLD: float = 0.40

    # Cache
    CACHE_REFRESH_MINUTES: int = 10

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Telegram bot
    TELEGRAM_BOT_TOKEN: str = ""

    # Middleware URL (used by Telegram bot to call /verify)
    # If bot runs on same PC as middleware: http://localhost:8000
    # If bot runs on different machine: http://YOUR_SERVER_IP:8000
    MIDDLEWARE_URL: str = "http://localhost:8000"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
