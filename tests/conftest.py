"""Shared test fixtures."""

import pytest
from httpx import AsyncClient, ASGITransport

from app.api.dependencies import get_compute_provider, get_vm_service
from app.main import app
from app.services.providers.mock_provider import MockComputeProvider
from app.services.vm_service import VMService


@pytest.fixture
def mock_provider():
    """Fresh mock provider for each test."""
    return MockComputeProvider()


@pytest.fixture
def vm_service(mock_provider):
    """VM service wired to a fresh mock provider."""
    return VMService(provider=mock_provider)


@pytest.fixture
async def client(mock_provider, vm_service):
    """Async HTTP test client with dependency overrides."""
    app.dependency_overrides[get_compute_provider] = lambda: mock_provider
    app.dependency_overrides[get_vm_service] = lambda: vm_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def sample_vm_payload():
    """Sample VM creation payload."""
    return {
        "name": "test-server-01",
        "image_id": "ubuntu-22.04",
        "flavor_id": "m1.medium",
        "network_id": "private-net",
        "key_name": "test-key",
        "metadata": {"env": "test"},
    }
