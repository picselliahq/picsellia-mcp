from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    picsellia_api_token: str
    picsellia_organization_name: str | None = None
    picsellia_host: str = "https://app.picsellia.com"
    mcp_transport: str = "stdio"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
