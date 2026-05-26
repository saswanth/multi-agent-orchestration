from __future__ import annotations
from openai import OpenAI
from langsmith import traceable
from langsmith.wrappers import wrap_openai
from typing import List, Dict


class BaseAgent:
    """Base class shared by every agent in the pipeline."""

    def __init__(self, client: OpenAI, model: str, system_prompt: str, name: str):
        # wrap_openai makes every completion call appear as an LLM run in LangSmith
        self.client = wrap_openai(client)
        self.model = model
        self.system_prompt = system_prompt
        self.name = name

    @traceable(run_type="llm")
    def run(self, messages: List[Dict[str, str]]) -> str:
        """Send a conversation to the LLM and return the assistant reply."""
        full_messages = [{"role": "system", "content": self.system_prompt}] + messages
        response = self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            temperature=0.7,
        )
        reply = response.choices[0].message.content.strip()
        print(f"\n[{self.name}]\n{'-' * 60}\n{reply}\n")
        return reply
