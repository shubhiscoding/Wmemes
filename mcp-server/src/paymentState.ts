import { createInMemoryQuoteStore, createInMemoryReplayStore } from "@x402/payment-middleware";

export const quoteStore = createInMemoryQuoteStore();
export const replayStore = createInMemoryReplayStore();
