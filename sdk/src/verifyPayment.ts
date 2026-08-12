import { Connection, PublicKey } from "@solana/web3.js";
import type { PaymentVerificationResult, VerifyPaymentInput } from "./types.js";

const MemoProgramId = new PublicKey("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr");
const SystemProgramId = new PublicKey("11111111111111111111111111111111");

function decimalToBaseUnits(value: string, decimals: number): bigint {
  const trimmed = value.trim();
  if (!trimmed) throw new Error("Invalid price");
  const neg = trimmed.startsWith("-");
  if (neg) throw new Error("Invalid price");
  const [wholeRaw, fracRaw = ""] = trimmed.split(".");
  const wholePart = wholeRaw && wholeRaw.length > 0 ? wholeRaw : "0";
  if (!/^\d+$/.test(wholePart)) throw new Error("Invalid price");
  if (fracRaw && !/^\d+$/.test(fracRaw)) throw new Error("Invalid price");
  const whole = BigInt(wholePart);
  const fracPadded = (fracRaw + "0".repeat(decimals)).slice(0, decimals);
  const frac = fracPadded ? BigInt(fracPadded) : 0n;
  return whole * 10n ** BigInt(decimals) + frac;
}

function extractMemoReference(tx: Awaited<ReturnType<Connection["getParsedTransaction"]>>): string[] {
  if (!tx) return [];
  const refs: string[] = [];
  const memoProgramBase58 = MemoProgramId.toBase58();
  const scan = (ix: any) => {
    const progId = ix?.programId;
    const isMemoProg = progId?.equals?.(MemoProgramId) || progId === memoProgramBase58;
    if (!isMemoProg) return;
    const parsed = ix.parsed;
    if (typeof parsed === "string") refs.push(parsed);
    else if (typeof parsed?.info === "string") refs.push(parsed.info);
  };
  for (const ix of tx.transaction.message.instructions) scan(ix as any);
  for (const inner of tx.meta?.innerInstructions ?? []) {
    for (const ix of inner.instructions ?? []) scan(ix as any);
  }
  return refs;
}

export async function verifyPayment(params: {
  rpcUrl: string;
  commitment?: "confirmed" | "finalized";
  receiverPubkey: string;
  requireMemoReference?: boolean;
  input: VerifyPaymentInput;
}): Promise<PaymentVerificationResult> {
  const commitment = params.commitment ?? "confirmed";
  const receiver = new PublicKey(params.receiverPubkey);

  const txSig = params.input.txSig;
  const quote = params.input.quote;

  const connection = new Connection(params.rpcUrl, commitment);

  const parsedTx = await connection.getParsedTransaction(txSig, {
    commitment,
    maxSupportedTransactionVersion: 0
  });
  if (!parsedTx) return { ok: false, reason: "Transaction not found", txSig };
  if (parsedTx.meta?.err) return { ok: false, reason: "Transaction failed", txSig };

  const nowMs = Date.now();
  const expMs = Date.parse(quote.expiresAt);
  if (!Number.isFinite(expMs) || nowMs > expMs) return { ok: false, reason: "Quote expired", txSig };

  const requiredLamports = decimalToBaseUnits(quote.price, 9);

  let paidLamports = 0n;
  const scanSystemTransferIx = (ix: any): bigint => {
    if (!ix?.programId?.equals?.(SystemProgramId)) return 0n;
    const parsed = ix.parsed;
    if (!parsed || parsed.type !== "transfer") return 0n;
    const info = parsed.info;
    if (!info || info.destination !== receiver.toBase58()) return 0n;
    try { return BigInt(info.lamports); } catch { return 0n; }
  };

  for (const ix of parsedTx.transaction.message.instructions)
    paidLamports += scanSystemTransferIx(ix as any);
  for (const inner of parsedTx.meta?.innerInstructions ?? []) {
    for (const ix of inner.instructions ?? []) paidLamports += scanSystemTransferIx(ix as any);
  }

  if (paidLamports < requiredLamports) {
    return { ok: false, reason: "Insufficient payment amount", txSig };
  }

  const requireMemo = params.requireMemoReference ?? true;
  if (requireMemo) {
    const expected = `x402:${quote.reference}`;
    const found = extractMemoReference(parsedTx).some((s) => s === expected);
    if (!found) return { ok: false, reason: "Missing memo reference", txSig };
  }

  return { ok: true, txSig };
}
