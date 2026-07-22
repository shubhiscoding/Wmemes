"""
POC: an agent that surfs imgflip.com to find templates matching a brand's
need, then uses imgflip's own meme generator UI (via browser automation)
to produce the final captioned meme -- no image editing/inpainting of our
own at all, since imgflip already has the template + caption tooling.

Flow:
  1. Search imgflip.com/memetemplates for a query derived from brand context
  2. Take the top N results as candidates
  3. GPT-5 picks the best-fit template + writes captions for it
  4. Browser automation fills imgflip's caption form and submits
  5. Extract the real result image via the permalink's og:image tag

Usage:
    python imgflip_agent.py "<brand context>" "<search query>"

Example:
    python imgflip_agent.py "Nibbly, a playful Gen-Z chocolate bar brand" "hesitation choice"
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

load_dotenv(Path(__file__).parent / ".env")

ENDPOINT = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
DEPLOYMENT = os.environ["AZURE_OPENAI_CHAT_DEPLOYMENT"]
API_VERSION = os.environ["AZURE_OPENAI_CHAT_API_VERSION"]
API_KEY = os.environ["AZURE_OPENAI_API_KEY"]

OUTPUT_DIR = Path(__file__).parent / "output"


def search_templates(page, query: str, limit: int = 8) -> list:
    page.goto("https://imgflip.com/memetemplates", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1000)

    search_box = page.locator("#mt-search-query")
    search_box.fill(query)
    search_box.press("Enter")
    page.wait_for_timeout(1500)

    links = page.locator("a[href^='/meme/']").all()
    seen, results = set(), []
    for link in links:
        href = link.get_attribute("href")
        name = link.inner_text().strip()
        if href and name and href not in seen:
            seen.add(href)
            results.append({"slug": href.replace("/meme/", ""), "name": name})
        if len(results) >= limit:
            break
    return results


def generate_search_query(brand_context: str) -> str:
    """imgflip's search is literal keyword/tag matching against meme names, not
    semantic search on themes -- an abstract phrase like 'hesitation decision'
    returns nothing even though 'Two Buttons' is exactly that concept. So we ask
    for a short, concrete keyword (1-2 words) likely to appear IN a meme's name."""
    url = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions?api-version={API_VERSION}"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

    system_prompt = (
        "imgflip.com's meme template search matches literal words in meme names/tags "
        "(e.g. 'buttons', 'success', 'chocolate') -- it does NOT do semantic/thematic "
        "matching, so abstract phrases return zero results. Given a brand context, "
        "output ONE short, concrete, common search keyword (1-2 words) likely to "
        "literally appear in a well-known meme's name, that fits a relatable moment "
        "for this brand to post about.\n"
        "Return STRICT JSON: {\"query\": str}"
    )

    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Brand context: {brand_context}"},
        ],
        "response_format": {"type": "json_object"},
    }

    resp = requests.post(url, headers=headers, json=body, timeout=60)
    if not resp.ok:
        raise RuntimeError(f"Search query generation failed {resp.status_code}: {resp.text}")

    return json.loads(resp.json()["choices"][0]["message"]["content"])["query"]


def pick_template_and_write_captions(candidates: list, brand_context: str) -> dict:
    url = f"{ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions?api-version={API_VERSION}"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

    system_prompt = (
        "You are picking the best meme template for a brand's social post, from a "
        "list of candidate template names, then writing captions for it.\n"
        "Return STRICT JSON: {\"slug\": str, \"captions\": [str, str, ...]}\n"
        "The number of captions should match how many text boxes that meme format "
        "conventionally uses (most are 1-2, some are more for multi-panel formats). "
        "Keep captions short (meme text is terse) and on-brand."
    )
    user_prompt = f"Brand context: {brand_context}\n\nCandidates: {json.dumps(candidates)}"

    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
    }

    resp = requests.post(url, headers=headers, json=body, timeout=60)
    if not resp.ok:
        raise RuntimeError(f"Template pick failed {resp.status_code}: {resp.text}")

    return json.loads(resp.json()["choices"][0]["message"]["content"])


def generate_on_imgflip(page, slug: str, captions: list) -> str:
    page.goto(f"https://imgflip.com/memegenerator/{slug}", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    all_inputs = page.locator("input[type='text'], textarea").all()
    text_boxes = [i for i in all_inputs if (i.get_attribute("placeholder") or "").startswith("Text #")]

    if len(text_boxes) < len(captions):
        print(f"  WARNING: template has {len(text_boxes)} text boxes, only {len(captions)} captions given")

    for box, caption in zip(text_boxes, captions):
        box.fill(caption)
        box.press("Tab")
        page.wait_for_timeout(300)

    page.mouse.click(10, 10)
    page.wait_for_timeout(800)

    page.locator("button:has-text('Generate Meme')").first.click()
    page.wait_for_timeout(3000)

    link_input = page.locator("input[value*='imgflip.com/i/']").first
    permalink = link_input.get_attribute("value")

    page.goto(permalink, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1000)
    og_image = page.locator("meta[property='og:image']").get_attribute("content")
    return og_image


def run(brand_context: str, search_query: str = None):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        if not search_query:
            print("Generating search keyword from brand context...")
            search_query = generate_search_query(brand_context)

        print(f"Searching imgflip for: {search_query!r}")
        candidates = search_templates(page, search_query)
        print(f"Found {len(candidates)} candidates: {[c['name'] for c in candidates]}")

        if not candidates:
            print("No candidates found -- aborting.")
            browser.close()
            return None

        print("Asking GPT-5 to pick the best template + write captions...")
        choice = pick_template_and_write_captions(candidates, brand_context)
        print(f"Picked: {choice['slug']} | captions: {choice['captions']}")

        print("Filling imgflip's generator and submitting...")
        image_url = generate_on_imgflip(page, choice["slug"], choice["captions"])
        print(f"Result image: {image_url}")

        resp = page.request.get(image_url)
        OUTPUT_DIR.mkdir(exist_ok=True)
        out_path = OUTPUT_DIR / f"{choice['slug']}_agent.png"
        out_path.write_bytes(resp.body())
        print(f"Saved: {out_path}")

        browser.close()
        return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python imgflip_agent.py "<brand context>" ["<search query override>"]')
        sys.exit(1)

    query_override = sys.argv[2] if len(sys.argv) > 2 else None
    run(sys.argv[1], query_override)
