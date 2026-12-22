# flash-read

> 30 秒读懂一篇文章 —— 从命令行传入文章链接，自动抓取正文并用大模型生成简洁的中文总结。

## ✨ 特性

- **一键总结**：传入文章 URL，自动抓取并提取正文，调用大模型生成总结
- **流式输出**：边生成边显示，无需等待完整结果
- **30 秒阅读**：输出格式为「一句话核心结论 + 3–5 条要点 + 适合谁读」，快速把握文章重点
- **兼容 OpenAI 接口**：通过 `BASE_URL` 可切换任意 OpenAI 兼容服务
- **可配置超时**：默认 180 秒，可通过 `TIMEOUT` 调整
- **单元测试**：pytest 覆盖配置、抓取、总结与 CLI 逻辑

## 🚀 快速开始

### 环境要求

- Python >= 3.13
- [uv](https://docs.astral.sh/uv/)

### 安装

```bash
git clone https://github.com/stonelv/flash-read.git
cd flash-read
uv sync
```

### 配置环境变量

复制示例文件并填入你的配置：

```bash
cp .env.example .env
```

| 变量 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `API_KEY` | 是 | — | OpenAI 兼容接口的 API Key |
| `BASE_URL` | 否 | `https://api.openai.com/v1` | 接口地址 |
| `MODEL` | 是 | — | 模型名称，如 `gpt-4o` |
| `TIMEOUT` | 否 | `180` | 模型请求超时时间（秒，正数） |

### 使用

```bash
uv run main.py https://example.com/some-article
```

输出示例：

```text
正在抓取: https://example.com/some-article
 本文介绍了……
- 要点一……
- 要点二……
- 要点三……
适合关注……的读者。
```

### 运行测试

```bash
uv run pytest
```

## 📁 项目结构

```text
flash-read/
├── main.py          # CLI 入口：解析参数、编排流程、统一错误处理
├── config.py        # 加载并校验 .env 配置
├── article.py       # 抓取网页并提取正文纯文本
├── summarizer.py    # 流式调用大模型生成总结
├── tests/           # 单元测试
│   ├── test_config.py
│   ├── test_article.py
│   ├── test_summarizer.py
│   └── test_main.py
├── .env.example     # 环境变量示例
└── pyproject.toml   # 项目配置与依赖
```

## 📄 License

MIT
