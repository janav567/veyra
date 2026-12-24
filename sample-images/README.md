# VEYRA Sample Garment Images

This folder holds committed placeholder images for the 20 seeded upper-body
garments (`shirt`, `kurta` / `ethnic_wear`, `jacket`).

Replacing a placeholder with a real photo:
- Add a `.jpg`, `.jpeg`, `.png`, or `.webp` file matching the garment slug
  (for example, `seed-garment-01.jpg`) or category (`shirt.jpg`, `kurta.jpg`,
  `jacket.jpg`).
- `backend/app/database/seed.py` automatically prefers real raster photos over
  the `.svg` placeholders when present.
