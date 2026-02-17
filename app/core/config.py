"""
Application configuration via environment variables.
Follows 12-factor app methodology.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "OpenStack VM Lifecycle API"
    app_version: str = "1.0.0"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Compute Provider
    compute_provider: str = "mock"  # "mock" or "openstack"

    # OpenStack credentials (used when compute_provider = "openstack")
    os_auth_url: str = ""
    os_username: str = ""
    os_password: str = ""
    os_project_name: str = ""
    os_user_domain_name: str = "Default"
    os_project_domain_name: str = "Default"
    os_region_name: str = "RegionOne"

    # Logging
    log_level: str = "INFO"

    # Pagination defaults
    default_page_limit: int = 20
    max_page_limit: int = 100

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
