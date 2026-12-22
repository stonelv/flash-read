from types import SimpleNamespace

import pytest
from openai import OpenAIError

import summarizer
from config import Config
from summarizer import (
    MAX_CONTENT_CHARS,
    SYSTEM_PROMPT,
    SummaryError,
    _build_messages,
    _chunk_text,
    _open_stream,
    _truncate,
    summarize,
)


def _config(**overrides):
    values = {
        "api_key": "test-key",
        "base_url": "https://api.example.com/v1",
        "model": "test-model",
        "timeout": 42.0,
    }
    values.update(overrides)
    return Config(**values)


def _chunk(content):
    delta = SimpleNamespace(content=content)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta)])


def test_chunk_text_returns_content():
    assert _chunk_text(_chunk("hello")) == "hello"


def test_chunk_text_returns_empty_string_when_no_choices():
    assert _chunk_text(SimpleNamespace(choices=[])) == ""


def test_chunk_text_returns_empty_string_when_content_is_none():
    assert _chunk_text(_chunk(None)) == ""


def test_truncate_keeps_short_text_unchanged():
    assert _truncate("abc") == "abc"


def test_truncate_keeps_text_at_exact_limit_unchanged():
    text = "x" * MAX_CONTENT_CHARS

    assert _truncate(text) == text


def test_truncate_cuts_long_text_and_appends_notice():
    text = "x" * (MAX_CONTENT_CHARS + 100)

    result = _truncate(text)

    assert result.startswith("x" * MAX_CONTENT_CHARS)
    assert result.endswith("（正文过长，以上为截断内容）")


def test_build_messages_contains_system_prompt_and_article():
    messages = _build_messages("文章正文")

    assert messages[0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert messages[1]["role"] == "user"
    assert "文章正文" in messages[1]["content"]
    assert "请总结" in messages[1]["content"]


def test_summarize_yields_non_empty_pieces(monkeypatch):
    monkeypatch.setattr(
        summarizer,
        "_open_stream",
        lambda text, config: [_chunk("你"), _chunk(""), _chunk(None), _chunk("好")],
    )

    pieces = list(summarize("文章正文", _config()))

    assert pieces == ["你", "好"]


def test_summarize_wraps_openai_error_from_open_stream(monkeypatch):
    def failing_open_stream(text, config):
        raise OpenAIError("boom")

    monkeypatch.setattr(summarizer, "_open_stream", failing_open_stream)

    with pytest.raises(SummaryError, match="调用模型失败: boom"):
        list(summarize("文章正文", _config()))


def test_summarize_wraps_openai_error_raised_mid_stream(monkeypatch):
    def failing_stream(text, config):
        yield _chunk("部分")
        raise OpenAIError("connection reset")

    monkeypatch.setattr(summarizer, "_open_stream", failing_stream)

    with pytest.raises(SummaryError, match="调用模型失败: connection reset"):
        list(summarize("文章正文", _config()))


class _FakeClient:
    instances: list["_FakeClient"] = []

    def __init__(self, **kwargs):
        self.init_kwargs = kwargs
        self.create_kwargs = None
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )
        _FakeClient.instances.append(self)

    def _create(self, **kwargs):
        self.create_kwargs = kwargs
        return ["stream-sentinel"]


def test_open_stream_passes_config_to_client_and_request(monkeypatch):
    _FakeClient.instances = []
    monkeypatch.setattr(summarizer, "OpenAI", _FakeClient)

    stream = _open_stream("文章正文", _config())

    client = _FakeClient.instances[-1]
    assert stream == ["stream-sentinel"]
    assert client.init_kwargs == {
        "api_key": "test-key",
        "base_url": "https://api.example.com/v1",
        "timeout": 42.0,
    }
    assert client.create_kwargs["model"] == "test-model"
    assert client.create_kwargs["stream"] is True
    assert [m["role"] for m in client.create_kwargs["messages"]] == [
        "system",
        "user",
    ]
    assert "文章正文" in client.create_kwargs["messages"][1]["content"]


def test_open_stream_passes_none_base_url_when_empty(monkeypatch):
    _FakeClient.instances = []
    monkeypatch.setattr(summarizer, "OpenAI", _FakeClient)

    _open_stream("文章正文", _config(base_url=""))

    assert _FakeClient.instances[-1].init_kwargs["base_url"] is None
