"""Shared pytest fixtures for the GPUConnect backend test suite."""
import pytest

from config.config import GlobalConfigService


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """Use MD5PasswordHasher in tests to avoid slow PBKDF2 hashing."""
    settings.PASSWORD_HASHERS = [
        "django.contrib.auth.hashers.MD5PasswordHasher",
    ]


@pytest.fixture(autouse=True)
def clear_global_config_cache():
    """Ensure GlobalConfigService cache does not leak across tests."""
    GlobalConfigService.clear_cache()
    yield
    GlobalConfigService.clear_cache()
