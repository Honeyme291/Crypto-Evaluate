from pathlib import Path
from dotenv import load_dotenv

# Force .env values to override system environment variables
load_dotenv(Path(__file__).parent / ".env", override=True)

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ANTHROPIC_API_KEY: str
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com"
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"
    DB_PATH: str = "./storage/sessions.db"
    EXECUTION_TIMEOUT: int = 60
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    JAVA_PATH: str = "java"
    JPBC_MCP_SERVER_PATH: str = "../jpbc-mcp-server/target/mcp-server-1.0.0.jar"

    class Config:
        env_file = ".env"


settings = Settings()
