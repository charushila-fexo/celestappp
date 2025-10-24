import os
import time
from io import BytesIO
from typing import Dict

import fal_client
import requests
from PIL import Image
from dotenv import load_dotenv


load_dotenv()


def _ensure_fal_key_loaded() -> None:
    if not os.getenv("FAL_KEY"):
        raise RuntimeError("FAL_KEY not found in environment; ensure it is set in your .env file")


def _validate_local_image(image_path: str) -> None:
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")
    allowed_ext = {".jpg", ".jpeg", ".png"}
    _, ext = os.path.splitext(image_path.lower())
    if ext not in allowed_ext:
        raise ValueError("Only jpg, jpeg, png files are supported")
    size_bytes = os.path.getsize(image_path)
    if size_bytes > 10 * 1024 * 1024:
        raise ValueError("File size must be less than 10MB")


def edit_local_image(
    image_path: str,
    prompt: str,
    save_path: str = "output.png",
    *,
    num_inference_steps: int = 30,
    guidance_scale: float = 4.0,
    strength: float = 0.94,
    seed: int | None = 42,
    enable_safety_checker: bool = True,
    output_format: str = "png",
) -> str:
    """
    Edit a local image file and save the result to disk.

    Returns:
        The path to the saved edited image.
    """
    _ensure_fal_key_loaded()
    print("✓ FAL_KEY loaded successfully")

    _validate_local_image(image_path)

    print(f"Uploading image: {os.path.basename(image_path)}")
    image_url = fal_client.upload_file(image_path)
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

    edited_url: str = result["images"][0]["url"]
    print(f"Edit complete! Download URL: {edited_url}")

    response = requests.get(edited_url, timeout=120)
    response.raise_for_status()
    edited_image = Image.open(BytesIO(response.content))

    os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
    edited_image.save(save_path)
    print(f"Saved to: {save_path}")
    return save_path


def edit_with_retry(image_path: str, prompt: str, max_retries: int = 3) -> Dict[str, str]:
    """
    Run edit with exponential backoff on network errors during download.

    Returns a dict with keys: input, output_path, last_error (optional).
    """
    from requests.exceptions import RequestException

    attempt = 0
    while True:
        try:
            output_path = edit_local_image(image_path=image_path, prompt=prompt)
            return {"input": image_path, "output_path": output_path}
        except RequestException as error:
            if attempt >= max_retries - 1:
                print(f"Error after {max_retries} attempts: {error}")
                raise
            sleep_seconds = 2 ** attempt
            print(f"Network error: {error}. Retrying in {sleep_seconds}s...")
            time.sleep(sleep_seconds)
            attempt += 1


if __name__ == "__main__":
    result_path = edit_local_image(
        image_path=os.path.join(".", "image.jpg"),
        prompt="Change the background to a sunset beach scene",
        save_path="output.png",
    )
    print(f"✓ Successfully edited and saved to {result_path}")

