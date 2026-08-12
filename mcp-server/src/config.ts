import "dotenv/config";
import { PublicKey } from "@solana/web3.js";

function requireEnv(name: string): string {
  const v = process.env[name];
  if (!v) throw new Error(`Missing required env var: ${name}`);
  return v;
}

export const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL ?? "http://localhost:8000";
export const PORT = Number(process.env.PORT ?? 3000);
export const HOST = process.env.HOST ?? "127.0.0.1";
export const AUTH_PROVIDER = process.env.AUTH_PROVIDER ?? "none";
export const SOLANA_RPC_URL = process.env.SOLANA_RPC_URL ?? "https://api.devnet.solana.com";
export const PRICE_SOL = process.env.PRICE_SOL ?? "0.001";
export const BASE_URL = process.env.BASE_URL ?? `http://localhost:${process.env.PORT ?? 3000}`;

export const RECEIVER_PUBKEY = requireEnv("RECEIVER_PUBKEY");
new PublicKey(RECEIVER_PUBKEY);
