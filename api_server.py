"""
Qwen Image Edit API Server

Setup:

Ensure .env file exists with FAL_KEY

Install dependencies: pip install -r requirements.txt

Run server: uvicorn api_server:app --reload

Test with curl:
curl -X POST "http://localhost:8000/edit-image" ^
  -F "file=@input.jpg" ^
  -F "prompt=Add dramatic sunset lighting"
"""

import os
import tempfile
from typing import Optional

import fal_client
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


load_dotenv()

app = FastAPI(title="Qwen Image Edit API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _ensure_fal_key_loaded() -> None:
    if not os.getenv("FAL_KEY"):
        raise RuntimeError("FAL_KEY not found in environment; ensure it is set in your .env file")


@app.on_event("startup")
async def startup_event() -> None:
    _ensure_fal_key_loaded()
    print("✓ FAL_KEY loaded successfully")


@app.get("/")
async def root() -> dict:
    return {"service": "Qwen Image Edit API", "endpoints": ["/edit-image", "/health"]}


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "fal_key_present": bool(os.getenv("FAL_KEY"))}


def _validate_image_filename(filename: str) -> None:
    allowed_ext = {".jpg", ".jpeg", ".png"}
    _, ext = os.path.splitext(filename.lower())
    if ext not in allowed_ext:
        raise HTTPException(status_code=400, detail="Only jpg, jpeg, png files are supported")


@app.post("/edit-image")
async def edit_image(
    file: UploadFile = File(...),
    prompt: str = Form(...),
    num_inference_steps: int = Form(30),
    guidance_scale: float = Form(4.0),
    strength: float = Form(0.94),
    seed: Optional[int] = Form(42),
    enable_safety_checker: bool = Form(True),
    output_format: str = Form("png"),
):
    _ensure_fal_key_loaded()

    if not prompt or not prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt is required")

    _validate_image_filename(file.filename or "uploaded_image")

    tmp_dir = tempfile.mkdtemp(prefix="qwen_edit_")
    tmp_path = os.path.join(tmp_dir, file.filename or "image.png")

    try:
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File size must be less than 10MB")

        with open(tmp_path, "wb") as f:
            f.write(content)

        print(f"Uploading image: {file.filename}")
        image_url = fal_client.upload_file(tmp_path)
        print(f"Image uploaded to: {image_url}")

        print(f"Processing edit with prompt: {prompt}")
        result = fal_client.subscribe(
            "fal-ai/qwen-image-edit/image-to-image",
            arguments={
                "image_url": image_url,
                "prompt": prompt,
                "num_inference_steps": num_inference_steps,
                "guidance_scale": guidance_scale,
                "strength": strength,
                **({"seed": seed} if seed is not None else {}),
                "enable_safety_checker": enable_safety_checker,
                "output_format": output_format,
            },
            with_logs=True,
        )

        edited_url = result["images"][0]["url"]
        print(f"Edit complete! Download URL: {edited_url}")

        return JSONResponse(
            content={
                "edited_image_url": edited_url,
                "width": result.get("images")[0].get("width", None),
                "height": result.get("images")[0].get("height", None),
            }
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - surface errors
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            if os.path.isdir(tmp_dir):
                os.rmdir(tmp_dir)
        except Exception:
            pass


