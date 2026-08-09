import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { writeFileSync } from "node:fs";

const client = new Client({ name: "smoke-test", version: "0.0.1" });
const transport = new StreamableHTTPClientTransport(new URL("http://localhost:3000/mcp"));
await client.connect(transport);

const args = { brand_context: "Nibbly, a playful chocolate bar brand aimed at Gen Z" };
if (process.argv[2]) args.template_id = process.argv[2];

const result = await client.callTool({
  name: "generate_meme",
  arguments: args
});

const imageBlock = result.content.find((c) => c.type === "image");
const textBlock = result.content.find((c) => c.type === "text");
writeFileSync("smoke-test-output.png", Buffer.from(imageBlock.data, "base64"));
console.log("Saved smoke-test-output.png:", textBlock?.text);

await client.close();
