"""
POC: test Azure OpenAI image-edit model's ability to swap text on an
existing meme template while preserving the template's art/layout.

Usage:
    python edit_meme.py templates/drake.jpg "Replace the top text with 'Legacy code' and the bottom text with 'Clean rewrite'" drake_out

Requires .env with:
    AZURE_OPENAI_ENDPOINT
    AZURE_OPENAI_DEPLOYMENT
    AZURE_OPENAI_API_VERSION
    AZURE_OPENAI_API_KEY
"""

import base64
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]
API_VERSION = os.environ["AZURE_OPENAI_API_VERSION"]
API_KEY = os.environ["AZURE_OPENAI_API_KEY"]

OUTPUT_DIR = Path(__file__).parent / "output"


def edit_meme(image_path: str, prompt: str, out_name: str) -> Path:
    url = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/images/edits?api-version={API_VERSION}"
    headers = {"api-key": API_KEY}

    with open(image_path, "rb") as f:
        files = {"image": (Path(image_path).name, f, "image/png")}
        data = {"prompt": prompt, "n": "1", "size": "1024x1024"}
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=120)

    if not resp.ok:
        print(f"ERROR {resp.status_code}: {resp.text}", file=sys.stderr)
        resp.raise_for_status()

    payload = resp.json()
    result = payload["data"][0]

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / f"{out_name}.png"

    if "b64_json" in result:
        out_path.write_bytes(base64.b64decode(result["b64_json"]))
    elif "url" in result:
        img_resp = requests.get(result["url"], timeout=60)
        out_path.write_bytes(img_resp.content)
    else:
        raise RuntimeError(f"Unexpected response shape: {payload}")

    return out_path


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python edit_meme.py <template_image> <prompt> <output_name>")
        sys.exit(1)

    image_path, prompt, out_name = sys.argv[1], sys.argv[2], sys.argv[3]
    out_path = edit_meme(image_path, prompt, out_name)
    print(f"Saved: {out_path}")
