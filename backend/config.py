from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Gmail API
    google_client_id: str
    google_client_secret: str
    gmail_refresh_token: Optional[str] = None

    # WhatsApp Business API
    whatsapp_api_key: str
    whatsapp_phone_number_id: str
    whatsapp_business_account_id: str

    # Claude API
    anthropic_api_key: str

    # Database
    database_url: str = "sqlite:///./invoices.db"

    # Server
    debug: bool = False
    log_level: str = "INFO"
    webhook_secret: str

    # Retry Configuration
    max_retries: int = 5
    retry_backoff_seconds: int = 300

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
