import { readFileSync, writeFileSync } from "node:fs";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { Connection, Keypair, PublicKey, SystemProgram, Transaction, TransactionInstruction, sendAndConfirmTransaction } from "@solana/web3.js";

const MEMO_PROGRAM_ID = new PublicKey("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr");
const keypairPath = process.env.AGENT_KEYPAIR_PATH;
if (!keypairPath) throw new Error("Set AGENT_KEYPAIR_PATH to a funded devnet Solana CLI keypair JSON file");
const secret = Uint8Array.from(JSON.parse(readFileSync(keypairPath, "utf8")));
const agent = Keypair.fromSecretKey(secret);

const client = new Client({ name: "smoke-test-paid", version: "0.0.1" });
await client.connect(new StreamableHTTPClientTransport(new URL("https://mcp-server.gentleocean-668fcf5c.southindia.azurecontainerapps.io/mcp")));

const args = { brand_context: "Nibbly, a playful chocolate bar brand aimed at Gen Z" };
const quoteResult = await client.callTool({ name: "generate_meme", arguments: args });
const quote = JSON.parse(quoteResult.content.find((c) => c.type === "text").text);
console.log("Quote:", quote);

const connection = new Connection("https://api.devnet.solana.com", "confirmed");
const lamports = Math.round(Number(quote.price) * 1e9);
const tx = new Transaction().add(
  SystemProgram.transfer({ fromPubkey: agent.publicKey, toPubkey: new PublicKey(quote.receiver), lamports }),
  new TransactionInstruction({ keys: [], programId: MEMO_PROGRAM_ID, data: Buffer.from(`x402:${quote.reference}`, "utf8") })
);
const txSig = await sendAndConfirmTransaction(connection, tx, [agent]);
console.log("Paid:", txSig, `https://explorer.solana.com/tx/${txSig}?cluster=devnet`);

const paidResult = await client.callTool({
  name: "generate_meme",
  arguments: { ...args, payment: { tx_sig: txSig, reference: quote.reference } }
});
const imageBlock = paidResult.content.find((c) => c.type === "image");
if (!imageBlock) {
  console.error("No image returned:", JSON.stringify(paidResult, null, 2));
  process.exit(1);
}
writeFileSync("smoke-test-paid-output.png", Buffer.from(imageBlock.data, "base64"));
console.log("Saved smoke-test-paid-output.png:", paidResult.content.find((c) => c.type === "text")?.text);
await client.close();
