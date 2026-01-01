from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    questdb_host: str = Field(default="127.0.0.1", env="QUESTDB_HOST")
    questdb_port: int = Field(default=9000, env="QUESTDB_PORT")
    questdb_ilp_port: int = Field(default=9009, env="QUESTDB_ILP_PORT")

    class Config:
        env_file = ".env"
