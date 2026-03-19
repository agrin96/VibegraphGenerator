from typing import Any
from pydantic_settings import BaseSettings, SettingsConfigDict


_SENTINAL: Any = object()


class _AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env')
    name: str = 'boogawooga'
    openrouter_api_key: str = _SENTINAL
    openrouter_base_url: str = 'https://openrouter.ai/api/v1'


AppSettings = _AppSettings()
