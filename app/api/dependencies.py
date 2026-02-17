"""
FastAPI dependency injection.

Provides singleton instances of the service layer,
wired to the configured compute provider.
"""

from functools import lru_cache

from app.core.config import get_settings
from app.services.providers.base import ComputeProvider
from app.services.providers.mock_provider import MockComputeProvider
from app.services.vm_service import VMService


@lru_cache
def get_compute_provider() -> ComputeProvider:
    """Get the configured compute provider (singleton)."""
    settings = get_settings()

    if settings.compute_provider == "openstack":
        from app.services.providers.openstack_provider import (
            OpenStackComputeProvider,
        )

        return OpenStackComputeProvider(
            auth_url=settings.os_auth_url,
            username=settings.os_username,
            password=settings.os_password,
            project_name=settings.os_project_name,
            user_domain_name=settings.os_user_domain_name,
            project_domain_name=settings.os_project_domain_name,
            region_name=settings.os_region_name,
        )

    return MockComputeProvider()


@lru_cache
def get_vm_service() -> VMService:
    """Get the VM service (singleton)."""
    return VMService(provider=get_compute_provider())
