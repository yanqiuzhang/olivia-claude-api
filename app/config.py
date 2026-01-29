from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    backend_url: str = "http://localhost:8000"
    poll_interval: int = 3  # seconds
    debug: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
