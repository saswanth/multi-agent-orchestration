# Multi-Agent Orchestration

A Python implementation of a multi-agent pipeline where three specialized AI agents collaborate to research a topic, draft a report, and iteratively refine it until it meets quality standards — powered by **Sarvam AI** and fully observable via **LangSmith**. Includes a **Gradio UI** with an animated pipeline view and a **Code Q&A chatbot** backed by a dummy codebase.

## Workflow

```
User provides a topic
        │
        ▼
┌───────────────────┐
│  Agent A          │  Researches the topic and produces a
│  Researcher       │  structured brief (key facts, stats,
│                   │  themes, source suggestions).
└────────┬──────────┘
         │  research brief
         ▼
┌───────────────────┐
│  Agent B          │  Drafts a full report from the
│  Writer           │  research brief (title, summary,
│                   │  body sections, conclusion).
└────────┬──────────┘
         │  draft
         ▼
┌───────────────────┐
│  Agent C          │  Reviews the draft against 5 criteria.
│  Editor           │  Returns a score (1–10) + feedback.
└────────┬──────────┘
         │
    approved?
    (score ≥ 8)
    ┌──No──┐
    │      │  feedback sent back to Writer
    │      ▼
    │  ┌───────────────────┐
    │  │  Agent B          │  Revises the draft addressing
    │  │  Writer (revise)  │  every piece of feedback.
    │  └────────┬──────────┘
    │           │
    └───────────┘ (loop, max 3 revisions)
         │
        Yes
         ▼
   Final Report printed
```

## Project Structure

```
multi agent orchestration/
├── agents/
│   ├── __init__.py
│   ├── base_agent.py       # Shared Sarvam AI client wrapper (LangSmith traced)
│   ├── researcher.py       # Agent A — Researcher
│   ├── writer.py           # Agent B — Writer
│   └── editor.py           # Agent C — Editor (returns JSON verdict)
├── code_agent/
│   └── code_qa_agent.py    # Code Q&A agent for the TaskFlow dummy codebase
├── dummy_codebase/
│   ├── config.py           # App configuration dataclasses
│   ├── models.py           # Domain models (User, Task, Project, etc.)
│   ├── services.py         # Business logic / service layer
│   ├── utils.py            # Utility helpers
│   └── main.py             # Sample usage demo
├── orchestrator.py         # Pipeline coordinator & loop-back logic
├── app.py                  # Gradio UI (pipeline view + Code Q&A tab)
├── main.py                 # CLI entry point
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `SARVAM_API_KEY` | *(required)* | Your Sarvam AI API key (`sk_…`) |
| `SARVAM_MODEL` | `sarvam-m` | Sarvam model to use (`sarvam-m`, `sarvam-30b`, `sarvam-105b`) |
| `OPENAI_API_KEY` | *(same as SARVAM_API_KEY)* | Set to the same Sarvam key so LangSmith's `wrap_openai` routes correctly |
| `OPENAI_BASE_URL` | `https://api.sarvam.ai/v1` | Sarvam's OpenAI-compatible endpoint |
| `MAX_REVISIONS` | `3` | Maximum Writer→Editor loops before accepting |
| `LANGCHAIN_TRACING_V2` | `true` | Enable LangSmith tracing |
| `LANGCHAIN_API_KEY` | *(required)* | Your LangSmith API key |
| `LANGCHAIN_PROJECT` | `multi-agent-orchestration` | LangSmith project name |

> **Note:** Sarvam AI exposes an OpenAI-compatible chat completions API at `https://api.sarvam.ai/v1`. The existing `openai` Python SDK is used with a custom `base_url` — no Sarvam-specific SDK required.

### 3. Run the Gradio UI

```bash
python app.py
```

Open **http://localhost:7860** in your browser.

### 4. Run from CLI (optional)

```bash
# Default topic
python main.py

# Custom topic
python main.py The future of renewable energy in Southeast Asia
```

## How It Works

### Agent A — Researcher
Receives the topic and returns a structured research brief containing key facts, statistics, recurring themes, and source-type suggestions. Outputs bullet points only — no prose — to keep the signal-to-noise ratio high for downstream agents.

### Agent B — Writer
Turns the research brief into a well-structured report with a title, executive summary, introduction, body sections, conclusion, and placeholder references. On revision rounds it receives the previous draft alongside the editor's specific feedback.

### Agent C — Editor
Scores the draft on five criteria: **Accuracy**, **Completeness**, **Clarity**, **Tone**, and **Length**. Returns a strict JSON object:

```json
{
  "approved": false,
  "score": 6,
  "feedback": "The introduction lacks context. Section 2 does not reference the statistics from the brief..."
}
```

A score of **8 or above** approves the report. Below 8, the orchestrator sends the feedback back to the Writer for a revision.

### Orchestrator
Drives the pipeline and enforces the revision cap (`MAX_REVISIONS`). If the editor never reaches a score of 8 within the allowed rounds, the last draft is accepted automatically.

## Example Output (truncated)

```
============================================================
  MULTI-AGENT ORCHESTRATION
  Topic: The impact of AI on the future of work
============================================================

>>> STEP 1: Research
[Agent A — Researcher]
------------------------------------------------------------
**Key Facts**
- 85 million jobs may be displaced by automation by 2025 (WEF)
...

>>> STEP 2: Initial Draft
[Agent B — Writer]
------------------------------------------------------------
# The Impact of Artificial Intelligence on the Future of Work
...

>>> STEP 3 (revision 1): Editor Review
[Agent C — Editor]
------------------------------------------------------------
{"approved": true, "score": 9, "feedback": ""}

[Orchestrator] Editor score: 9/10 | Approved: True
[Orchestrator] Report approved. Pipeline complete.
```
