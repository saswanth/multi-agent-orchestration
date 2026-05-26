"""
Gradio UI for Multi-Agent Orchestration
- Tab 1: Live pipeline runner with animated workflow diagram
- Tab 2: Code Q&A chatbot backed by LangSmith-traced agent
"""

from __future__ import annotations
import os
from dotenv import load_dotenv
import gradio as gr
from openai import OpenAI

from agents.researcher import ResearcherAgent
from agents.writer import WriterAgent
from agents.editor import EditorAgent
from code_agent.code_qa_agent import CodeQAAgent

load_dotenv()

# ── Helpers ────────────────────────────────────────────────────────────────────

SARVAM_BASE_URL = "https://api.sarvam.ai/v1"

def _get_clients():
    api_key = os.getenv("SARVAM_API_KEY", "")
    model   = os.getenv("SARVAM_MODEL", "sarvam-m")
    return api_key, model


def _langsmith_project_url() -> str:
    project = os.getenv("LANGCHAIN_PROJECT", "multi-agent-orchestration")
    return f"https://smith.langchain.com/o/0/projects?search={project}"


# ── Pipeline HTML builder ──────────────────────────────────────────────────────

def build_pipeline_html(
    researcher: str = "idle",   # idle | active | done
    writer: str     = "idle",
    editor: str     = "idle",
    revision: int   = 0,
    score: int      = 0,
    feedback_loop: bool = False,
    approved: bool  = False,
) -> str:
    """Return the HTML block that visualises the current pipeline state."""

    STYLES = {
        "idle":   ("border:2px solid #334155;background:#1e293b;color:#64748b;",  "⬜"),
        "active": ("border:2px solid #3b82f6;background:#1d3a6e;color:#93c5fd;"
                   "box-shadow:0 0 18px #3b82f6aa;", "🔵"),
        "done":   ("border:2px solid #22c55e;background:#052e16;color:#86efac;",  "✅"),
    }

    def card(label: str, icon: str, role: str, state: str) -> str:
        style, badge = STYLES.get(state, STYLES["idle"])
        pulse = "animation:pulse 1.2s infinite;" if state == "active" else ""
        return f"""
        <div style="width:140px;text-align:center;padding:18px 10px;border-radius:12px;
                    transition:all .4s;{style}{pulse}">
          <div style="font-size:30px;margin-bottom:6px">{icon}</div>
          <div style="font-weight:700;font-size:13px;letter-spacing:.5px">{label}</div>
          <div style="font-size:11px;opacity:.75;margin-top:3px">{role}</div>
          <div style="margin-top:10px;font-size:18px">{badge}</div>
        </div>"""

    def arrow(active: bool = False, label: str = "") -> str:
        color = "#3b82f6" if active else "#334155"
        lbl   = f'<div style="font-size:10px;color:#f59e0b;margin-top:4px">{label}</div>' if label else ""
        return f"""
        <div style="display:flex;flex-direction:column;align-items:center;padding:0 6px">
          <div style="font-size:26px;color:{color}">→</div>
          {lbl}
        </div>"""

    feedback_html = ""
    if feedback_loop:
        feedback_html = """
        <div style="width:100%;text-align:center;margin-top:10px;
                    color:#f59e0b;font-size:12px;letter-spacing:.5px">
          ↩ Editor rejected — feedback sent back to Writer
          (revision {rev})
        </div>""".replace("{rev}", str(revision))

    score_html = ""
    if score:
        color = "#22c55e" if approved else "#f59e0b"
        score_html = f'<div style="margin-top:8px;font-size:12px;color:{color}">Score: {score}/10</div>'

    approved_html = ""
    if approved:
        approved_html = """
        <div style="width:100%;text-align:center;margin-top:14px;
                    font-size:14px;font-weight:700;color:#22c55e;letter-spacing:1px">
          ✅ REPORT APPROVED
        </div>"""

    return f"""
    <style>
      @keyframes pulse {{
        0%,100% {{ opacity:1; }}
        50%      {{ opacity:.55; }}
      }}
    </style>
    <div style="background:#0f172a;border-radius:14px;padding:28px 20px;
                display:flex;flex-direction:column;align-items:center">
      <div style="font-size:13px;color:#475569;letter-spacing:1.5px;
                  margin-bottom:22px;text-transform:uppercase">Pipeline Status</div>
      <div style="display:flex;align-items:center">
        {card("Agent A", "🔍", "Researcher", researcher)}
        {arrow(researcher == "done")}
        {card("Agent B", "✍️", "Writer", writer)}
        {arrow(writer == "done")}
        {card("Agent C", "✅", "Editor", editor)}
      </div>
      {feedback_html}
      {score_html}
      {approved_html}
    </div>"""


