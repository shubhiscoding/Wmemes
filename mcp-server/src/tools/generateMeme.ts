import { z } from "zod";
import { pickTemplate } from "../templates.js";
import { renderMeme } from "../renderClient.js";

export const generateMemeConfig = {
  description: "Generate an on-brand meme using a proven, recognizable template.",
  inputSchema: {
    brand_context: z.string().min(1).max(2000),
    platform: z.enum(["x", "instagram", "linkedin", "generic"]).optional(),
    template_id: z.string().optional()
  }
};

export async function generateMemeHandler(
  { brand_context, template_id }: { brand_context: string; platform?: string; template_id?: string }
) {
  const templateId = pickTemplate(template_id);
  const pngBuffer = await renderMeme(templateId, brand_context);
  return {
    content: [
      { type: "image" as const, data: pngBuffer.toString("base64"), mimeType: "image/png" },
      { type: "text" as const, text: `template: ${templateId}` }
    ]
  };
}
