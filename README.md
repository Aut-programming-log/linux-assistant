# Linux Assistant

一个基于 `Ollama + LangChain + Django + Vue` 的本地智能问答助手，支持：

- 本地 Linux 知识库问答
- 上传 Markdown 文档后进行会话级问答
- 根据问题自动切换本地检索 / 在线检索
- 流式输出回答
- 多会话聊天记录管理


## 功能特性

- 本地知识库检索
  - 项目内置了 `Linux02：常用的基本命令.md` 的 FAISS 向量索引，可直接体验 Linux 常见命令问答。
- 会话级文档问答
  - 前端支持上传 `.md` 文件，上传后的内容会绑定到当前会话，并优先参与问答。
- 自动路由
  - 用户问题会先判断是否与上传文档相关。
  - 如果无上传文档或问题不相关，则进一步判断是否应该走本地知识库检索。
  - 对实时性更强的问题会自动走网页搜索。
- 流式响应
  - 后端通过 `StreamingHttpResponse` 输出内容，前端边生成边展示。
- 多会话管理
  - 支持新建对话、切换历史对话、删除对话。

## 项目结构

```text
linux-assistant/
├─ llm_front/                  # 前端静态页面
│  ├─ chat.html                # 主聊天页
│  ├─ css/
│  └─ js/
├─ llm_server/                 # Django 后端
│  ├─ manage.py
│  ├─ db.sqlite3
│  ├─ Linux02：常用的基本命令.md
│  ├─ faiss_index/default/     # 已生成的向量索引
│  ├─ chat/                    # 聊天与上传接口
│  ├─ ollama_chat/             # 主对话链路
│  ├─ rag_utils/               # RAG / 翻译 / 网页检索
│  └─ llm_server/              # Django 配置
└─ README.md
```

## 技术栈

- 后端：Django 5
- 前端：Vue 2 + 原生 HTML/CSS/JS
- 大模型：Ollama
- LLM 编排：LangChain
- 向量检索：FAISS
- 网页搜索：DuckDuckGo + WebBaseLoader

## 工作流程

```text
用户提问
  ├─ 如果当前会话已上传文档，先判断问题是否和上传文档相关
  │   └─ 是：使用“上传文档内容 + 大模型知识”回答
  └─ 否：判断是否需要本地知识库检索
      ├─ 是：检索本地 FAISS 索引
      └─ 否：翻译问题后走网页搜索

最后统一交给 Ollama 模型生成回答，并流式返回前端
```

## 默认模型配置

项目代码中默认使用以下 Ollama 模型：

- 对话模型：`qwen3:1.7b`
- 向量模型：`nomic-embed-text:latest`
- 翻译模型：`lauchacarro/qwen2.5-translator:latest`

如果你想换模型，需要同步修改以下文件中的配置：

- `llm_server/ollama_chat/ollama_chat.py`
- `llm_server/rag_utils/rag_retrieve.py`
- `llm_server/rag_utils/rag_indexing.py`
- `llm_server/rag_utils/translator.py`

## 环境要求

- Python 3.11（推荐）
- 已安装并运行 Ollama
- 可访问网络（如果你希望启用网页搜索）

先确认 Ollama 服务可用：

```bash
ollama --version
ollama list
```

## 快速开始

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd linux-assistant
```

### 2. 创建虚拟环境并安装依赖

```bash
python -m venv .venv
```

Windows：

```bash
.venv\Scripts\activate
```

macOS / Linux：

```bash
source .venv/bin/activate
```

安装 Python 依赖：

```bash
pip install django django-cors-headers langchain langchain-core langchain-community langchain-ollama langchain-text-splitters faiss-cpu duckduckgo-search unstructured langdetect beautifulsoup4 lxml markdown
```

说明：

- `unstructured` 用于加载 Markdown 文档
- `faiss-cpu` 用于本地向量检索
- `duckduckgo-search` 用于网页搜索

### 3. 拉取 Ollama 模型

```bash
ollama pull qwen3:1.7b
ollama pull nomic-embed-text:latest
ollama pull lauchacarro/qwen2.5-translator:latest
```

### 4. 启动 Django 后端

```bash
cd llm_server
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

