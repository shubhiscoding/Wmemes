# Meme MCP — pay-per-meme generation for autonomous social agents

**An MCP server that lets any AI agent generate on-brand, template-based memes
on demand, paid for per-call in USDC via [x402](https://x402.org) on Solana.**

Built for the agent economy. Ship agents that manage social media autonomously —
write posts, pick imagery, generate memes, and pay per transaction without a
human in the loop.

---

## The problem

Every brand wants social growth, and memes are the highest-leverage format
for it — but meme generation today is a human-in-the-loop task: open a tool,
pick a template, write a caption, download, post. That doesn't compose with
where social media management is actually heading: **agents that manage
accounts autonomously** — Claude and other LLM agents increasingly plan,
write, and post content on a brand's behalf with no human in the loop.

Those agents have no good way to pay for a creative tool call. Subscriptions
assume a human signs up. API keys assume a human provisions credentials.
Credit cards assume a human checks out. None of that fits an agent that
decides, mid-task, "this post needs a meme" and needs to pay for exactly
one generation, right now, with no setup.

## What we're building

An **MCP (Model Context Protocol) server** exposing meme generation as a
tool call any MCP-compatible agent can invoke directly inside its own
reasoning loop:

```
agent.call_tool("generate_meme", {
  brand_context: "...",
  platform: "x" | "instagram" | ...
})
```

Instead of API keys or subscriptions, each call is metered with
**[x402](https://x402.org)** — the HTTP 402 "Payment Required" standard —
settled instantly on **Solana**. The agent's own wallet pays per meme
generated, in real time, with no human checkout step anywhere in the flow.

```
  Agent (Claude, or any MCP client)
        |
        |  MCP tool call: generate_meme(brand_context)
        v
  Meme MCP server
        |
        |  HTTP 402 + payment requirements (x402)
        v
  Agent's wallet signs & settles payment on Solana
        |
        v
  Meme MCP server executes generation, returns the image
```

This is the actual bet: **agent-native tool monetization**. Meme generation
is the first tool we're shipping behind it, but the pattern — an MCP tool
gated by an x402 micropayment on Solana — generalizes to any tool an agent
economy needs to pay for autonomously.

The x402 payment middleware this depends on is included in this repo:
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
