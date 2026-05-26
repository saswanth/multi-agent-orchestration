import asyncio
from playwright.async_api import async_playwright
import os

DEST = r"c:\Users\SASWANTH\multi agent orchestration\test_snapshots"
os.makedirs(DEST, exist_ok=True)

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto("http://localhost:7860", wait_until="networkidle", timeout=15000)

        # 1 - full page: workflow tab idle
        await page.screenshot(path=rf"{DEST}\01_workflow_tab_idle.png", full_page=False)
        print("1 done")

        # 2 - pipeline diagram only
        diagram = page.locator("text=PIPELINE STATUS").locator("..")
        await diagram.screenshot(path=rf"{DEST}\02_pipeline_diagram_idle.png")
        print("2 done")

        # 3 - type topic and click Run, capture researcher active
        await page.fill("input[placeholder*='impact of AI']", "Climate change and renewable energy")
        await page.click("button:has-text('Run Pipeline')")
        await page.wait_for_selector("text=Researcher is gathering", timeout=10000)
        await page.screenshot(path=rf"{DEST}\03_pipeline_researcher_active.png")
        print("3 done")

        # 4 - wait for writer active
        await page.wait_for_selector("text=Writer is drafting", timeout=60000)
        await page.screenshot(path=rf"{DEST}\04_pipeline_writer_active.png")
        print("4 done")

        # 5 - wait for editor reviewing
        await page.wait_for_selector("text=Editor is reviewing", timeout=120000)
        await page.screenshot(path=rf"{DEST}\05_pipeline_editor_reviewing.png")
        print("5 done")

        # 6 - wait for pipeline to finish (button re-enabled)
        await page.wait_for_selector("text=Max revisions reached", timeout=300000)
        await page.screenshot(path=rf"{DEST}\06_pipeline_complete.png")
        # diagram final state
        await diagram.screenshot(path=rf"{DEST}\07_pipeline_diagram_complete.png")
        print("6+7 done")

        # 8 - Code Q&A tab
        await page.click("text=Code Q&A")
        await page.wait_for_timeout(500)
        await page.screenshot(path=rf"{DEST}\08_code_qa_tab.png")
        print("8 done")

        # 9 - type a question and send
        await page.fill("textarea[placeholder*='create_task']", "What does the Task model look like?")
        await page.click("button:has-text('Send')")
        await page.wait_for_timeout(30000)
        await page.screenshot(path=rf"{DEST}\09_code_qa_answer.png")
        print("9 done")

        await browser.close()

asyncio.run(run())
print("All screenshots saved to test_snapshots/")
