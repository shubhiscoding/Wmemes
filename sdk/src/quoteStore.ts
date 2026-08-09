import type { PaymentQuote } from "./types.js";

export type QuoteStore = {
  get(reference: string): PaymentQuote | undefined;
  set(reference: string, quote: PaymentQuote): void;
  delete(reference: string): void;
};

export function createInMemoryQuoteStore(): QuoteStore {
  const m = new Map<string, PaymentQuote>();
  return {
    get(reference) {
      return m.get(reference);
    },
    set(reference, quote) {
      m.set(reference, quote);
    },
    delete(reference) {
      m.delete(reference);
    }
  };
}