IDLE_HTML = build_pipeline_html()


# ── Pipeline runner (generator → Gradio streaming) ─────────────────────────────

def run_pipeline(topic: str, max_revisions: int):
    api_key, model = _get_clients()
    if not api_key:
        yield (
            IDLE_HTML,
            "⚠️ SARVAM_API_KEY not set — check your .env file.",
            "", "", "", "",
        )
        return

    client = OpenAI(api_key=api_key, base_url=SARVAM_BASE_URL)
    researcher = ResearcherAgent(client, model)
    writer     = WriterAgent(client, model)
    editor     = EditorAgent(client, model)

    # ── Step 1: Research ────────────────────────────────────────────
    yield (
        build_pipeline_html(researcher="active"),
        "🔍 Researcher is gathering data…",
        "", "", "", "",
    )
    research_brief = researcher.research(topic)
    yield (
        build_pipeline_html(researcher="done"),
        "✅ Research complete.",
        research_brief, "", "", "",
    )

    # ── Step 2: Initial draft ───────────────────────────────────────
    yield (
        build_pipeline_html(researcher="done", writer="active"),
        "✍️ Writer is drafting the report…",
        research_brief, "", "", "",
    )
    draft = writer.draft(research_brief)
    yield (
        build_pipeline_html(researcher="done", writer="done"),
        "✅ Initial draft ready.",
        research_brief, draft, "", "",
    )

    # ── Step 3: Edit → revise loop ──────────────────────────────────
    revision = 0
    while revision < int(max_revisions):
        yield (
            build_pipeline_html(researcher="done", writer="done", editor="active",
                                revision=revision),
            f"🔎 Editor is reviewing (round {revision + 1})…",
            research_brief, draft, "", "",
        )
        review   = editor.review(research_brief, draft)
        score    = review.get("score", 0)
        approved = review.get("approved", False)
        feedback = review.get("feedback", "")

        if approved:
            yield (
                build_pipeline_html(
                    researcher="done", writer="done", editor="done",
                    score=score, approved=True
                ),
                f"✅ Approved (score {score}/10). Pipeline complete.",
                research_brief, draft,
                f"**Score:** {score}/10\n\n**Verdict:** ✅ Approved",
                draft,
            )
            return

        revision += 1
        if revision >= int(max_revisions):
            yield (
                build_pipeline_html(
                    researcher="done", writer="done", editor="done",
                    score=score, approved=False
                ),
                f"⚠️ Max revisions reached. Accepting last draft (score {score}/10).",
                research_brief, draft,
                f"**Score:** {score}/10\n\n**Verdict:** ⚠️ Max revisions reached\n\n**Feedback:**\n{feedback}",
                draft,
            )
            return

        # Send back to writer
        yield (
            build_pipeline_html(
                researcher="done", writer="active", editor="done",
                score=score, feedback_loop=True, revision=revision
            ),
            f"↩ Score {score}/10 — sending feedback to Writer (revision {revision})…",
            research_brief, draft,
            f"**Score:** {score}/10\n\n**Feedback:**\n{feedback}",
            "",
        )
        draft = writer.revise(research_brief, draft, feedback)
        yield (
            build_pipeline_html(
                researcher="done", writer="done", editor="idle",
                revision=revision, feedback_loop=False
            ),
            f"✅ Revision {revision} complete.",
            research_brief, draft,
            f"**Score:** {score}/10\n\n**Feedback:**\n{feedback}",
            "",
        )


# ── Code QA (per-session singleton) ───────────────────────────────────────────

_qa_agent: CodeQAAgent | None = None

def _get_qa_agent() -> CodeQAAgent | None:
    global _qa_agent
    if _qa_agent is None:
        api_key, model = _get_clients()
        if api_key:
            _qa_agent = CodeQAAgent(api_key=api_key, model=model)
    return _qa_agent


def chat_with_codebase(user_message: str, history: list):
    agent = _get_qa_agent()
    if agent is None:
        history = history + [(user_message, "⚠️ SARVAM_API_KEY not configured.")]
        return history, ""
    updated_history, _ = agent.chat(user_message, history)
    return updated_history, ""


def reset_chat():
    agent = _get_qa_agent()
    if agent:
        agent.reset()
    return [], ""


# ── Gradio layout ──────────────────────────────────────────────────────────────

