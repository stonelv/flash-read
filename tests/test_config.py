import pytest

import config
from config import ConfigError, DEFAULT_TIMEOUT, load_config


@pytest.fixture(autouse=True)
def _isolate_env(monkeypatch):
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    for name in ("API_KEY", "BASE_URL", "MODEL", "TIMEOUT"):
        monkeypatch.delenv(name, raising=False)


def test_load_config_reads_all_env_vars(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    monkeypatch.setenv("BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("MODEL", "gpt-test")
    monkeypatch.setenv("TIMEOUT", "30")

    cfg = load_config()

    assert cfg.api_key == "secret"
    assert cfg.base_url == "https://example.com/v1"
    assert cfg.model == "gpt-test"
    assert cfg.timeout == 30.0


def test_base_url_defaults_to_empty_string(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    monkeypatch.setenv("MODEL", "gpt-test")

    assert load_config().base_url == ""


def test_timeout_defaults_when_unset(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    monkeypatch.setenv("MODEL", "gpt-test")

    assert load_config().timeout == DEFAULT_TIMEOUT


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.setenv("MODEL", "gpt-test")

    with pytest.raises(ConfigError, match="API_KEY"):
        load_config()


def test_missing_model_raises(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")

    with pytest.raises(ConfigError, match="MODEL"):
        load_config()


def test_missing_both_vars_are_both_listed():
    with pytest.raises(ConfigError) as excinfo:
        load_config()

    assert "API_KEY" in str(excinfo.value)
    assert "MODEL" in str(excinfo.value)


@pytest.mark.parametrize("bad_timeout", ["abc", "0", "-5"])
def test_invalid_timeout_raises(monkeypatch, bad_timeout):
    monkeypatch.setenv("API_KEY", "secret")
    monkeypatch.setenv("MODEL", "gpt-test")
    monkeypatch.setenv("TIMEOUT", bad_timeout)

    with pytest.raises(ConfigError, match="TIMEOUT"):
        load_config()
