"""抓取网页并提取正文纯文本。"""

from html.parser import HTMLParser
from urllib.request import Request, urlopen

MIN_CONTENT_CHARS = 50
REQUEST_TIMEOUT = 20
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


class ArticleError(Exception):
    """文章抓取失败或正文内容不可用。"""


class _TextExtractor(HTMLParser):
    """把 HTML 转成纯文本，跳过 script/style 等非正文标签。"""

    SKIP_TAGS = {"script", "style", "noscript", "head", "svg"}
    BLOCK_TAGS = {
        "p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6",
        "tr", "article", "section", "blockquote", "pre",
    }

    def __init__(self):
        super().__init__()
        self._parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag in self.BLOCK_TAGS:
            self._parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
        elif tag in self.BLOCK_TAGS:
            self._parts.append("\n")

    def handle_data(self, data):
        if self._skip_depth == 0:
            self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        lines = (line.strip() for line in raw.splitlines())
        return "\n".join(line for line in lines if line)


def fetch_article(url: str) -> str:
    """下载网页并返回可直接交给模型的正文文本。"""
    try:
        body, content_type = _download(url)
    except (OSError, ValueError) as exc:
        raise ArticleError(f"抓取文章失败: {exc}") from exc

    text = body.strip() if content_type == "text/plain" else extract_text(body)
    if len(text) < MIN_CONTENT_CHARS:
        raise ArticleError("提取到的正文过短，可能不是可总结的文章页面")
    return text


def extract_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return parser.get_text()


def _download(url: str) -> tuple[str, str]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        body = response.read().decode(charset, errors="replace")
        content_type = response.headers.get_content_type()
    return body, content_type
