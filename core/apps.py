from django.apps import AppConfig
from django.contrib.staticfiles.apps import StaticFilesConfig as BaseStaticFilesConfig


class CoreConfig(AppConfig):
    default = True
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"


class StaticFilesConfig(BaseStaticFilesConfig):
    """Leaves the Tailwind source out of collectstatic (it is not a served file)."""

    ignore_patterns = [*BaseStaticFilesConfig.ignore_patterns, "src"]
