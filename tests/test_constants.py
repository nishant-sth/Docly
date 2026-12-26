"""Configuration parsing must never stop the app from importing."""

from src.constants import _env_int_or_default


def test_valid_override_is_used(monkeypatch):
    monkeypatch.setenv("RERANK_CANDIDATES", "12")

    assert _env_int_or_default("RERANK_CANDIDATES", 20) == 12


def test_malformed_value_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("RERANK_CANDIDATES", "twenty")

    assert _env_int_or_default("RERANK_CANDIDATES", 20) == 20


def test_empty_value_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("RERANK_CANDIDATES", "  ")

    assert _env_int_or_default("RERANK_CANDIDATES", 20) == 20


def test_missing_value_uses_default(monkeypatch):
    monkeypatch.delenv("RERANK_CANDIDATES", raising=False)

    assert _env_int_or_default("RERANK_CANDIDATES", 20) == 20
