from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from generate import generate_meme

app = FastAPI()

VALID_TEMPLATES = {"Catlin-Tucker-Meme-300x198", "images", "Yoda_meme"}


class GenerateRequest(BaseModel):
    template_name: str
    brand_context: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate")
def generate(req: GenerateRequest):
    if req.template_name not in VALID_TEMPLATES:
        raise HTTPException(404, f"Unknown template: {req.template_name}")
    try:
        out_path = generate_meme(req.template_name, req.brand_context)
    except Exception as e:
        raise HTTPException(502, f"Render failed: {e}")
    return Response(content=out_path.read_bytes(), media_type="image/png")
