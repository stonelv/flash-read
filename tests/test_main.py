import pytest

import main as cli
from article import ArticleError
from config import Config, ConfigError
from summarizer import SummaryError


def _config():
    return Config(api_key="k", base_url="", model="m", timeout=1.0)


def test_main_streams_summary_to_stdout(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: _config())
    monkeypatch.setattr(cli, "fetch_article", lambda url: "文章正文")
    monkeypatch.setattr(
        cli, "summarize", lambda text, config: iter(["你好", "，", "世界"])
    )

    exit_code = cli.main(["https://example.com/post"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out == "你好，世界\n"
    assert "正在抓取: https://example.com/post" in captured.err


def test_main_returns_error_when_config_invalid(monkeypatch, capsys):
    def failing_load_config():
        raise ConfigError("缺少环境变量: API_KEY（请检查 .env）")

    monkeypatch.setattr(cli, "load_config", failing_load_config)

    exit_code = cli.main(["https://example.com/post"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "错误: 缺少环境变量: API_KEY" in captured.err


def test_main_returns_error_when_fetch_fails(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: _config())

    def failing_fetch(url):
        raise ArticleError("抓取文章失败: HTTP Error 404")

    monkeypatch.setattr(cli, "fetch_article", failing_fetch)

    exit_code = cli.main(["https://example.com/post"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "错误: 抓取文章失败: HTTP Error 404" in captured.err


def test_main_returns_error_when_summary_fails_before_output(monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: _config())
    monkeypatch.setattr(cli, "fetch_article", lambda url: "文章正文")

    def failing_summarize(text, config):
        raise SummaryError("调用模型失败: boom")
        yield  # pragma: no cover

    monkeypatch.setattr(cli, "summarize", failing_summarize)

    exit_code = cli.main(["https://example.com/post"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "错误: 调用模型失败: boom" in captured.err


def test_main_prints_partial_output_then_error_when_stream_breaks(
    monkeypatch, capsys
):
    monkeypatch.setattr(cli, "load_config", lambda: _config())
    monkeypatch.setattr(cli, "fetch_article", lambda url: "文章正文")

    def broken_summarize(text, config):
        yield "部分总结"
        raise SummaryError("调用模型失败: connection reset")

    monkeypatch.setattr(cli, "summarize", broken_summarize)

    exit_code = cli.main(["https://example.com/post"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == "部分总结\n"
    assert "错误: 调用模型失败: connection reset" in captured.err


def test_main_requires_url_argument(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main([])

    captured = capsys.readouterr()
    assert excinfo.value.code == 2
    assert "url" in captured.err
