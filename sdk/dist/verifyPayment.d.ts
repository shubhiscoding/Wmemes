import type { PaymentVerificationResult, VerifyPaymentInput } from "./types.js";
export declare function verifyPayment(params: {
    rpcUrl: string;
    receiverAddress: string;
    tokenAddress: string;
    requireMemoReference?: boolean;
    input: VerifyPaymentInput;
}): Promise<PaymentVerificationResult>;
//# sourceMappingURL=verifyPayment.d.ts.map