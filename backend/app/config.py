
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # DATABASE
    database_url: str

    # SECURITY
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 480

    # FRONTEND
    cors_origins: str = "http://localhost:5173"

    # OWNER ACCOUNT
    admin_email: str
    admin_password: str = Field(min_length=12)

    # EMAIL NOTIFICATIONS
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "noreply@globallogistics.com"


settings = Settings()
