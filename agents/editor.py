from __future__ import annotations
import json
import re
from openai import OpenAI
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are a strict but fair editor. You receive a report draft and
the research brief it was based on.

Evaluate the draft against these criteria:
  1. Accuracy — does it reflect the research brief faithfully?
  2. Completeness — are all key themes and facts covered?
  3. Clarity — is the language clear and the structure logical?
  4. Tone — is it professional yet approachable?
  5. Length — is it appropriately detailed (not too short, not padded)?

You MUST respond with a valid JSON object and nothing else. No markdown fences.
Schema:
{
  "approved": true | false,
  "score": <integer 1-10>,
  "feedback": "<detailed feedback string — required if approved is false, empty string if true>"
}

If the score is 8 or above, set approved to true.
If the score is below 8, set approved to false and provide specific, actionable
feedback in the "feedback" field so the writer can improve the draft."""


class EditorAgent(BaseAgent):
    def __init__(self, client: OpenAI, model: str):
        super().__init__(
            client=client,
            model=model,
            system_prompt=SYSTEM_PROMPT,
            name="Agent C — Editor",
        )

    def review(self, research_brief: str, draft: str) -> dict:
        """
        Review a draft and return a dict with keys:
          approved (bool), score (int), feedback (str)
        """
        messages = [
            {
                "role": "user",
                "content": (
                    "Research brief:\n\n"
                    f"{research_brief}\n\n"
                    "Report draft to review:\n\n"
                    f"{draft}"
                ),
            }
        ]
        raw = self.run(messages)

        # Strip accidental markdown fences if the model adds them
        raw = re.sub(r"^```[a-z]*\n?", "", raw.strip(), flags=re.IGNORECASE)
        raw = re.sub(r"\n?```$", "", raw.strip())

        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            # Fallback: treat as not approved with the raw text as feedback
            result = {"approved": False, "score": 0, "feedback": raw}

        return result
