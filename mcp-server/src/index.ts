import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { createMcpExpressApp } from "@modelcontextprotocol/sdk/server/express.js";
import { generateMemeConfig, generateMemeHandler } from "./tools/generateMeme.js";
import { getImage } from "./imageStore.js";
import { PORT, HOST } from "./config.js";

function buildServer() {
  const server = new McpServer({ name: "wmemes-mcp", version: "0.0.1" });
  server.registerTool("generate_meme", generateMemeConfig, generateMemeHandler);
  return server;
}

const app = createMcpExpressApp({ host: HOST });

app.get("/meme/:id", (req, res) => {
  const buffer = getImage(req.params.id);
  if (!buffer) {
    res.status(404).json({ error: "Meme not found or expired" });
    return;
  }
  res.setHeader("Content-Type", "image/png");
  res.setHeader("Cache-Control", "public, max-age=3600");
  res.send(buffer);
});

app.post("/mcp", async (req, res) => {
  const server = buildServer();
  try {
    const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
    await server.connect(transport);
    await transport.handleRequest(req, res, req.body);
    res.on("close", () => {
      transport.close();
      server.close();
    });
  } catch (err) {
    console.error("MCP request error:", err);
    if (!res.headersSent) {
      res.status(500).json({ jsonrpc: "2.0", error: { code: -32603, message: "Internal server error" }, id: null });
    }
  }
});

app.get("/mcp", (_req, res) => {
  res.status(405).json({ jsonrpc: "2.0", error: { code: -32000, message: "Method not allowed." }, id: null });
});

app.delete("/mcp", (_req, res) => {
  res.status(405).json({ jsonrpc: "2.0", error: { code: -32000, message: "Method not allowed." }, id: null });
});

app.listen(PORT, () => console.log(`MCP server listening on :${PORT}`));
