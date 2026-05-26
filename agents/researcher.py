from openai import OpenAI
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are a meticulous research agent. Your job is to gather and
synthesize information about the topic you are given.

Output a structured research brief that includes:
1. **Key Facts** — the most important facts about the topic.
2. **Key Statistics** — relevant numbers, dates, or metrics.
3. **Key Themes** — 3-5 recurring themes or angles worth covering.
4. **Source Suggestions** — types of authoritative sources to cite (you won't
   actually browse the web, but name the categories, e.g. peer-reviewed studies,
   industry reports, government data).

Be thorough. Write in bullet points. Do NOT write prose paragraphs."""


class ResearcherAgent(BaseAgent):
    def __init__(self, client: OpenAI, model: str):
        super().__init__(
            client=client,
            model=model,
            system_prompt=SYSTEM_PROMPT,
            name="Agent A — Researcher",
        )

    def research(self, topic: str) -> str:
        """Return a structured research brief on the given topic."""
        messages = [{"role": "user", "content": f"Research topic: {topic}"}]
        return self.run(messages)
