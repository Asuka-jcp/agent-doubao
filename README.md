# 豆包智能体（对话式）

这是一个可直接运行的**对话式智能体**示例，默认接入豆包大模型（火山引擎 Ark）。

## 功能

- ✅ 接入豆包大模型（OpenAI 兼容接口）
- ✅ 支持多轮对话（会话记忆）
- ✅ 命令行对话体验（可持续聊天）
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

输入 `exit` 或 `quit` 可退出。

## 4. 可选参数

```bash
python agent.py --temperature 0.7 --max-tokens 1024 --system-prompt "你是我的全能工作助理"
```

## 5. 注意事项

- 这是通用智能体骨架，你可以继续增加：
  - 知识库检索（RAG）
  - 函数调用（比如查天气、查数据库）
  - Web 服务封装（FastAPI/Flask）
- 如果返回 401/403，请检查 API Key 与模型权限。
- 如果返回模型不存在，请检查 `ARK_MODEL`（Endpoint ID）是否正确。

