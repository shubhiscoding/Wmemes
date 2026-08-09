"""
Generation step: given a brand context and an ingested template (clean
image + zones.json from ingest.py), generate caption text per zone with
GPT-5 and overlay it using Pillow at the exact zone coordinates/style
determined during ingestion.

No image-editing model involved here at all -- this is the "traditional
overlay" approach validated earlier, now fed by the automated zone
detection pipeline instead of manual coordinates.

Usage:
    python generate.py <template_name> "<brand context>"

Example:
    python generate.py Yoda_meme "Nibbly, a playful chocolate bar brand aimed at Gen Z"
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

load_dotenv(Path(__file__).parent / ".env")

ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
DEPLOYMENT = os.environ["AZURE_OPENAI_CHAT_DEPLOYMENT"]
API_VERSION = os.environ["AZURE_OPENAI_CHAT_API_VERSION"]
API_KEY = os.environ["AZURE_OPENAI_API_KEY"]

DATA_DIR = Path(__file__).parent / "data"
OUTPUT_DIR = Path(__file__).parent / "output"
FONT_PATH = Path(__file__).parent / "fonts" / "Anton-Regular.ttf"


def generate_captions(zones: list, brand_context: str) -> list:
    """One GPT-5 call: given all zones + their original text + char budgets,
    return new on-brand caption text sized to fit each zone."""
    url = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions?api-version={API_VERSION}"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

    zone_descriptions = [
        {
            "label": z["label"],
            "original_text": z["detected_text"],
            "max_chars": z["max_chars"],
        }
        for z in zones
    ]

    system_prompt = (
        "You are a copywriter generating meme captions for a brand. You are given "
        "a meme template's zones, each with the ORIGINAL joke text (for context on "
        "the template's format/rhythm) and a max character budget. Write NEW captions "
        "that fit the brand context, preserve the template's comedic structure/rhythm, "
        "and strictly stay within each zone's max_chars.\n\n"
        "Return STRICT JSON: {\"captions\": [{\"label\": str, \"text\": str}]}"
    )

    user_prompt = f"Brand context: {brand_context}\n\nZones:\n{json.dumps(zone_descriptions, indent=2)}"

    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
    }

    resp = requests.post(url, headers=headers, json=body, timeout=60)
    if not resp.ok:
        raise RuntimeError(f"Caption generation failed {resp.status_code}: {resp.text}")

    content = resp.json()["choices"][0]["message"]["content"]
    return json.loads(content)["captions"]


def fit_font(draw, text, box_w, box_h, font_path, initial_size):
    size = initial_size
    while size > 10:
        font = ImageFont.truetype(str(font_path), size)
        lines = wrap_text(draw, text, font, box_w)
        total_h = sum(draw.textbbox((0, 0), line, font=font)[3] for line in lines)
        max_line_w = max(draw.textbbox((0, 0), line, font=font)[2] for line in lines)
        if total_h <= box_h and max_line_w <= box_w:
            return font, lines
        size -= 2
    return ImageFont.truetype(str(font_path), 10), wrap_text(draw, text, ImageFont.truetype(str(font_path), 10), box_w)


def wrap_text(draw, text, font, box_w):
    words = text.upper().split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        w = draw.textbbox((0, 0), trial, font=font)[2]
        if w <= box_w or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_caption(img: Image.Image, zone: dict, text: str):
    draw = ImageDraw.Draw(img)
    x, y, w, h = zone["bbox"]

    font, lines = fit_font(draw, text, w, h, FONT_PATH, zone["font_size"])
    line_heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
    total_h = sum(line_heights)
    cur_y = y + (h - total_h) // 2

    for line, lh in zip(lines, line_heights):
        line_w = draw.textbbox((0, 0), line, font=font)[2]
        if zone["align"] == "center":
            cur_x = x + (w - line_w) // 2
        elif zone["align"] == "right":
            cur_x = x + w - line_w
        else:
            cur_x = x
        draw.text(
            (cur_x, cur_y),
            line,
            font=font,
            fill=zone["font_color"],
            stroke_width=zone["stroke_width"],
            stroke_fill=zone["stroke_color"],
        )
        cur_y += lh


def generate_meme(template_name: str, brand_context: str) -> Path:
    clean_path = DATA_DIR / f"{template_name}_clean.png"
    zones_path = DATA_DIR / f"{template_name}_zones.json"

    zones = json.loads(zones_path.read_text())["zones"]
    print(f"Generating captions for {len(zones)} zone(s)...")
    captions = generate_captions(zones, brand_context)
    caption_by_label = {c["label"]: c["text"] for c in captions}

    img = Image.open(clean_path).convert("RGB")
    for zone in zones:
        text = caption_by_label.get(zone["label"], zone["detected_text"])
        print(f"  [{zone['label']}] -> {text!r}")
        draw_caption(img, zone, text)

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / f"{template_name}_generated.png"
    img.save(out_path)
    return out_path


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print('Usage: python generate.py <template_name> "<brand context>"')
        sys.exit(1)

    template_name, brand_context = sys.argv[1], sys.argv[2]
    out_path = generate_meme(template_name, brand_context)
    print(f"Saved: {out_path}")