后端启动后，默认接口地址为：

- `http://localhost:8000/chat/session`
- `http://localhost:8000/chat/chat`
- `http://localhost:8000/chat/upload`

### 5. 打开前端页面

最简单的方式是直接打开：

```text
llm_front/chat.html
```

也可以在项目根目录另开一个终端，启动一个静态文件服务：

```bash
python -m http.server 5500
```

然后访问：

```text
http://localhost:5500/llm_front/chat.html
```

## 本地知识库构建

仓库已经包含默认知识库的向量索引，通常不需要重新生成。

如果你想基于新的 Markdown 文档重建索引，可以在 `llm_server` 目录执行：

```bash
python rag_utils/rag_indexing.py
```

默认会处理项目根目录下的：

```text
llm_server/Linux02：常用的基本命令.md
```

你也可以指定自己的 Markdown 文件：

```bash
python rag_utils/rag_indexing.py path/to/your_doc.md
```

生成后的索引会保存到项目根目录下的：

```text
llm_server/faiss_index/default/
```

## 接口说明

### `GET /chat/session`

获取新的会话 ID。

返回示例：

```json
{
  "code": 200,
  "data": "uuid-session-id"
}
```

### `POST /chat/chat`

发送聊天请求，返回流式文本响应。

请求头：

```text
Content-Type: application/x-www-form-urlencoded
X-Chat-Session-ID: <session_id>
```

请求体：

```text
messages={"question":"Linux 删除文件的命令有哪些？"}
```

### `POST /chat/upload`

上传文档到当前会话。

请求头：

```text
X-Chat-Session-ID: <session_id>
```

表单字段：

```text
files=<one or more markdown files>
```

## 使用建议

- 想体验本地知识库问答：
  - 直接问 Linux 基础命令相关问题即可。
- 想体验文档问答：
  - 先上传 `.md` 文件，再围绕该文档提问。
- 想体验联网检索：
  - 询问新闻、天气、实时信息等问题，系统会更倾向于走网页搜索。

## 已知限制

- 当前配置明显偏开发环境：
  - `DEBUG=True`
  - `CORS_ALLOW_ALL_ORIGINS=True`
  - 聊天接口和上传接口使用了 `csrf_exempt`
- 前端接口地址写死为 `http://localhost:8000`
  - 如果你部署到其他机器或端口，需要修改 `llm_front/chat.html` 中的接口地址。
- 上传文档是“会话级内存存储”
  - 服务重启后会丢失，不会写入 FAISS 索引。
- 会话历史也不是服务端持久化
  - 后端会话消息保存在内存中，并带有超时清理逻辑。
  - 当前代码里默认会话超时为 `3600` 秒，最大会话数为 `100`。
- 当前前端上传控件限制为 `.md`
  - 虽然后端会尝试按多种编码解码文本，但 UI 层目前只允许上传 Markdown。
- 网页搜索依赖外网环境
  - 无网络、目标站点不可访问或搜索失败时，效果会明显下降。

## 适合的使用场景

- 本地部署一个轻量 AI 助手原型
- 学习 Django + Ollama + LangChain 的最小可用整合方式
- 演示本地知识库问答、文档问答和联网检索切换
- 作为更完整 AI 应用的起步项目继续二次开发

## 后续可优化方向

- 增加 `requirements.txt` 或 `pyproject.toml`
- 将模型名、端口、索引路径抽成配置项
- 将前端与后端接口地址做环境化配置
- 补充 Docker 部署方式
- 支持更多文档格式，如 `.txt`、`.pdf`
- 为上传文档增加真正的向量化入库能力
- 增加鉴权、日志、错误处理和生产环境配置

## 致谢

- [Ollama](https://ollama.com/)
- [LangChain](https://www.langchain.com/)
- [Django](https://www.djangoproject.com/)
- [FAISS](https://github.com/facebookresearch/faiss)
