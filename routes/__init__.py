# routes/__init__.py
from .chat_routes import chat_bp
from .account_routes import account_bp
from .admin_routes import admin_bp
from .analytics_routes import analytics_bp
from .feedback_routes import feedback_bp 

__all__ = ['chat_bp', 'account_bp', 'admin_bp', 'analytics_bp', 'feedback_bp']