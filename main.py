"""flash-read: 从命令行接收文章 URL，调用大模型生成 30 秒可读完的总结。"""

import argparse
import sys

from article import ArticleError, fetch_article
from config import Config, ConfigError, load_config
from summarizer import SummaryError, summarize


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        config = load_config()
        print(f"正在抓取: {args.url}", file=sys.stderr)
        text = fetch_article(args.url)
        _stream_summary(text, config)
    except (ConfigError, ArticleError, SummaryError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="抓取文章并用大模型生成 30 秒可读完的总结"
    )
    parser.add_argument("url", help="文章地址")
    return parser.parse_args(argv)


def _stream_summary(text: str, config: Config) -> None:
    printed = False
    try:
        for piece in summarize(text, config):
            print(piece, end="", flush=True)
            printed = True
    finally:
        if printed:
            print()


if __name__ == "__main__":
    raise SystemExit(main())
