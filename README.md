# Qwen Image Edit (fal.ai) – Python Project

This project integrates fal.ai's Qwen Image Edit API. It supports:
- Editing a public image URL (basic script)
- Editing a local image by uploading to fal.ai and saving results (advanced)
- A FastAPI server exposing a REST endpoint
- Batch processing of multiple local images

## Requirements
- Python 3.10+
- fal.ai account and API key (FAL_KEY)

## Setup
1) Open the project folder.
2) Create/activate a virtual environment.
```powershell
# Windows PowerShell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
3) Ensure `.env` exists with your key:
```
FAL_KEY=your_fal_key_here
```
4) Install dependencies:
```powershell
pip install -r requirements.txt
```

## Files
- `qwen_edit_basic.py` – Edit from a public image URL
- `qwen_edit_advanced.py` – Edit from a local file, save output, retry logic
- `api_server.py` – FastAPI app with `/edit-image` endpoint
- `batch_processor.py` – Batch local edits using ThreadPoolExecutor
- `.env` – Contains `FAL_KEY` (not committed)
- `.gitignore` – Ignores `.env`, caches, and build artifacts

## Usage
### 1) Basic URL Edit
```powershell
python qwen_edit_basic.py
```
- Edits an example public image URL and prints the edited image URL and dimensions.

### 2) Local File Edit (Advanced)
```powershell
python qwen_edit_advanced.py
```
- Uploads `image.jpg` (in project root), edits, downloads, and saves to `output.png`.
- Progress messages are printed.

Or import and call directly:
```python
from qwen_edit_advanced import edit_local_image

edit_local_image(
    image_path="input.jpg",
    prompt="Change the background to a sunset beach scene",
    save_path="output.png",
)
```

### 3) FastAPI Server
Start:
```powershell
uvicorn api_server:app --reload
```
Docs:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI JSON: http://127.0.0.1:8000/openapi.json

Endpoints:
- `GET /` – Service info
- `GET /health` – Key loaded check
- `POST /edit-image` – Upload image + prompt, returns `edited_image_url`

Example (PowerShell):
```powershell
curl -X POST "http://localhost:8000/edit-image" `
  -F "file=@input.jpg" `
  -F "prompt=Add dramatic sunset lighting"
```

### 4) Batch Processing
```powershell
python batch_processor.py
```
- Processes a predefined list of images with prompts in parallel (max 3 workers).

## Parameters
Common optional parameters (defaults shown):
- `num_inference_steps` (int, default 30, range 10–50): quality vs. speed.
- `guidance_scale` (float, default 4.0, ~2–8): adherence to prompt.
- `strength` (float, default 0.94, 0–1): degree of change (lower preserves more).
- `seed` (int or None, default 42): reproducibility. Omit for randomness.
- `enable_safety_checker` (bool, default true): keep enabled.
- `output_format` ("png"): output format.
- `num_images` (int, default 1): number of results (basic script).

Presets:
- Subtle: steps=25, guidance=3.0, strength=0.5
- Balanced: steps=30, guidance=4.0, strength=0.7
- Strong: steps=40, guidance=5.0, strength=0.9

## Error Handling & Validation
- `.env` key check on startup; clear error if missing
- Validate file exists, type (jpg/jpeg/png), and size (<10MB)
- Retry on network errors with exponential backoff (advanced script)
- Proper temp file cleanup in API endpoint
- Clear HTTP errors (400 for validation, 500/502 for server/network)

## Troubleshooting
- DNS error: `[Errno 11001] getaddrinfo failed`
  - Check DNS: `Resolve-DnsName api.fal.ai`
  - Test fetch: `curl https://api.fal.ai -UseBasicParsing`
  - Python test: `python -c "import socket; print(socket.gethostbyname('api.fal.ai'))"`
  - If on VPN/proxy, disconnect or configure `HTTP(S)_PROXY`
  - Flush: `ipconfig /flushdns`
- Auth error: Ensure `.env` contains a valid `FAL_KEY` and `load_dotenv()` is called.
- 400/Validation: Confirm image type and size; ensure `prompt` is non-empty.

## Testing Checklist
- .env loads ✓
- Basic edit with URL ✓
- Local image edit ✓
- FastAPI `/edit-image` with curl ✓
- Batch processing 3 images ✓
- Invalid file error ✓
- Retry logic on network failure ✓
- Temp file cleanup ✓
- Different steps/guidance tested ✓

## License
MIT
