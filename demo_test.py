"""Opt-in integration test and screen recording of the local application.

Run after building the UI and installing the three samples. Only sample rows
are copied into a separate test database. No browser profile is reused.
"""

import json
import os
import subprocess
import sys
import time
import wave
from urllib.error import URLError
from urllib.request import urlopen

import pytest

import library


@pytest.mark.skipif(
    not os.getenv("MARGINALIA_DEMO"), reason="Requires real models, samples and a browser"
)
def test_reading_session(tmp_path):
    from playwright.sync_api import expect, sync_playwright

    output = library.HOME / "recording"
    output.mkdir(exist_ok=True, parents=True)
    test_db = tmp_path / "library.sqlite3"
    with library.connect() as db:
        db.execute("ATTACH DATABASE ? AS demo", (str(test_db),))
        for table in ("books", "chunks"):
            schema = db.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()[0]
            db.execute(schema.replace("CREATE TABLE ", "CREATE TABLE demo.", 1))
        db.execute("INSERT INTO demo.books SELECT * FROM main.books WHERE sample IN (11,55,120)")
        db.execute("""INSERT INTO demo.chunks SELECT * FROM main.chunks
                    WHERE book IN (SELECT id FROM demo.books) ORDER BY rowid""")
        db.execute(
            "UPDATE demo.books SET progress=CASE sample WHEN 11 THEN 2 WHEN 55 THEN 10 ELSE 15 END"
        )
        assert db.execute("SELECT count(*) FROM demo.books").fetchone()[0] == 3
        db.commit()
    env = {**os.environ, "MARGINALIA_DATA": str(tmp_path)}
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app:app",
            "--port",
            "18766",
            "--host",
            "127.0.0.1",
            "--log-level",
            "warning",
        ],
        env=env,
    )
    address = "http://127.0.0.1:18766"
    try:
        for _ in range(50):
            try:
                with urlopen(address, timeout=1) as response:
                    assert response.status == 200
                break
            except URLError:
                if server.poll() is not None:
                    pytest.fail("Demo server exited")
                time.sleep(0.25)
        with sync_playwright() as api:
            browser = api.chromium.launch(channel="chrome", headless=True)
            size = {"width": 1440, "height": 900}
            context = browser.new_context(
                viewport=size, record_video_dir=output, record_video_size=size
            )
            page = context.new_page()
            start = time.monotonic()
            page.set_default_timeout(30000)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            events = []

            def cue(i):
                path = library.HOME / f"voice{i}.wav"
                if path.exists() and os.getenv("MARGINALIA_DEMO") == "record":
                    if events:
                        until = events[-1][0] + events[-1][1] + 0.35
                        time.sleep(max(0, until - (time.monotonic() - start)))
                    with wave.open(str(path), "rb") as w:
                        events.append((time.monotonic() - start, w.getnframes() / w.getframerate()))
                    (output / "cues.json").write_text(json.dumps(events))
                print(i, round(time.monotonic() - start, 2), flush=True)

            def snap(name):
                page.screenshot(path=output / (name + ".jpg"), quality=95)

            def button(name):
                return page.get_by_role("button", name=name, exact=True)

            page.goto(address, wait_until="networkidle")
            expect(page.get_by_role("article")).to_have_count(3)
            cue(0)
            snap("library")
            cue(1)
            button("Open Alice's Adventures in Wonderland").click()
            expect(page.get_by_text("Through chapter 2", exact=True)).to_be_visible()
            box = page.get_by_role("textbox", name="Ask about this book")
            cue(2)
            button("What did the frightened Rabbit leave behind as he ran away?").click()
            button("Send question").click()
            link = button("Chapter 2 · Open passage")
            expect(link).to_be_visible(timeout=120000)
            expect(page.locator("blockquote")).to_contain_text("gloves")
            cue(3)
            snap("assistant")
            cue(4)
            link.click()
            expect(page.locator("mark")).to_contain_text("fan")
            snap("evidence")
            cue(5)
            button("Close").click()
            box.fill("Which part of the Cheshire Cat stayed visible the longest?")
            button("Send question").click()
            expect(page.get_by_text("I couldn’t verify", exact=False)).to_be_visible(timeout=120000)
            cue(6)
            snap("refusal")
            cue(7)
            page.get_by_role("link", name="Evaluation").click()
            expect(page.get_by_text("+233.3% relative")).to_be_visible()
            expect(page.locator(".recharts-surface").first).to_be_visible()
            snap("evaluation")
            cue(8)
            expect(page.get_by_text("+45.0 to +71.7 pp")).to_be_visible()
            cue(9)
            search = page.get_by_label("Find question")
            search.fill("A04")
            page.locator(".case button.case-row").click()
            expect(page.get_by_text("No passages", exact=True)).to_be_visible()
            page.locator(".rankings").scroll_into_view_if_needed()
            snap("rankings")
            cue(10)
            search.fill("")
            experiment = page.get_by_label("Experiment", exact=True)
            experiment.select_option("main")
            expect(page.locator(".controls").get_by_text("57/60")).to_be_visible()
            page.locator(".controls").scroll_into_view_if_needed()
            page.wait_for_timeout(400)
            snap("controls")
            cue(11)
            experiment.select_option("delayed")
            expect(page.locator(".controls").get_by_text("40/48")).to_be_visible()
            page.locator(".controls").scroll_into_view_if_needed()
            page.wait_for_timeout(400)
            snap("delayed")
            cue(12)
            page.get_by_role("link", name="Research Report").click()
            button("10. Statistical Validation").click()
            expect(
                page.get_by_text("10. Statistical Validation", exact=True).last
            ).to_be_in_viewport()
            snap("report")
            cue(13)
            button("11. Error Analysis").click()
            page.locator("#section-10 table").first.scroll_into_view_if_needed()
            expect(page.get_by_text("7/8", exact=True).first).to_be_visible()
            if events:
                time.sleep(events[-1][1] + 0.9)
            assert not errors
            context.close()
            video = page.video.path()
            (output / "video.json").write_text(json.dumps(video.name))
            mobile = browser.new_page(viewport={"width": 375, "height": 812})
            mobile.goto(address + "/#report", wait_until="networkidle")
            expect(mobile.locator(".report article h2")).to_have_count(14)
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
            browser.close()
    finally:
        server.terminate()
        server.wait()
