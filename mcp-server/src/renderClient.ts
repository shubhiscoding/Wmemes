import { RENDER_SERVICE_URL } from "./config.js";

export async function renderMeme(templateId: string, brandContext: string): Promise<Buffer> {
  const res = await fetch(`${RENDER_SERVICE_URL}/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ template_name: templateId, brand_context: brandContext })
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`render-service ${res.status}: ${body}`);
  }
  return Buffer.from(await res.arrayBuffer());
}
