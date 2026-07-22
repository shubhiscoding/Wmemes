import type { PaymentQuote, PriceConfig } from "./types.js";
export declare function createQuote(params: {
    endpoint: string;
    method: string;
    pricing: PriceConfig;
    receiverAddress: string;
    tokenAddress: string;
    ttlSeconds?: number;
    now?: Date;
}): PaymentQuote;
export declare function isQuoteExpired(quote: PaymentQuote, now: Date): boolean;
//# sourceMappingURL=quote.d.ts.map