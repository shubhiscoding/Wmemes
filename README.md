# Wmemes — MCP service for AI agents to generate viral-ready memes

**An MCP (Model Context Protocol) service that allows AI agents to generate memes using proven, recognizable templates instead of creating images from scratch.**

Built for the agent economy. Enable autonomous agents to generate on-brand memes instantly, paying per-request in native SOL via Solana micropayments — no subscriptions, no API keys, no human in the loop.

---

## How to use it


https://github.com/user-attachments/assets/cf598a0b-b297-4d8a-8f46-f9fdd0e465e2


### 1. Add the MCP server

```bash
claude mcp add --transport http --scope user wmemes https://mcp-server.gentleocean-668fcf5c.southindia.azurecontainerapps.io/mcp
```

`--scope user` makes it available in every directory you open, not just the current project.

Verify it connected:

```bash
claude mcp list
```

### 2. Call the tool

Ask your agent (or type directly in a Claude session) something like:

> Generate a meme for [your brand/product], describe what it does and who it's for.

The tool is `generate_meme` and takes:

| Field | Required | Description |
|---|---|---|
| `brand_context` | yes | 1–2000 chars describing the brand/product/message the meme should reflect |
| `platform` | no | `x` \| `instagram` \| `linkedin` \| `generic` |
| `template_id` | no | Pin a specific template instead of round-robin selection |
| `payment` | no | `{ tx_sig, reference }` — only present on the second call, after paying |

### 3. Pay the quote

The first call (no `payment` field) returns a price quote, not an image:

```json
{
  "status": "payment_required",
  "price": "0.001",
  "token": "SOL",
  "receiver": "4nYRaNM8uUNRA29s9uGhMwZKKjoTEztxrT3ckwWgUFx2",
  "reference": "PtvNK3TqGxCytEZt",
  "expiresAt": "2026-08-12T08:49:10.000Z"
}
```

Pay it with the Solana CLI — the memo **must** be exactly `x402:<reference>`:

```bash
solana transfer 4nYRaNM8uUNRA29s9uGhMwZKKjoTEztxrT3ckwWgUFx2 0.001 --with-memo "x402:PtvNK3TqGxCytEZt"
```

### 4. Call the tool again with the payment proof

> Here's the transaction signature: `<tx_sig>`, reference `<reference>` — generate the meme now.

The agent passes `payment: { tx_sig, reference }` on the second call. Once verified on-chain, the tool returns:
- The meme image (displayed inline in web/desktop Claude)
- A direct download URL (`.../meme/<id>`, valid 24h) — right-click-save from a browser, or use it in a website `<img>` tag, or `curl` it from a terminal

**Notes:**
- This is running on **Solana mainnet** — payments use real SOL, not devnet tokens.
- Quotes expire after 5 minutes. If yours expires, call the tool again without `payment` for a fresh one.
- Each transaction signature can only be redeemed once — replay is rejected.

---

## The problem

The rise of autonomous AI agents has enabled brands and creators to automate content creation and social media management. While these agents can already write copy and schedule posts, they still struggle to create memes that drive engagement.

**The core issue:** Current image-generation models can produce original memes, but these lack the cultural familiarity and recognizable formats that make internet memes successful. Gen Z doesn't engage with AI-generated memes — they engage with proven formats like Distracted Boyfriend, Drake, Yoda, or Two Buttons that are already wired into internet culture.

Agents face an impossible choice: generate fresh memes that nobody engages with, or break agent autonomy by calling external services. Neither works at scale.

## What we're building

**Wmemes** — an MCP service that lets agents generate memes using proven, recognizable templates with AI-generated, on-brand captions.

**Why templates work (and AI-generated doesn't):**
- Proven formats have cultural resonance and engagement track records
- AI-generated images lack that recognition and underperform
- Combining proven templates + AI-tuned captions = cultural relevance + brand voice

**Agent-native design:**
Instead of subscriptions or API keys, each meme is purchased on demand using low-cost native SOL micropayments on Solana, following the **[x402](https://x402.org)** pattern (HTTP 402 "Payment Required") adapted for MCP's two-call tool protocol. The agent's wallet pays per-request, in real time, with no human setup or checkout.

**What makes this different:**
This is not another payment infrastructure project. Wmemes is a practical, agent-native application that showcases how Solana's low-cost micropayments enable AI agents to autonomously purchase and consume creative services. It demonstrates a tangible use case for the emerging agent economy while delivering a working product developers can integrate immediately.

## Architecture

Two services:

- **[`mcp-server/`](mcp-server/)** — the public-facing MCP server. Hosts the `generate_meme` tool, handles the SOL payment quote/verify flow, and proxies rendering requests internally.
- **[`render-service/`](render-service/)** — internal-only FastAPI service. Detects text zones on template images (Azure AI Vision), erases the original caption, generates an on-brand caption (Azure OpenAI), and overlays it back onto the template.

The payment layer lives in **[`sdk/`](sdk/)** — quote generation, on-chain SOL transfer verification (via memo-bound reference), and replay protection — called directly from the MCP tool handler rather than as HTTP middleware, since MCP tool calls are single JSON-RPC round trips, not retryable REST requests.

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

Approach 2 is the direction the production rendering engine ([`render-service/`](render-service/)) is built on: an owned, automatically-onboarded template library with no per-call dependency on a third party's moderation policy or UI stability.

## Payment SDK

The core payment infrastructure lives in [`sdk/`](sdk/):

- **Quote generation**: creates a price quote (SOL amount, receiver, reference, expiry)
- **Payment verification**: scans the on-chain transaction for a System Program transfer of sufficient lamports to the receiver, plus a memo instruction binding it to the quote's reference
- **Replay protection**: tracks spent transaction signatures, rejects reuse
- **Agent-native**: no setup, no API keys, just a wallet and an RPC connection

This SDK is the payment layer that meters the `generate_meme` tool call.

## Why Solana / why now

- **Sub-cent settlement** makes true pay-per-call pricing viable — a meme
  generation is worth fractions of a cent to a few cents, not a monthly fee.
- **x402-style flow** turns "pay for this" into a protocol-level pattern any
  agent framework can handle without custom integration work per provider.
- **Agentic engineering** is precisely this thesis: agents transacting with
  services autonomously, at machine speed, without a human anywhere in the
  payment path.

## Status

Live on Solana mainnet. `mcp-server` and `render-service` are deployed and
serving real requests; the three POCs above remain in the repo as the
validation record for the rendering approach `render-service` is built on.
