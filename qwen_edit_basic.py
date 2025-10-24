import os
from typing import Dict, Any

import fal_client
import requests
from PIL import Image
from io import BytesIO
from dotenv import load_dotenv


load_dotenv()


def _ensure_fal_key_loaded() -> None:
    """Raise a clear error if FAL_KEY is not loaded from the environment."""
    if not os.getenv("FAL_KEY"):
        raise RuntimeError("FAL_KEY not found in environment; ensure it is set in your .env file")


def edit_image_from_url(
    image_url: str,
    prompt: str,
    *,
    num_inference_steps: int = 30,
    guidance_scale: float = 4.0,
    strength: float = 0.94,
    seed: int | None = 42,
    enable_safety_checker: bool = True,
    output_format: str = "png",
    num_images: int = 1,
) -> Dict[str, Any]:
    """
    Edit an image provided by a public URL using fal.ai's Qwen Image Edit model.

    Parameters:
        image_url: Publicly accessible URL of the input image.
        prompt: Text description of the desired edit.
        num_inference_steps: Number of inference steps (10-50).
        guidance_scale: Controls adherence to the prompt (1-10).
        strength: How much to change from the original (0-1).
        seed: Random seed for reproducibility. Use None for random.
        enable_safety_checker: Whether to enable model safety checker.
        output_format: Output image format, e.g., "png".
        num_images: Number of images to generate.

    Returns:
        A dictionary containing the edited image URL and basic metadata.
    """
    _ensure_fal_key_loaded()
    print("✓ FAL_KEY loaded successfully")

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
            "num_images": num_images,
        },
        with_logs=True,
    )

    edited_url: str = result["images"][0]["url"]
    print(f"Edit complete! Download URL: {edited_url}")

    # Fetch once to report dimensions for the user
    response = requests.get(edited_url, timeout=60)
    response.raise_for_status()
    image = Image.open(BytesIO(response.content))
    width, height = image.size
    print(f"Edited image dimensions: {width}x{height}")

    return {
        "edited_image_url": edited_url,
        "width": width,
        "height": height,
    }


if __name__ == "__main__":
    # Example usage with a public image URL
    demo = edit_image_from_url(
        image_url="https://images.unsplash.com/photo-1517960413843-0aee8e2b3285",
        prompt="Change the red car to blue",
    )
    print(f"Edited image URL: {demo['edited_image_url']}")

