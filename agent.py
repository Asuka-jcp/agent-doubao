import argparse
import os
from typing import List, Dict

from dotenv import load_dotenv
from openai import OpenAI


class DoubaoAgent:
    """一个简单的豆包对话智能体（多轮记忆）。"""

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
        self.messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

    def chat(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

        answer = resp.choices[0].message.content or ""
        self.messages.append({"role": "assistant", "content": answer})
        return answer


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

    print("🤖 豆包智能体已启动，输入 exit/quit 退出。")

    while True:
        user_text = input("\n你: ").strip()
        if user_text.lower() in {"exit", "quit"}:
            print("已退出。")
            break
        if not user_text:
            continue

        try:
            answer = agent.chat(user_text)
            print(f"\n智能体: {answer}")
        except Exception as e:
            print(f"\n[调用失败] {e}")


if __name__ == "__main__":
    main()
