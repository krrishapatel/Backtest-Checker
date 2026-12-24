"""Ask a local Ollama model for one strategy per idea. Free, and nothing leaves the machine."""

import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
MODEL = sys.argv[1] if len(sys.argv) > 1 else "llama3.2"
out = HERE / "strategies" / re.sub(r"\W+", "_", MODEL)
out.mkdir(parents=True, exist_ok=True)
prompt = (HERE / "prompt.txt").read_text()
for i, idea in enumerate((HERE / "ideas.txt").read_text().splitlines(), 1):
    file = out / f"{i:02d}.py"
    if file.exists():
        continue
    body = {
        "model": MODEL, "prompt": prompt.format(idea=idea), "stream": False,
        "options": {"temperature": 0.7, "seed": i, "num_predict": 1200},
    }
    req = urllib.request.Request(
        "http://localhost:11434/api/generate", json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    text = json.load(urllib.request.urlopen(req, timeout=600))["response"]
    found = re.search(r"```(?:python)?\s*\n(.*?)(```|\Z)", text, re.S)
    file.write_text((found.group(1) if found else text).strip() + "\n")
    print(i, idea, flush=True)
