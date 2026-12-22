import pytest

import article
from article import ArticleError, MIN_CONTENT_CHARS, extract_text, fetch_article

LONG_BODY_TEXT = "这是一段足够长的正文内容，用来满足最少字符数的要求。" * 3


class _FakeHeaders:
    def __init__(self, content_type="text/html", charset=None):
        self._content_type = content_type
        self._charset = charset

    def get_content_type(self):
        return self._content_type

    def get_content_charset(self):
        return self._charset


class _FakeResponse:
    def __init__(self, body: bytes, headers: _FakeHeaders):
        self._body = body
        self.headers = headers

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def _install_fake_urlopen(
    monkeypatch, body: bytes, *, content_type="text/html", charset=None
):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return _FakeResponse(body, _FakeHeaders(content_type, charset))

    monkeypatch.setattr(article, "urlopen", fake_urlopen)
    return captured


def test_extract_text_skips_script_style_and_head():
    html = (
        "<html><head><title>标题</title><style>body{color:red}</style></head>"
        "<body><p>正文</p><script>alert(1)</script></body></html>"
    )

    assert extract_text(html) == "正文"


def test_extract_text_unescapes_entities():
    assert extract_text("<p>a &amp; b &lt; c</p>") == "a & b < c"


def test_extract_text_separates_block_elements_on_own_lines():
    html = "<article><h1>标题</h1><p>第一段</p><p>第二段<br>换行</p></article>"

    assert extract_text(html) == "标题\n第一段\n第二段\n换行"


def test_extract_text_drops_blank_lines_and_trims_whitespace():
    assert extract_text("<div>  多余空格  </div>\n\n<div>   </div>") == "多余空格"


def test_fetch_article_returns_extracted_text_from_html(monkeypatch):
    html = f"<html><body><p>{LONG_BODY_TEXT}</p></body></html>"
    _install_fake_urlopen(monkeypatch, html.encode("utf-8"))

    assert fetch_article("https://example.com/post") == LONG_BODY_TEXT


def test_fetch_article_returns_plain_text_as_is(monkeypatch):
    body = "  " + LONG_BODY_TEXT + "  "
    _install_fake_urlopen(
        monkeypatch, body.encode("utf-8"), content_type="text/plain"
    )

    assert fetch_article("https://example.com/raw.txt") == body.strip()


def test_fetch_article_respects_declared_charset(monkeypatch):
    html = f"<p>{LONG_BODY_TEXT}</p>"
    _install_fake_urlopen(
        monkeypatch, html.encode("gbk"), charset="gbk"
    )

    assert fetch_article("https://example.com/gbk") == LONG_BODY_TEXT


def test_fetch_article_sends_user_agent_and_timeout(monkeypatch):
    captured = _install_fake_urlopen(
        monkeypatch, f"<p>{LONG_BODY_TEXT}</p>".encode("utf-8")
    )

    fetch_article("https://example.com/post")

    assert captured["request"].full_url == "https://example.com/post"
    assert captured["request"].get_header("User-agent") == article.USER_AGENT
    assert captured["timeout"] == article.REQUEST_TIMEOUT


def test_fetch_article_too_short_raises(monkeypatch):
    short_text = "太短"
    assert len(short_text) < MIN_CONTENT_CHARS
    _install_fake_urlopen(monkeypatch, f"<p>{short_text}</p>".encode("utf-8"))

    with pytest.raises(ArticleError, match="正文过短"):
        fetch_article("https://example.com/short")


def test_fetch_article_wraps_download_os_error(monkeypatch):
    def failing_urlopen(request, timeout):
        raise OSError("network down")

    monkeypatch.setattr(article, "urlopen", failing_urlopen)

    with pytest.raises(ArticleError, match="抓取文章失败: network down"):
        fetch_article("https://example.com/post")


def test_fetch_article_wraps_invalid_url_value_error(monkeypatch):
    def failing_urlopen(request, timeout):
        raise ValueError("unknown url type")

    monkeypatch.setattr(article, "urlopen", failing_urlopen)

    with pytest.raises(ArticleError, match="抓取文章失败"):
        fetch_article("not-a-url")
