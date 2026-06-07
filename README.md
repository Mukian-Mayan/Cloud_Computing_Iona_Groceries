# IONA — Fresh Fruits & Groceries (cloud-backed)

A responsive online grocery storefront with a small **Flask** backend. The
front end (HTML/CSS/React) is served by Flask, which also exposes a data API:
it reads the catalogue from a CSV file and records every order to a CSV file,
then computes frequently-bought products and store insights.

## Architecture
```
Browser (React SPA)  ──HTTP──►  Flask app on Render
                                 ├─ serves index.html + /contents images
                                 └─ /api/...  reads/writes CSV data files
```

## Run locally
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate     macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:8000

## API
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/products` | Catalogue (from `data/products.csv`) |
| POST | `/api/orders` | Record a checkout to `data/orders.csv` |
| GET | `/api/orders` | List recorded orders |
| GET | `/api/analytics` | Total orders, revenue, top products |
| GET | `/api/popular` | Frequently-purchased products |
| GET/POST | `/api/preferences` | Shop preferences (JSON) |

## Editing the catalogue
Open `data/products.csv` and add or change rows — columns are
`id,name,price,cat,tint,img,blurb`. Put new images in `contents/` and point
`img` at them (e.g. `contents/mango.png`). No code changes needed.

## Deploy to Render (one web service)
1. Push this folder to GitHub.
2. Render → New + → **Web Service** → connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Deploy. The single URL serves the site **and** the API.

> Note: Render's free tier has an ephemeral filesystem, so `orders.csv` resets
> when the service restarts. Fine for a demo; for permanent storage attach a
> Render disk or a managed database.
