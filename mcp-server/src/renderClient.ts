import { RENDER_SERVICE_URL } from "./config.js";
import { getServiceAuthHeaders } from "./serviceAuth.js";

export async function renderMeme(templateId: string, brandContext: string): Promise<Buffer> {
  const authHeaders = await getServiceAuthHeaders(RENDER_SERVICE_URL);
  const res = await fetch(`${RENDER_SERVICE_URL}/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders },
    body: JSON.stringify({ template_name: templateId, brand_context: brandContext })
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`render-service ${res.status}: ${body}`);
  }
  return Buffer.from(await res.arrayBuffer());
}
