import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"enable_auth": False, "API_KEYS": ""}, "ENABLE_AUTH=true"),
        ({"enable_auth": True, "API_KEYS": ""}, "API_KEYS"),
        (
            {"enable_auth": True, "API_KEYS": "test-key", "cors_origins": "*"},
            "CORS_ORIGINS",
        ),
    ],
)
def test_production_requires_auth_and_explicit_cors_origins(overrides, error):
    with pytest.raises(ValidationError, match=error):
        Settings(_env_file=None, app_env="production", **overrides)


def test_api_keys_environment_variable_is_supported(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("API_KEYS", "first-key, second-key")
    monkeypatch.delenv("API_KEYS_STR", raising=False)

    config = Settings(_env_file=None)

    assert config.api_keys == ["first-key", "second-key"]


def test_production_accepts_auth_and_explicit_origins():
    config = Settings(
        _env_file=None,
        app_env="production",
        enable_auth=True,
        API_KEYS="test-key",
        cors_origins="https://app.example.com",
    )

    assert config.api_keys == ["test-key"]
    assert config.cors_origin_list == ["https://app.example.com"]
