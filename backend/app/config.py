from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/livetrack"
    secret_key: str = "CHANGE_ME"
    access_token_expire_minutes: int = 480
    cors_origins: str = "http://localhost:5173"
    admin_email: str = "admin@livetrack.local"
    admin_password: str = "ChangeMe123!"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "noreply@livetrack.local"

    class Config:
        env_file = ".env"

settings = Settings()
