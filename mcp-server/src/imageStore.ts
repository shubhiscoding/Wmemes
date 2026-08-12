import { randomBytes } from "node:crypto";

interface StoredImage {
  buffer: Buffer;
  createdAt: number;
}

const store = new Map<string, StoredImage>();
const TTL_MS = 24 * 60 * 60 * 1000; // 24 hours

function generateId(): string {
  return randomBytes(8).toString("hex");
}

function cleanup() {
  const now = Date.now();
  for (const [id, img] of store.entries()) {
    if (now - img.createdAt > TTL_MS) {
      store.delete(id);
    }
  }
}

// Cleanup every hour
setInterval(cleanup, 60 * 60 * 1000);

export function storeImage(buffer: Buffer): string {
  const id = generateId();
  store.set(id, { buffer, createdAt: Date.now() });
  return id;
}

export function getImage(id: string): Buffer | null {
  const img = store.get(id);
  if (!img) return null;
  return img.buffer;
}
