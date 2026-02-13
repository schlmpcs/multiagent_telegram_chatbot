import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    PINECONE_API_KEY: str
    PINECONE_ENV: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "corporate-chatbot"
    
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_WEBHOOK_SECRET: str
    
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"

settings = Settings()
