# Approach 2 — Fully automated template pipeline (own template library)

**Question:** can we build a pipeline that turns a raw meme image into a
reusable, captionable template with zero manual annotation — no hand-drawn
text boxes, no per-template config?

## Pipeline

```
templates/*.png            (raw meme images, text still baked in)
       |
       v
 ingest.py  (one-time, per template)
   1. Azure AI Vision Read API  -> precise OCR text-line detection
   2. Heuristic clustering      -> group lines into logical caption zones
   3. Color-threshold analysis  -> detect dominant bg vs. glyph color per zone
   4. Classical inpainting      -> erase just the glyph pixels, tight mask
       |
       v
 data/*_clean.png + *_zones.json   (reusable template + structured metadata)
       |
       v
 generate.py  (per meme, given a brand context)
   1. GPT-5           -> writes on-brand captions sized to each zone's char budget
   2. Pillow + Impact -> renders the caption at the exact stored coordinates/style
       |
       v
 output/*_generated.png
```

No LLM/vision call is asked to *guess* pixel coordinates — Azure AI Vision's
OCR gives ground-truth boxes, and rendering parameters (font size/color/
stroke) are derived deterministically from local pixel analysis, not a model's
opinion. This makes ingestion cheap, fast, and free of content-moderation risk.

## Results (`samples/`)

| Template | Clean (text removed) | Generated (new brand caption) |
|---|---|---|
| Cake-eating kid | ✅ Clean | ✅ `"MOM TOLD ME NOT TO NIBBLE IT"` |
| Reaction video screenshot | ✅ Clean | ✅ On-brand, natural caption |
| Baby Yoda (2 caption zones) | ✅ Top zone clean / ⚠️ faint ghosting on the zone that sits directly on a photo (no solid backing) | ✅ Both zones captioned correctly |

## What this proves for a product

- **Template onboarding scales without human effort.** Drop in raw images,
  run one script, get usable structured templates back — this is the
  difference between a 50-template demo and a 5,000-template library.
- **No dependency on any image-gen model's moderation policy** — since we
  never ask a generative model to touch the pixels, only classical CV +
  OCR + a text-generation LLM for captions.

## Known gap

Text sitting directly on a detailed photographic background (skin, fabric,
no solid-color bar behind it) still leaves faint erasure residue — classical
inpainting is fundamentally limited here. Fix: swap in a proper ML inpainting
model (e.g. LaMa) for that specific case; everything else in the pipeline is
unaffected.

**Verdict:** the strongest foundation for a production rendering pipeline —
automated, moderation-free, and scales to a large owned template library.
