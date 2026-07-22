# Approach 1 — Direct image-edit model (Azure `gpt-image-2`)

**Question:** can we skip building our own rendering pipeline entirely and just ask
a generative image-edit model to swap the caption on an existing meme template?

## What we tried

Given a template image + a text instruction (e.g. *"keep the same image, only
change the caption to mention the Nibbly chocolate bar"*), call Azure OpenAI's
`gpt-image-2` **edit** endpoint and let the model rewrite the pixels directly.

- `edit_meme.py` — single template/prompt edit call
- `batch_test.py` + `batch_config.json` — run several template/prompt pairs in one go

## Result: works, but blocked by content moderation on a meaningful fraction of real templates

| Template | Outcome |
|---|---|
| Photo of an adult, real face | ✅ Success — image, layout, and font preserved; caption naturally edited (`samples/friend_video_test1.png`) |
| Photo of a child | ❌ `moderation_blocked` |
| Copyrighted character (Baby Yoda / Disney IP) | ❌ `moderation_blocked` |

The blocks aren't prompt-tuning issues — they're structural. A large share of
genuinely popular meme templates are either photos of minors (reaction pics,
kid memes) or screenshots of copyrighted media (movie/TV stills, cartoon
characters). Any product relying on an image-edit model's moderation system
inherits that model's content policy as a hard ceiling on template coverage.

**Verdict:** not viable as the core rendering approach for a template library
we don't fully control the content of. Led directly to Approach 2.
