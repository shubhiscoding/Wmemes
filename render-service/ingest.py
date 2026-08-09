"""
One-time template ingestion pipeline (v3).

Fixes over v2:
  - Detection now uses Azure AI Vision's Read API (purpose-built OCR) instead
    of asking a vision LLM to eyeball bounding boxes. Read API returns tight,
    accurate per-line polygons with confidence scores, and correctly caught
    text v2's own detection missed nothing on, so this is mainly a precision
    + cost + reliability upgrade, not a correctness fix for detection.
  - Erasure is the real fix: instead of inpainting a blocky rectangle (which
    smeared across black bars/skin/colorful backgrounds in v2), we now build
    a TIGHT mask via color-thresholding — meme captions are almost always
    solid white or solid black with a thick outline of the opposite color,
    so isolating near-white/near-black pixels inside each detected line's
    box gives a glyph-shaped mask. Inpainting that thin shape heals cleanly
    because the surrounding pixels are homogeneous; the untouched non-glyph
    pixels (photo texture, colorful background) are never touched at all.
  - No LLM call anywhere in this stage. Render params (font size/color/
    stroke/max_chars) are derived heuristically from the detected box +
    local background luminance, so ingestion is deterministic, free, and
    has no content-moderation exposure.

Output per template (written to data/):
  - <name>_clean.png   (template with original text removed)
  - <name>_zones.json  (structured zone metadata used at generation time)

Usage:
    python ingest.py
"""

import json
import os
import re
from pathlib import Path

import cv2
import numpy as np
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
API_KEY = os.environ["AZURE_OPENAI_API_KEY"]

TEMPLATES_DIR = Path(__file__).parent / "templates"
DATA_DIR = Path(__file__).parent / "data"

MIN_DIM_TARGET = 900
LINE_GROUP_GAP_FACTOR = 1.4   # lines within this many line-heights of each other merge into one zone
WATERMARK_PATTERN = re.compile(r"\.(com|net|org|io)\b|^imgflip$", re.IGNORECASE)
WHITE_THRESH = 170   # grayscale value above which a pixel counts as "glyph white"
BLACK_THRESH = 85    # grayscale value below which a pixel counts as "glyph black"
MASK_DILATE_PX = 3
MASK_PAD = 8


def upscale_if_small(img):
    h, w = img.shape[:2]
    if max(h, w) >= MIN_DIM_TARGET:
        return img, 1.0
    scale = MIN_DIM_TARGET / max(h, w)
    resized = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
    return resized, scale


def azure_read(img) -> list:
    """Call Azure AI Vision Read API, return list of {text, bbox, confidence} per line."""
    url = f"{ENDPOINT}/computervision/imageanalysis:analyze?api-version=2024-02-01&features=Read"
    headers = {"Ocp-Apim-Subscription-Key": API_KEY, "Content-Type": "application/octet-stream"}

    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError("Failed to encode image for OCR")

    resp = requests.post(url, headers=headers, data=buf.tobytes(), timeout=60)
    if not resp.ok:
        raise RuntimeError(f"Azure Read failed {resp.status_code}: {resp.text}")

    result = resp.json()
    lines = []
    for block in result.get("readResult", {}).get("blocks", []):
        for line in block.get("lines", []):
            poly = line["boundingPolygon"]
            xs = [p["x"] for p in poly]
            ys = [p["y"] for p in poly]
            x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
            confs = [w["confidence"] for w in line.get("words", [])]
            lines.append(
                {
                    "text": line["text"],
                    "bbox": [x0, y0, x1 - x0, y1 - y0],
                    "confidence": sum(confs) / len(confs) if confs else 1.0,
                }
            )
    return lines


def filter_watermarks(lines: list) -> list:
    return [l for l in lines if not WATERMARK_PATTERN.search(l["text"])]


def cluster_lines_into_zones(lines: list) -> list:
    """Merge vertically-adjacent lines (e.g. a 2-line caption) into single zones."""
    if not lines:
        return []

    sorted_lines = sorted(lines, key=lambda l: l["bbox"][1])
    zones = []
    current = [sorted_lines[0]]

    def zone_from_group(group):
        x0 = min(l["bbox"][0] for l in group)
        y0 = min(l["bbox"][1] for l in group)
        x1 = max(l["bbox"][0] + l["bbox"][2] for l in group)
        y1 = max(l["bbox"][1] + l["bbox"][3] for l in group)
        text = " ".join(l["text"] for l in group)
        avg_line_height = sum(l["bbox"][3] for l in group) / len(group)
        return {"text": text, "bbox": [x0, y0, x1 - x0, y1 - y0], "avg_line_height": avg_line_height}

    for line in sorted_lines[1:]:
        prev = current[-1]
        prev_bottom = prev["bbox"][1] + prev["bbox"][3]
        gap = line["bbox"][1] - prev_bottom
        line_height = prev["bbox"][3]
        if gap < LINE_GROUP_GAP_FACTOR * line_height:
            current.append(line)
        else:
            zones.append(zone_from_group(current))
            current = [line]
    zones.append(zone_from_group(current))
    return zones


DOMINANCE_RATIO = 3.0  # if one extreme outnumbers the other by this much, treat it as background, not glyph


