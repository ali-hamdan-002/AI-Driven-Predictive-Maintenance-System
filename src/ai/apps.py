from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class AiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ai'
    def ready(self):
            logger.debug("AiConfig.ready() running — importing signals")
            import ai.signals  