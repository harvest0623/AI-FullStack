# -*- coding: utf-8 -*-
"""
03_chat_memory.py - 对话记忆管理 (ChatMemoryBuffer)

用途：展示对话记忆的配置与管理细节。包括：
    - ChatMemoryBuffer 创建与 token_limit 控制
    - 读取 chat_history / 追加自定义历史
    - reset() 清空对话
    - 自定义历史消息（用于会话恢复 / 多用户隔离）
    - 记忆持久化到 JSON（模拟跨重启恢复）

运行：python 03_chat_memory.py
"""
import json
import os

from dotenv import load_dotenv

load_dotenv()

from llama_index.core import Settings
from llama_index.core.llms import ChatMessage, MessageRole
from llama_index.core.memory import ChatMemoryBuffer
from llama_index.llms.openai import OpenAI

Settings.llm = OpenAI(model="gpt-4o-mini", temperature=0.1)


class ChatMemoryDemo:
    """对话记忆管理演示。"""

    def demo_token_limit(self) -> None:
        """演示 token_limit 对记忆的控制。"""
        memory = ChatMemoryBuffer.from_defaults(token_limit=200)  # 很小的上限
        print(
            f"初始化 token_limit={memory.token_limit}, "
            f"当前 token 数≈{memory.token_count} 条数={len(memory.get_all())}"
        )

    def demo_reset(self) -> None:
        """演示 reset() 清空。"""
        memory = ChatMemoryBuffer.from_defaults()
        from llama_index.core.chat_engine import SimpleChatEngine

        engine = SimpleChatEngine.from_defaults(memory=memory, llm=Settings.llm)
        engine.chat("你好，我叫小明")
        print(f"对话后 chat_history 条数 = {len(engine.chat_history)}")
        engine.reset()
        print(f"reset() 后 chat_history 条数 = {len(engine.chat_history)}")

    def demo_custom_history(self) -> None:
        """演示自定义历史消息（会话恢复）。"""
        history = [
            ChatMessage(role=MessageRole.USER, content="DataIQ 是什么？"),
            ChatMessage(
                role=MessageRole.ASSISTANT,
                content="DataIQ 是企业知识库问答系统。",
            ),
        ]
        memory = ChatMemoryBuffer.from_defaults(
            token_limit=4000, chat_history=history
        )
        print(f"自定义历史共 {len(memory.get_all())} 条：")
        for m in memory.get_all():
            print(f"  [{m.role.value}] {m.content}")

    def demo_persist(self) -> None:
        """演示记忆持久化：转为 JSON 保存，再载入恢复。"""
        history = [
            ChatMessage(role=MessageRole.USER, content="退款政策是什么？"),
            ChatMessage(
                role=MessageRole.ASSISTANT,
                content="订单付款后 7 天内可无理由申请退款。",
            ),
        ]
        path = "chat_history_dump.json"
        # 导出（ChatMessage 转 dict 便于 JSON 序列化）
        payload = [
            {"role": m.role.value, "content": m.content} for m in history
        ]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        # 载入恢复
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        restored = [
            ChatMessage(role=MessageRole(msg["role"]), content=msg["content"])
            for msg in loaded
        ]
        memory = ChatMemoryBuffer.from_defaults(chat_history=restored)
        print(f"持久化后恢复 {len(memory.get_all())} 条历史，首条："
              f"{memory.get_all()[0].content}")
        os.remove(path)  # 清理临时文件

    def run(self) -> None:
        self.demo_token_limit()
        print("-" * 60)
        self.demo_reset()
        print("-" * 60)
        self.demo_custom_history()
        print("-" * 60)
        self.demo_persist()


if __name__ == "__main__":
    ChatMemoryDemo().run()