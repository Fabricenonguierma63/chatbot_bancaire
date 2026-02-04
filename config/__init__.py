# config/__init__.py
from .database import db_config
from .settings import Config

__all__ = ['db_config', 'Config']