import argparse
import ast
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from dotenv import load_dotenv
from duckduckgo_search import DDGS
from openai import OpenAI


class ToolExecutionError(RuntimeError):
    pass


class DoubaoAgent:
    """支持工具调用和会话管理的豆包对话智能体。"""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        system_prompt: str,
        temperature: float,
        max_tokens: int,
    ):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self.messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]

    @property
    def tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "get_current_time",
                    "description": "获取当前 UTC 时间，适合时间相关问答。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "format": {
                                "type": "string",
                                "description": "时间格式，支持 iso 或 readable。",
                                "enum": ["iso", "readable"],
                                "default": "readable",
                            }
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "calculate",
                    "description": "执行基础数学表达式计算，例如 (12+3)*5/2。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "expression": {
                                "type": "string",
                                "description": "仅允许数字和 + - * / () ** 运算。",
                            }
                        },
                        "required": ["expression"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "联网搜索公开网页信息，返回摘要、标题和链接。",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "要搜索的问题或关键词。",
                            },
                            "max_results": {
                                "type": "integer",
                                "description": "返回结果数量，建议 3-5。",
                                "default": 3,
                            },
                        },
                        "required": ["query"],
                    },
                },
            },
        ]

    def reset(self) -> None:
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def save_history(self, file_path: str) -> str:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.messages, f, ensure_ascii=False, indent=2)
        return f"会话已保存到: {file_path}"

    def load_history(self, file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, list):
            raise ToolExecutionError("会话文件格式错误：应为 JSON 数组。")
        self.messages = loaded
        return f"会话已加载: {file_path}"

    def chat(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})

        for _ in range(3):
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=self.tools,
                tool_choice="auto",
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )

            assistant_msg = resp.choices[0].message
            self.messages.append(assistant_msg.model_dump())

            tool_calls = assistant_msg.tool_calls or []
            if not tool_calls:
                return assistant_msg.content or ""

            for call in tool_calls:
                tool_name = call.function.name
                raw_args = call.function.arguments or "{}"
                try:
                    args = json.loads(raw_args)
                except json.JSONDecodeError:
                    args = {}

                result = self._run_tool(tool_name, args)
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": tool_name,
                        "content": result,
                    }
                )

        raise ToolExecutionError("工具调用次数过多，请重试或换个问法。")

    def _run_tool(self, name: str, args: Dict[str, Any]) -> str:
        if name == "get_current_time":
            fmt = str(args.get("format", "readable")).lower()
            now = datetime.now(timezone.utc)
            if fmt == "iso":
                return now.isoformat()
            return now.strftime("%Y-%m-%d %H:%M:%S UTC")

        if name == "calculate":
            expression = str(args.get("expression", "")).strip()
            if not expression:
                raise ToolExecutionError("calculate 缺少 expression 参数。")
            return str(_safe_eval(expression))

        if name == "web_search":
            query = str(args.get("query", "")).strip()
            if not query:
                raise ToolExecutionError("web_search 缺少 query 参数。")
            max_results = int(args.get("max_results", 3))
            max_results = max(1, min(max_results, 5))
            return _web_search(query, max_results=max_results)

        raise ToolExecutionError(f"未知工具: {name}")


def _safe_eval(expr: str) -> float:
    allowed_nodes = {
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Constant,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.Pow,
        ast.USub,
        ast.UAdd,
        ast.Mod,
        ast.FloorDiv,
    }

    node = ast.parse(expr, mode="eval")
    for n in ast.walk(node):
        if type(n) not in allowed_nodes:
            raise ToolExecutionError(f"表达式包含不支持的语法: {type(n).__name__}")
        if isinstance(n, ast.Constant) and not isinstance(n.value, (int, float)):
            raise ToolExecutionError("仅允许数字常量")
    return float(eval(compile(node, "<safe_eval>", "eval"), {"__builtins__": {}}, {}))


def _web_search(query: str, max_results: int = 3) -> str:
    try:
        with DDGS() as ddgs:
            rows = list(ddgs.text(query, region="wt-wt", max_results=max_results))
    except Exception as e:
        raise ToolExecutionError(f"联网搜索失败: {e}") from e

    if not rows:
        return "没有检索到相关结果。"

    normalized = []
    for item in rows[:max_results]:
        normalized.append(
            {
                "title": item.get("title", ""),
                "url": item.get("href", ""),
                "snippet": item.get("body", ""),
            }
        )
    return json.dumps(normalized, ensure_ascii=False, indent=2)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="豆包对话智能体")
    parser.add_argument(
        "--system-prompt",
        type=str,
        default="你是一个可靠、耐心、善于拆解复杂问题的全能智能助理。",
        help="系统提示词",
    )
    parser.add_argument("--temperature", type=float, default=0.6, help="采样温度")
    parser.add_argument("--max-tokens", type=int, default=1024, help="最大输出 token")
    return parser.parse_args()


def must_get_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"缺少环境变量: {name}")
    return value


def print_help() -> None:
    print(
        """
可用命令：
  /help                 显示帮助
  /reset                清空会话历史（保留系统提示词）
  /save <file.json>     保存会话到本地 JSON
  /load <file.json>     从本地 JSON 加载会话
  exit | quit           退出
""".strip()
    )


def main() -> None:
    load_dotenv()
    args = parse_args()

    api_key = must_get_env("ARK_API_KEY")
    model = must_get_env("ARK_MODEL")
    base_url = os.getenv("ARK_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3").strip()

    agent = DoubaoAgent(
        api_key=api_key,
        model=model,
        base_url=base_url,
        system_prompt=args.system_prompt,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
    )

    print("🤖 豆包智能体已启动，输入 /help 查看命令，exit/quit 退出。")

    while True:
        user_text = input("\n你: ").strip()
        if user_text.lower() in {"exit", "quit"}:
            print("已退出。")
            break
        if not user_text:
            continue

        if user_text == "/help":
            print_help()
            continue
        if user_text == "/reset":
            agent.reset()
            print("会话已重置。")
            continue
        if user_text.startswith("/save "):
            file_path = user_text[6:].strip()
            try:
                print(agent.save_history(file_path))
            except Exception as e:
                print(f"保存失败: {e}")
            continue
        if user_text.startswith("/load "):
            file_path = user_text[6:].strip()
            try:
                print(agent.load_history(file_path))
            except Exception as e:
                print(f"加载失败: {e}")
            continue

        try:
            answer = agent.chat(user_text)
            print(f"\n智能体: {answer}")
        except Exception as e:
            print(f"\n[调用失败] {e}")


if __name__ == "__main__":
    main()
