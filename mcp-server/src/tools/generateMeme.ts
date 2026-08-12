import { z } from "zod";
import { createQuote, isQuoteExpired, priceInSol, verifyPayment } from "@x402/payment-middleware";
import { pickTemplate } from "../templates.js";
import { renderMeme } from "../renderClient.js";
import { quoteStore, replayStore } from "../paymentState.js";
import { storeImage } from "../imageStore.js";
import { SOLANA_RPC_URL, RECEIVER_PUBKEY, PRICE_SOL, BASE_URL } from "../config.js";

export const generateMemeConfig = {
  description:
    "Generate an on-brand meme using a proven, recognizable template. Call once without `payment` to get a price quote; pay it on Solana; call again with `payment` to receive the image.",
  inputSchema: {
    brand_context: z.string().min(1).max(2000),
    platform: z.enum(["x", "instagram", "linkedin", "generic"]).optional(),
    template_id: z.string().optional(),
    payment: z.object({ tx_sig: z.string(), reference: z.string() }).optional()
  }
};

export async function generateMemeHandler(
  { brand_context, template_id, payment }: {
    brand_context: string;
    platform?: string;
    template_id?: string;
    payment?: { tx_sig: string; reference: string };
  }
) {
  if (!payment) {
    const quote = createQuote({
      endpoint: "generate_meme",
      method: "MCP",
      pricing: priceInSol(Number(PRICE_SOL)),
      receiverPubkey: RECEIVER_PUBKEY
    });
    quoteStore.set(quote.reference, quote);
    return {
      content: [{
        type: "text" as const,
        text: JSON.stringify({
          status: "payment_required",
          price: quote.price,
          token: quote.token,
          receiver: quote.receiver,
          reference: quote.reference,
          expiresAt: quote.expiresAt
        })
      }]
    };
  }

  const quote = quoteStore.get(payment.reference);
  if (!quote) {
    return { isError: true, content: [{ type: "text" as const, text: "Unknown payment reference." }] };
  }
  if (isQuoteExpired(quote, new Date())) {
    quoteStore.delete(payment.reference);
    return { isError: true, content: [{ type: "text" as const, text: "Quote expired. Call again without payment to get a fresh quote." }] };
  }
  if (replayStore.has(payment.tx_sig)) {
    return { isError: true, content: [{ type: "text" as const, text: "Transaction already used." }] };
  }

  let result;
  try {
    result = await verifyPayment({
      rpcUrl: SOLANA_RPC_URL,
      receiverPubkey: RECEIVER_PUBKEY,
      input: { quote, txSig: payment.tx_sig }
    });
  } catch (err) {
    return { isError: true, content: [{ type: "text" as const, text: `Payment verification failed: ${err instanceof Error ? err.message : String(err)}` }] };
  }
  if (!result.ok) {
    return { isError: true, content: [{ type: "text" as const, text: `Payment verification failed: ${result.reason}` }] };
  }

  replayStore.add(payment.tx_sig);
  quoteStore.delete(payment.reference);

  const templateId = pickTemplate(template_id);
  const pngBuffer = await renderMeme(templateId, brand_context);
  const imageId = storeImage(pngBuffer);
  const downloadUrl = `${BASE_URL}/meme/${imageId}`;

  return {
    content: [
      { type: "image" as const, data: pngBuffer.toString("base64"), mimeType: "image/png" },
      { type: "text" as const, text: `template: ${templateId}\nDownload: ${downloadUrl}` }
    ]
  };
}
