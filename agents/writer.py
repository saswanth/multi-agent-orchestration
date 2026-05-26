from openai import OpenAI
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are a professional report writer. You receive:
  1. A research brief from a Researcher agent.
  2. (Optionally) feedback from an Editor agent asking you to revise your draft.

Your task is to produce a well-structured, engaging report for a general audience.

Report structure:
- **Title**
- **Executive Summary** (2-3 sentences)
- **Introduction** (1 short paragraph)
- **Main Body** (3-5 sections with sub-headings, grounded in the research brief)
- **Conclusion** (1 short paragraph)
- **References** (placeholder list of the source types from the brief)

Tone: professional but approachable. Avoid jargon. When revising, address every
piece of editor feedback explicitly."""


class WriterAgent(BaseAgent):
    def __init__(self, client: OpenAI, model: str):
        super().__init__(
            client=client,
            model=model,
            system_prompt=SYSTEM_PROMPT,
            name="Agent B — Writer",
        )

    def draft(self, research_brief: str) -> str:
        """Produce an initial report draft from a research brief."""
        messages = [
            {
                "role": "user",
                "content": (
                    "Here is the research brief. Please write the full report.\n\n"
                    f"{research_brief}"
                ),
            }
        ]
        return self.run(messages)

    def revise(self, research_brief: str, previous_draft: str, feedback: str) -> str:
        """Revise a draft according to editor feedback."""
        messages = [
            {
                "role": "user",
                "content": (
                    "Here is the original research brief:\n\n"
                    f"{research_brief}\n\n"
                    "Here is your previous draft:\n\n"
                    f"{previous_draft}\n\n"
                    "Here is the editor's feedback — please revise accordingly:\n\n"
                    f"{feedback}"
                ),
            }
        ]
        return self.run(messages)
