import { SOL_TOKEN_NAME } from "./constants.js";
import { paymentMiddleware } from "./expressMiddleware.js";
import type { PaymentMiddlewareOptions, PriceConfig } from "./types.js";

export function priceInSol(amount: number): PriceConfig {
  return {
    price: String(amount),
    token: SOL_TOKEN_NAME
  };
}

export function solPaywall(
  receiverPubkey: string,
  rpcUrl: string,
  routes: Record<string, PriceConfig>,
  options?: Omit<PaymentMiddlewareOptions, "routes" | "receiverPubkey" | "rpcUrl">
) {
  return paymentMiddleware({
    receiverPubkey,
    rpcUrl,
    routes,
    ...options
  });
}
