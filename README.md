# 豆包智能体（对话式）

这是一个可直接运行的**对话式智能体**示例，默认接入豆包大模型（火山引擎 Ark）。

## 功能

- ✅ 接入豆包大模型（OpenAI 兼容接口）
- ✅ 支持多轮对话（会话记忆）
- ✅ 内置工具调用（时间查询、数学计算）
- ✅ 支持会话管理命令（重置/保存/加载）
- ✅ 系统提示词可自定义（让智能体更“懂你”）

## 1. 环境准备

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. 配置环境变量

复制模板文件：

```bash
cp .env.example .env
```

编辑 `.env`：

- `ARK_API_KEY`：你的火山引擎 API Key
- `ARK_MODEL`：你的豆包模型 ID（Endpoint ID）
- `ARK_BASE_URL`：默认已配置为 Ark OpenAI 兼容地址，可按需修改

## 3. 运行智能体

```bash
python agent.py
```

输入 `/help` 查看可用命令，输入 `exit` 或 `quit` 退出。

## 4. 可选参数

```bash
python agent.py --temperature 0.7 --max-tokens 1024 --system-prompt "你是我的全能工作助理"
```

## 5. 会话命令

- `/help`：显示帮助
- `/reset`：清空历史（保留 system prompt）
- `/save chat.json`：保存历史对话
- `/load chat.json`：恢复历史对话

## 6. 如何继续添加新功能

你可以在 `agent.py` 的 `tools` 和 `_run_tool` 中继续扩展函数：

1. 在 `tools` 里定义新工具的 JSON Schema（名字、说明、参数）。
2. 在 `_run_tool` 里实现该工具的具体逻辑。
3. 在 `chat()` 的工具循环里，模型会自动决定何时调用工具。

例如你可以继续加：
- 天气查询
- 待办事项管理
- 企业内部 API 查询
- 数据库检索 / RAG

## 7. 注意事项

- 如果返回 401/403，请检查 API Key 与模型权限。
- 如果返回模型不存在，请检查 `ARK_MODEL`（Endpoint ID）是否正确。
- 工具调用需要模型支持 function/tool calling。

