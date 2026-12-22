"""调用大模型生成文章总结。"""

from collections.abc import Iterator

from openai import OpenAI, OpenAIError

from config import Config

MAX_CONTENT_CHARS = 20000

SYSTEM_PROMPT = """你是一个高效的文章总结助手。用户会给你一篇文章的内容，请输出一份中文总结，
让读者能在 30 秒内了解文章的核心内容。格式要求：
1. 第一行用一句话概括文章的核心结论（不超过 50 字）。
2. 然后用 3-5 条要点列出关键信息，每条不超过 40 字。
3. 最后用一句话说明这篇文章适合谁读 / 有什么值得注意的地方（可选，若文章无明显倾向可省略）。
不要添加原文没有的信息，不要使用 Markdown 标题。"""


class SummaryError(Exception):
    """模型调用失败。"""


def summarize(text: str, config: Config) -> Iterator[str]:
    """流式调用模型，逐段产出总结文本。"""
    try:
        stream = _open_stream(text, config)
        for chunk in stream:
            content = _chunk_text(chunk)
            if content:
                yield content
    except OpenAIError as exc:
        raise SummaryError(f"调用模型失败: {exc}") from exc


def _open_stream(text: str, config: Config):
    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url or None,
        timeout=config.timeout,
    )
    return client.chat.completions.create(
        model=config.model,
        messages=_build_messages(text),
        stream=True,
    )


def _build_messages(text: str) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"请总结下面这篇文章：\n\n{_truncate(text)}"},
    ]


def _truncate(text: str) -> str:
    if len(text) <= MAX_CONTENT_CHARS:
        return text
    return text[:MAX_CONTENT_CHARS] + "\n\n（正文过长，以上为截断内容）"


def _chunk_text(chunk) -> str:
    if not chunk.choices:
        return ""
    return chunk.choices[0].delta.content or ""
