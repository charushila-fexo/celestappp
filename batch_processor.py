import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Tuple, Dict

from dotenv import load_dotenv

from qwen_edit_advanced import edit_local_image


load_dotenv()


def _ensure_fal_key_loaded() -> None:
    if not os.getenv("FAL_KEY"):
        raise RuntimeError("FAL_KEY not found in environment; ensure it is set in your .env file")


def edit_single_image(image_info: Tuple[str, str]) -> Dict[str, str]:
    """
    Edit a single image given (image_path, prompt).

    Returns dict with: input, output_path, error (optional).
    """
    image_path, prompt = image_info
    try:
        output_name = os.path.splitext(os.path.basename(image_path))[0] + "_edited.png"
        output_path = edit_local_image(image_path=image_path, prompt=prompt, save_path=output_name)
        return {"input": image_path, "output_path": output_path}
    except Exception as exc:  # noqa: BLE001 - propagate errors to caller in aggregate form
        return {"input": image_path, "error": str(exc)}


def batch_edit_images(image_prompts: List[Tuple[str, str]], max_workers: int = 3) -> List[Dict[str, str]]:
    """
    Batch process multiple images using a thread pool.
    Limits workers to respect service rate limits.
    """
    _ensure_fal_key_loaded()
    print(f"Processing {len(image_prompts)} images...")

    results: List[Dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_item = {executor.submit(edit_single_image, item): item for item in image_prompts}
        for future in as_completed(future_to_item):
            result = future.result()
            if "error" in result:
                print(f"✗ {result['input']}: {result['error']}")
            else:
                print(f"✓ {result['input']} -> {result['output_path']}")
            results.append(result)
    return results


if __name__ == "__main__":
    images = [
        ("photo1.jpg", "Make it look vintage"),
        ("photo2.jpg", "Change to black and white"),
        ("photo3.jpg", "Add golden hour lighting"),
    ]
    batch_edit_images(images)


