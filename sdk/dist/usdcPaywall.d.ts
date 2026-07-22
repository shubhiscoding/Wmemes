import type { RequestHandler } from "express";
import type { UsdcPaywallOptions, UsdcRouteConfig, PriceConfig } from "./types.js";
export declare function priceInUsdc(amount: number): PriceConfig;
export declare function usdcPaywall(routes: Record<string, UsdcRouteConfig>, receiverAddress: string, rpcUrl: string, opts?: UsdcPaywallOptions): RequestHandler;
//# sourceMappingURL=usdcPaywall.d.ts.map