def analyze_zone_colors(img, bbox):
    x, y, w, h = bbox
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.shape[1], x + w), min(img.shape[0], y + h)
    region = img[y0:y1, x0:x1]
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY) if region.size else np.array([[128]])

    white_frac = float(np.mean(gray > WHITE_THRESH))
    black_frac = float(np.mean(gray < BLACK_THRESH))

    if black_frac > DOMINANCE_RATIO * max(white_frac, 1e-6):
        # solid black bar dominates the zone -> that's background, white is the text
        return {"font_color": "#FFFFFF", "stroke_color": "#000000", "mask_mode": "white_only"}
    if white_frac > DOMINANCE_RATIO * max(black_frac, 1e-6):
        # solid white bar dominates -> background, black is the text
        return {"font_color": "#000000", "stroke_color": "#FFFFFF", "mask_mode": "black_only"}
    # neither extreme dominates -> textured/photo background, text uses fill+outline (both extremes)
    if white_frac >= black_frac:
        return {"font_color": "#FFFFFF", "stroke_color": "#000000", "mask_mode": "both"}
    return {"font_color": "#000000", "stroke_color": "#FFFFFF", "mask_mode": "both"}


def estimate_render_params(img, zone: dict, color_info: dict) -> dict:
    x, y, w, h = zone["bbox"]
    num_lines = max(1, round(h / zone["avg_line_height"])) if zone.get("avg_line_height") else 1
    font_size = max(14, int(zone["avg_line_height"] * 0.85)) if zone.get("avg_line_height") else max(14, int(h / num_lines * 0.7))
    max_chars = max(8, int((w / max(1, font_size)) * 2.2 * num_lines))

    return {
        "font_size": font_size,
        "font_color": color_info["font_color"],
        "stroke_color": color_info["stroke_color"],
        "stroke_width": max(2, font_size // 14),
        "max_chars": max_chars,
        "align": "center",
    }


def build_glyph_mask(img, bbox, mask_mode: str):
    x, y, w, h = bbox
    x0, y0 = max(0, x - MASK_PAD), max(0, y - MASK_PAD)
    x1, y1 = min(img.shape[1], x + w + MASK_PAD), min(img.shape[0], y + h + MASK_PAD)

    region = img[y0:y1, x0:x1]
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)

    if mask_mode == "white_only":
        region_mask = (gray > WHITE_THRESH).astype(np.uint8) * 255
    elif mask_mode == "black_only":
        region_mask = (gray < BLACK_THRESH).astype(np.uint8) * 255
    else:
        region_mask = ((gray > WHITE_THRESH) | (gray < BLACK_THRESH)).astype(np.uint8) * 255

    kernel = np.ones((3, 3), np.uint8)
    region_mask = cv2.dilate(region_mask, kernel, iterations=MASK_DILATE_PX)

    full_mask = np.zeros(img.shape[:2], dtype=np.uint8)
    full_mask[y0:y1, x0:x1] = region_mask
    return full_mask


def erase_zone(img, bbox, mask_mode: str):
    mask = build_glyph_mask(img, bbox, mask_mode)
    if mask.sum() == 0:
        return img
    return cv2.inpaint(img, mask, inpaintRadius=6, flags=cv2.INPAINT_TELEA)


def ingest_template(image_path: Path):
    name = image_path.stem
    raw = cv2.imread(str(image_path))
    img, scale = upscale_if_small(raw)
    if scale != 1.0:
        print(f"[{name}] upscaled {raw.shape[1]}x{raw.shape[0]} -> {img.shape[1]}x{img.shape[0]}")

    print(f"[{name}] running Azure AI Vision Read...")
    lines = azure_read(img)
    lines = filter_watermarks(lines)
    print(f"[{name}] OCR lines (post-filter): {[l['text'] for l in lines]}")

    zones = cluster_lines_into_zones(lines)
    print(f"[{name}] clustered into {len(zones)} zone(s)")

    clean_img = img.copy()
    output_zones = []
    for i, zone in enumerate(zones):
        color_info = analyze_zone_colors(img, zone["bbox"])
        params = estimate_render_params(img, zone, color_info)
        clean_img = erase_zone(clean_img, zone["bbox"], color_info["mask_mode"])
        output_zones.append(
            {
                "label": f"zone_{i+1}",
                "detected_text": zone["text"],
                "bbox": zone["bbox"],
                **params,
            }
        )

    DATA_DIR.mkdir(exist_ok=True)
    clean_path = DATA_DIR / f"{name}_clean.png"
    cv2.imwrite(str(clean_path), clean_img)

    zones_path = DATA_DIR / f"{name}_zones.json"
    zones_path.write_text(json.dumps({"zones": output_zones}, indent=2))

    print(f"[{name}] done -> {clean_path.name}, {zones_path.name}")
    return clean_path, zones_path


def main():
    images = sorted(TEMPLATES_DIR.glob("*"))
    images = [p for p in images if p.suffix.lower() in (".png", ".jpg", ".jpeg")]

    for path in images:
        print(f"\n=== Ingesting {path.name} ===")
        try:
            ingest_template(path)
        except Exception as e:
            print(f"FAILED on {path.name}: {e}")


if __name__ == "__main__":
    main()
