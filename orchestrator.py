from __future__ import annotations
from openai import OpenAI
from langsmith import traceable

from agents.researcher import ResearcherAgent
from agents.writer import WriterAgent
from agents.editor import EditorAgent


class Orchestrator:
    """
    Coordinates the three-agent pipeline:

        Researcher → Writer → Editor
                                 ↓ (not approved)
                              Writer  ← feedback
                                 ↓ (approved)
                            Final report
    """

    def __init__(self, api_key: str, model: str, max_revisions: int = 3):
        client = OpenAI(api_key=api_key, base_url="https://api.sarvam.ai/v1")
        self.researcher = ResearcherAgent(client, model)
        self.writer = WriterAgent(client, model)
        self.editor = EditorAgent(client, model)
        self.max_revisions = max_revisions

    @traceable(name="multi_agent_pipeline", run_type="chain")
    def run(self, topic: str) -> str:
        """
        Execute the full pipeline for a given topic and return the final report.
        """
        print("=" * 60)
        print(f"  MULTI-AGENT ORCHESTRATION")
        print(f"  Topic: {topic}")
        print("=" * 60)

        # ── Step 1: Research ──────────────────────────────────────────
        print("\n>>> STEP 1: Research")
        research_brief = self.researcher.research(topic)

        # ── Step 2: Initial draft ─────────────────────────────────────
        print("\n>>> STEP 2: Initial Draft")
        draft = self.writer.draft(research_brief)

        # ── Step 3: Edit → revise loop ────────────────────────────────
        revision = 0
        while revision < self.max_revisions:
            print(f"\n>>> STEP 3 (revision {revision + 1}): Editor Review")
            review = self.editor.review(research_brief, draft)

            score = review.get("score", 0)
            approved = review.get("approved", False)
            feedback = review.get("feedback", "")

            print(
                f"\n[Orchestrator] Editor score: {score}/10 | "
                f"Approved: {approved}"
            )

            if approved:
                print("\n[Orchestrator] Report approved. Pipeline complete.")
                break

            revision += 1
            if revision >= self.max_revisions:
                print(
                    f"\n[Orchestrator] Max revisions ({self.max_revisions}) reached. "
                    "Accepting last draft."
                )
                break

            print(f"\n>>> STEP 4 (revision {revision}): Writer Revises")
            draft = self.writer.revise(research_brief, draft, feedback)

        print("\n" + "=" * 60)
        print("  FINAL REPORT")
        print("=" * 60)
        print(draft)
        return draft
