# KYC Light

A minimal FastAPI service for ingesting basic identity verification artifacts and returning structured fields with simple validation flags. This MVP parses mock text-based uploads and is ready to be extended with OCR or vendor integrations.

## Features
- Accepts front/back ID scans and optional selfie via `POST /kyc/verify`
- Extracts coarse structured data (name, DOB, address, license number, expiration)
- Computes lightweight validation flags (expiry, legibility, issuing state heuristics)
- Ships a `/demo` dashboard for quick manual verification flows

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
3. Exercise the endpoint with `curl`:
   ```bash
   curl -X POST \
     -F "front=@tests/data/front-id.txt" \
     http://127.0.0.1:8000/kyc/verify
   ```

## Demo Dashboard
1. Start the dev server as shown above.
2. Open `http://127.0.0.1:8000/demo` in a browser.
3. Upload the sample fixture at `tests/data/front-id.txt` (or your own mock OCR text) and optionally add back/selfie files.
4. Review the extracted fields, validation badges, and raw response rendered on the page.

### Sample Assets
- `tests/data/license-jane-front.png` and `tests/data/license-john-front.png` – synthetic ID fronts with readable overlays.
- `tests/data/license-generic-back.png` – stylised back of license artwork.
- `tests/data/selfie-jane.png`, `tests/data/selfie-john.png`, `tests/data/selfie-random.png` – cartoon placeholder selfies for matching/non-matching scenarios.

> Note: The current extractor only reads structured data from text uploads (e.g. `front-id.txt`). The PNG assets are for UI demos until OCR is integrated.

## Testing
Run the test suite with:
```bash
pytest
```

## Next Steps
- Replace text parsing stub with production-grade OCR
- Extend validation to include watchlist checks and document tamper signals
- Persist verification attempts and expose lender-facing dashboards
