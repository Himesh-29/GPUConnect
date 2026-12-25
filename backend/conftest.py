"""Shared pytest fixtures for the GPUConnect backend test suite."""
import pytest


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """Use MD5PasswordHasher in tests to avoid slow PBKDF2 hashing."""
    settings.PASSWORD_HASHERS = [
        "django.contrib.auth.hashers.MD5PasswordHasher",
    ]
