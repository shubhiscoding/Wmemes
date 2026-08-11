import { AUTH_PROVIDER } from "./config.js";

// Attaches whatever headers are needed to authenticate a call to an internal
// service (e.g. render-service). Swap providers by adding a case here and
// setting AUTH_PROVIDER — nothing outside this file needs to change.
export async function getServiceAuthHeaders(targetUrl: string): Promise<Record<string, string>> {
  switch (AUTH_PROVIDER) {
    case "gcp": {
      const { GoogleAuth } = await import("google-auth-library");
      const auth = new GoogleAuth();
      const client = await auth.getIdTokenClient(targetUrl);
      return await client.getRequestHeaders();
    }
    case "none":
    default:
      return {};
  }
}