CSS = """
body { font-family: 'Inter', sans-serif; }
#title-bar { text-align:center; padding:8px 0 0; }
#title-bar h1 { font-size:1.7rem; font-weight:800; margin:0;
                background:linear-gradient(90deg,#3b82f6,#8b5cf6);
                -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
#title-bar p  { color:#64748b; font-size:.9rem; margin:4px 0 0; }
.pipeline-box { border-radius:14px !important; overflow:hidden; }
footer { display:none !important; }
"""

SUGGESTED_QUESTIONS = [
    "What does the Task model look like?",
    "How does TaskService handle permission checks?",
    "Explain the paginate() utility function.",
    "What validations does UserService.create_user() perform?",
    "How is project completion rate calculated?",
    "What are the possible TaskStatus values?",
]

with gr.Blocks(title="Multi-Agent Orchestration") as demo:

    # ── Header ──────────────────────────────────────────────────────
    with gr.Row(elem_id="title-bar"):
        gr.HTML("""
        <div id="title-bar">
          <h1>Multi-Agent Orchestration</h1>
          <p>Researcher → Writer → Editor pipeline · LangSmith tracing · Code Q&amp;A</p>
        </div>
        """)

    with gr.Tabs():

        # ── Tab 1: Workflow ──────────────────────────────────────────
        with gr.TabItem("🔄  Workflow"):
            with gr.Row():
                with gr.Column(scale=2):
                    topic_box = gr.Textbox(
                        label="Research Topic",
                        placeholder="e.g. The impact of AI on the future of work",
                        lines=1,
                    )
                with gr.Column(scale=1):
                    max_rev_slider = gr.Slider(
                        minimum=1, maximum=5, value=3, step=1,
                        label="Max Revisions",
                    )

            run_btn = gr.Button("▶  Run Pipeline", variant="primary", size="lg")

            pipeline_html = gr.HTML(value=IDLE_HTML, elem_classes=["pipeline-box"])
            status_md     = gr.Markdown("_Pipeline idle — enter a topic and click Run._")

            with gr.Accordion("📝 Agent Outputs", open=False):
                with gr.Row():
                    researcher_box = gr.Textbox(
                        label="Agent A — Research Brief",
                        lines=10, interactive=False,
                    )
                    writer_box = gr.Textbox(
                        label="Agent B — Draft Report",
                        lines=10, interactive=False,
                    )
                editor_json = gr.Markdown(label="Agent C — Editor Review")

            with gr.Accordion("📄 Final Report", open=True):
                final_report_box = gr.Textbox(lines=20, interactive=False, show_label=False)

            ls_url = _langsmith_project_url()
            gr.HTML(f"""
            <div style="text-align:center;margin-top:10px;font-size:12px;color:#64748b">
              🔭 Traces visible in
              <a href="{ls_url}" target="_blank"
                 style="color:#3b82f6;text-decoration:none">LangSmith ↗</a>
              (requires LANGCHAIN_API_KEY in .env)
            </div>""")

            run_btn.click(
                fn=run_pipeline,
                inputs=[topic_box, max_rev_slider],
                outputs=[pipeline_html, status_md,
                         researcher_box, writer_box,
                         editor_json, final_report_box],
            )

        # ── Tab 2: Code Q&A ─────────────────────────────────────────
        with gr.TabItem("💬  Code Q&A"):
            gr.Markdown(
                "### Ask anything about the **TaskFlow** dummy codebase\n"
                "The agent has read all source files and answers with code references. "
                "Every call is traced in LangSmith."
            )

            chatbot = gr.Chatbot(height=460)

            with gr.Row():
                msg_box = gr.Textbox(
                    placeholder="e.g. How does TaskService.create_task() validate inputs?",
                    show_label=False, scale=5,
                )
                send_btn  = gr.Button("Send",  variant="primary", scale=1)
                clear_btn = gr.Button("Clear", variant="secondary", scale=1)

            gr.Markdown("**Suggested questions:**")
            with gr.Row():
                for q in SUGGESTED_QUESTIONS[:3]:
                    gr.Button(q, size="sm").click(
                        fn=lambda question=q: question,
                        outputs=msg_box,
                    )
            with gr.Row():
                for q in SUGGESTED_QUESTIONS[3:]:
                    gr.Button(q, size="sm").click(
                        fn=lambda question=q: question,
                        outputs=msg_box,
                    )

            send_btn.click(
                fn=chat_with_codebase,
                inputs=[msg_box, chatbot],
                outputs=[chatbot, msg_box],
            )
            msg_box.submit(
                fn=chat_with_codebase,
                inputs=[msg_box, chatbot],
                outputs=[chatbot, msg_box],
            )
            clear_btn.click(fn=reset_chat, outputs=[chatbot, msg_box])


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, show_error=True,
                 css=CSS, theme=gr.themes.Soft())
