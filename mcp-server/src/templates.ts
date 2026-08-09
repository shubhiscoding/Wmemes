export const TEMPLATE_IDS = ["Catlin-Tucker-Meme-300x198", "images", "Yoda_meme"] as const;
export type TemplateId = typeof TEMPLATE_IDS[number];

let rrIndex = 0;

export function pickTemplate(templateId?: string): TemplateId {
  if (templateId && (TEMPLATE_IDS as readonly string[]).includes(templateId)) {
    return templateId as TemplateId;
  }
  const picked = TEMPLATE_IDS[rrIndex % TEMPLATE_IDS.length];
  rrIndex++;
  return picked;
}
