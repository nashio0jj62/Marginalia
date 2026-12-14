"""Start a local server with an existing Ollama installation on Windows."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit

import uvicorn

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".data" / "models"
if LOCAL.exists():
    os.environ.setdefault("DETECTIVE_OLLAMA_URL", "http://127.0.0.1:11564")

import pilot
from reader import CHAT_MODEL

ADDRESS = "http://127.0.0.1:8765"


def installed():
    try:
        with pilot.http.open(pilot.URL + "/api/tags", timeout=2) as response:
            return {row["name"] for row in json.load(response)["models"]}
    except URLError:
        return None


@contextmanager
def runtime():
    process = None
    models = installed()
    try:
        if models is None:
            env = os.environ.copy()
            env["OLLAMA_HOST"] = urlsplit(pilot.URL).netloc
            exe = shutil.which("ollama")
            if LOCAL.exists():
                env["OLLAMA_MODELS"] = str(LOCAL)
                bundled = ROOT.parent / "Module3_detective/.runtime/ollama/ollama.exe"
                if bundled.exists():
                    exe = str(bundled)
            if exe:
                process = subprocess.Popen([exe, "serve"], env=env)
                for _ in range(30):
                    time.sleep(0.5)
                    models = installed()
                    if models is not None or process.poll() is not None:
                        break
        missing = {CHAT_MODEL, pilot.MODEL} - (models or set())
        if missing:
            print("Reader unavailable. Install Ollama and run the following for this model store:")
            for model in sorted(missing):
                print("ollama pull", model)
        yield not missing
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--samples", action="store_true", help="Download and index three public sample books"
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        with pilot.http.open(ADDRESS + "/openapi.json", timeout=1) as response:
            if json.load(response)["info"]["title"] != "Marginalia":
                sys.exit("Port 8765 is occupied by another application.")
    except URLError:
        with runtime() as ready:
            if args.samples and ready:
                subprocess.run([sys.executable, "samples.py"], check=True)
            if not args.no_browser:
                import threading

                threading.Timer(1, webbrowser.open, args=[ADDRESS]).start()
            uvicorn.run("app:app", host="127.0.0.1", port=8765)
    else:
        if args.samples:
            with runtime() as ready:
                if ready:
                    subprocess.run([sys.executable, "samples.py"], check=True)
        print("Marginalia is already running at", ADDRESS)
        if not args.no_browser:
            webbrowser.open(ADDRESS)
