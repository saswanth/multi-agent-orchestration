"""
Code Q&A agent backed by OpenAI with full LangSmith tracing.

The agent loads all Python files from dummy_codebase/ at startup,
injects them as context, and answers questions about the code.
LangSmith traces every conversation turn automatically via the
@traceable decorator.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import List, Tuple

from openai import OpenAI
from langsmith import traceable
from langsmith.wrappers import wrap_openai

# ── Codebase loader ────────────────────────────────────────────────────────────

_CODEBASE_DIR = Path(__file__).parent.parent / "dummy_codebase"

_FILE_ORDER = ["config.py", "models.py", "utils.py", "services.py", "main.py"]


def load_codebase() -> str:
    """
    Read all Python files from dummy_codebase/ and return them as a
    single context string, formatted with file headers.
    """
    parts: List[str] = []
    for filename in _FILE_ORDER:
        path = _CODEBASE_DIR / filename
        if path.exists():
            code = path.read_text(encoding="utf-8")
            parts.append(f"### FILE: {filename}\n```python\n{code}\n```")
    return "\n\n".join(parts)


CODEBASE_CONTEXT = load_codebase()

SYSTEM_PROMPT = f"""You are an expert software engineer and code reviewer.
You have been given the full source code of a Python project called **TaskFlow**
— a project management system.

Use the code below as your primary reference to answer questions accurately.
When referencing code, quote the relevant class, method, or line.
If asked to suggest improvements, be concise and explain the reasoning.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TASKFLOW SOURCE CODE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{CODEBASE_CONTEXT}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""


# ── Agent class ────────────────────────────────────────────────────────────────

class CodeQAAgent:
    """
    Stateful code Q&A agent.
    History is kept in memory so follow-up questions work correctly.
    All LLM calls are traced in LangSmith.
    """

    def __init__(self, api_key: str, model: str = "sarvam-m"):
        raw_client = OpenAI(api_key=api_key, base_url="https://api.sarvam.ai/v1")
        # Wrapping the client auto-traces every completion as an LLM run
        self.client = wrap_openai(raw_client)
        self.model = model
        self.history: List[dict] = []

    @traceable(name="code_qa_agent", run_type="chain")
    def ask(self, question: str) -> str:
        """
        Answer a question about the codebase.
        Maintains conversation history for multi-turn Q&A.
        """
        self.history.append({"role": "user", "content": question})

        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.history

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
        )
        answer = response.choices[0].message.content.strip()

        self.history.append({"role": "assistant", "content": answer})
        return answer

    def reset(self) -> None:
        """Clear conversation history."""
        self.history.clear()

    # Gradio-compatible chat method ────────────────────────────────────────────
    def chat(
        self,
        user_message: str,
        history: List[Tuple[str, str]],
    ) -> Tuple[List[Tuple[str, str]], str]:
        """
        Gradio chatbot-compatible method.
        Syncs external Gradio history back into the agent before each call.
        Returns (updated_history, empty_input).
        """
        # Rebuild internal history from Gradio's history list
        self.history = []
        for human, assistant in history:
            self.history.append({"role": "user", "content": human})
            if assistant:
                self.history.append({"role": "assistant", "content": assistant})

        answer = self.ask(user_message)
        history = history + [(user_message, answer)]
        return history, ""
