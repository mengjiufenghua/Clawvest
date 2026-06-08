from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_path: str = "./data/clawvest.db"
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_days: int = 7
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50
    feishu_app_id: str = ""
    feishu_app_secret: str = ""
    feishu_verification_token: str = ""
    openclaw_base_url: str = "http://127.0.0.1:18789"
    openclaw_gateway_token: str = "clawvest-dev-token"
    openclaw_enabled: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
