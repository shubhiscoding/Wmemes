#!/usr/bin/env node
import { writeFileSync } from "node:fs";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

const url = process.argv[2] || "http://localhost:3000/mcp";
const brandContext = process.argv[3] || "Oculi: 90%+ CU optimization for observability on Solana";
const templateId = process.argv[4];
const outFile = process.argv[5] || "meme.png";

const client = new Client({ name: "save-meme", version: "0.0.1" });
await client.connect(new StreamableHTTPClientTransport(new URL(url)));

const args = { brand_context: brandContext };
if (templateId) args.template_id = templateId;

const result = await client.callTool({ name: "generate_meme", arguments: args });
const imageBlock = result.content.find((c) => c.type === "image");
if (!imageBlock) throw new Error("No image in response");

writeFileSync(outFile, Buffer.from(imageBlock.data, "base64"));
console.log(`Saved to ${outFile}`);
await client.close();
