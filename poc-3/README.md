# Approach 3 — Agent-driven browser automation (imgflip.com)

**Question:** can we skip building any rendering/template infrastructure at
all, and instead have an agent *use* an existing meme generator's UI the way
a human would — search, pick a template, fill in captions, submit?

## Flow (`imgflip_agent.py`)

```
brand context
   |
   v
GPT-5 generates a concrete search keyword
   (imgflip's search is literal keyword/tag matching, not semantic --
    "hesitation decision" returns 0 results, "buttons" returns 38)
   |
   v
search imgflip.com/memetemplates -> candidate templates
   |
   v
GPT-5 picks the best-fit template + writes captions sized to its format
   |
   v
Playwright fills imgflip's own caption form and submits it
   |
   v
follow the result permalink, read the real image via its og:image tag
```

Fully autonomous end-to-end: given only a brand description, the agent
searched, selected "Drake Hotline Bling" over less-fitting candidates,
wrote a two-panel caption matching the format's reject/approve structure,
and produced a real meme (`sample_output_drake.png`, `sample_output_two_buttons.png`).

## What this proves

An agent can reliably drive a third-party meme generator's actual UI — this
is a legitimate technique, and it got to a working demo the fastest of all
three approaches.

## Why we're not building the product on this

- **ToS risk** — automating another site's UI at commercial, unattended
  scale (rather than a one-off personal script) is a materially different
  risk profile, and most sites' terms restrict this.
- **Fragility** — this only works because we reverse-engineered imgflip's
  current DOM structure by trial and error (see the debugging notes below).
  Any UI change on their end breaks it silently, with no warning.
- **No template ownership** — zero control over template curation, brand
  fit, or long-term availability.
- **Watermarking** — unauthenticated results carry an imgflip.com watermark,
  which isn't viable for a paid product without an added account dependency.

**Verdict:** a genuinely useful fast prototype for validating "can an agent
do this end-to-end," but not the foundation for the production pipeline —
that's Approach 2.

## Note on debugging

Getting the submit step right took real trial and error: the caption canvas
preview lags behind the form's text inputs, so submitting immediately after
`fill()` silently generated a meme missing the second caption. The fix was
forcing a blur event and waiting for the canvas to redraw before clicking
"Generate Meme" — a good example of the kind of brittleness this approach
carries in general.
