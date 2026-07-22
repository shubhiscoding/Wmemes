# Wmemes — MCP service for AI agents to generate viral-ready memes

**An MCP (Model Context Protocol) service that allows AI agents to generate memes using proven, recognizable templates instead of creating images from scratch.**

Built for the agent economy. Enable autonomous agents to generate on-brand memes instantly, paying per-request in USDC via Solana micropayments — no subscriptions, no setup, no human in the loop.

---

## The problem

The rise of autonomous AI agents has enabled brands and creators to automate content creation and social media management. While these agents can already write copy and schedule posts, they still struggle to create memes that drive engagement.

**The core issue:** Current image-generation models can produce original memes, but these lack the cultural familiarity and recognizable formats that make internet memes successful. Gen Z doesn't engage with AI-generated memes — they engage with proven formats like Distracted Boyfriend, Drake, Yoda, or Two Buttons that are already wired into internet culture.

Agents face an impossible choice: generate fresh memes that nobody engages with, or break agent autonomy by calling external services. Neither works at scale.

## What we're building

**Wmemes** — an MCP service that lets agents generate memes using proven, recognizable templates with AI-generated, on-brand captions.

**How it works:**
```
agent.call_tool("generate_meme", {
  brand_context: "...",
  platform: "x" | "instagram" | ...
})

→ Returns 3-5 meme variations using proven templates
→ Each with AI-generated, on-brand captions
→ Cost: $0.01-0.05 per meme, paid from agent's wallet via Solana
```

**Why templates work (and AI-generated doesn't):**
- Proven formats have cultural resonance and engagement track records
- AI-generated images lack that recognition and underperform
- Combining proven templates + AI-tuned captions = cultural relevance + brand voice

**Agent-native design:**
Instead of subscriptions or API keys, each meme is purchased on demand using low-cost Solana USDC micropayments via **[x402](https://x402.org)** (HTTP 402 "Payment Required"). The agent's wallet pays per-request, in real time, with no human setup or checkout.

**What makes this different:**
This is not another payment infrastructure project. Wmemes is a practical, agent-native application that showcases how Solana's low-cost micropayments enable AI agents to autonomously purchase and consume creative services. It demonstrates a tangible use case for the emerging agent economy while delivering a working product developers can integrate immediately.

The x402 payment middleware is included in this repo:
**[`sdk/`](sdk/)** — Express middleware for x402 payment verification on Solana (USDC).
Handles quote generation, verification, and replay protection.

## What's in this repo

Before committing to an architecture, we ran three independent technical
POCs to answer the hardest open question: **how should the actual meme get
rendered?** Each folder is a self-contained, working exploration with its
own README documenting what we tried and what we learned:

| Folder | Approach | Verdict |
|---|---|---|
| [`poc/`](poc/README.md) | Direct image-edit model (Azure `gpt-image-2`) rewrites the template's pixels | Works, but content moderation blocks templates featuring minors or copyrighted characters — rules out a large share of real meme templates |
| [`poc-2/`](poc-2/README.md) | Fully automated pipeline: OCR detection → color-threshold erasure → LLM captioning → overlay, on our own template library | **Leading approach.** Fully automated template onboarding, no moderation dependency, scales to a large owned library |
| [`poc-3/`](poc-3/README.md) | Agent drives imgflip.com's own UI via browser automation — search, pick, caption, submit | Fastest path to a working demo, but real ToS/fragility/watermark risk — a prototype, not a production foundation |

Approach 2 is the direction the production rendering engine is being built
on: an owned, automatically-onboarded template library with no per-call
dependency on a third party's moderation policy or UI stability.

## x402 Payment SDK

The core payment infrastructure lives in [`sdk/`](sdk/) — an Express
middleware + Solana verification library implementing the x402 protocol:

- **Quote generation**: server returns `402 Payment Required` with a price quote
- **Client payment**: agent sends USDC transfer + reference binding to receiver
- **Server verification**: middleware verifies on-chain transfer via RPC (Solana/Monad)
- **Replay protection**: tracks tx hashes, rejects reuse with `409 Conflict`
- **Agent-native**: no setup, no API keys, just HTTP + wallet signing

This SDK is the payment layer that meters all tool calls. The Meme MCP server
uses it to charge per meme generated.

## Why Solana / why now

- **Sub-cent settlement** makes true pay-per-call pricing viable — a meme
  generation is worth fractions of a cent to a few cents, not a monthly fee.
- **x402** turns "pay for this" into a protocol-level HTTP response any
  agent framework can handle without custom integration work per provider.
- **Agentic engineering** is precisely this thesis: agents transacting with
  services autonomously, at machine speed, without a human anywhere in the
  payment path.

## Status

Early-stage technical validation. The three POCs above are real, runnable
code with real output — not mockups — validating the rendering approach
before building the production MCP server and wiring it to the x402 middleware.
