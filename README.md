# KYC Light

A minimal FastAPI service for ingesting basic identity verification artifacts and returning structured fields with simple validation flags. The service now performs OCR with Tesseract to read photo IDs end-to-end.

## Features
- Accepts front/back ID scans and optional selfie via `POST /kyc/verify`
- Runs OCR on image uploads to extract name, DOB, address, license number, and expiration date
- Computes lightweight validation flags (expiry, legibility, issuing state heuristics)
- Ships a `/demo` dashboard for quick manual verification flows

## Prerequisites
- Python 3.12+
- [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) installed and accessible on `PATH`

## Getting Started
1. Create a virtual environment (example below uses `venv`):
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Run the API locally:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Exercise the endpoint with a sample ID (image or text):
   ```bash
   curl -X POST \
     -F "front=@tests/data/license-jane-front.png" \
     http://127.0.0.1:8000/kyc/verify
   ```

## Demo Dashboard
1. Start the dev server as shown above.
2. Open `http://127.0.0.1:8000/demo` in a browser.
3. Upload one of the sample fixtures in `tests/data/` to preview extraction results.
4. Review the extracted fields, validation badges, and raw response rendered on the page.

### Sample Assets
- `tests/data/license-jane-front.png` and `tests/data/license-john-front.png` – synthetic US ID fronts with OCR-friendly overlays.
- `tests/data/DL-Alberta-front-600x395.png` – stylised Canadian licence to exercise fallback parsing and province handling.
- `tests/data/Nevada-Driver-License-PSD-Template-V2-1-300x300.jpg` – high-noise sample useful for stress-testing OCR robustness.
- `tests/data/license-generic-back.png` – stylised back of license artwork.
- `tests/data/selfie-jane.png`, `tests/data/selfie-john.png`, `tests/data/selfie-random.png` – cartoon placeholder selfies for matching/non-matching scenarios.
- `tests/data/front-id.txt` – plain-text mock extracted output for comparison/testing.

## Testing
Run the test suite (skips OCR image tests if Tesseract is unavailable):
```bash
pytest
```

## Next Steps
- Extend validation to include watchlist checks and document tamper signals
- Persist verification attempts and expose lender-facing dashboards
- Add liveness checks for selfie comparisons
