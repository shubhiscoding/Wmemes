import type { Request, Response, NextFunction } from "express";
import type { PaymentMiddlewareOptions } from "./types.js";
export declare function paymentMiddleware(options: PaymentMiddlewareOptions): (req: Request, res: Response, next: NextFunction) => Promise<void | Response<any, Record<string, any>>>;
//# sourceMappingURL=expressMiddleware.d.ts.map