# Deployment Guide — RythuSetu AP

This project is packaged as a single-service FastAPI + PWA application (`backend/main.py` serves both `/api/*` and `frontend/`), making online deployment straightforward on any modern cloud host.

---

## Option 1: Deploy to Render (Recommended — Free Tier, 1-Click Blueprint)

1. Push this repository to a GitHub/GitLab repository.
2. Log in to [Render](https://render.com/) and click **New + -> Blueprint**.
3. Connect your repository. Render automatically detects `render.yaml` and configures:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Environment:** `PYTHON_VERSION=3.11.9`, `DATA_DIR=/tmp/rythusetu-data`
4. Click **Apply** and wait ~2 minutes for your live `https://*.onrender.com` URL.

---

## Option 2: Deploy with Docker (Railway, Fly.io, Google Cloud Run, AWS ECS)

Build and run the production container locally or on any container platform:

```bash
docker build -t rythusetu-ap .
docker run -p 8000:8000 -e DATA_DIR=/app/data rythusetu-ap
```

### Google Cloud Run Quick Deploy
```bash
gcloud run deploy rythusetu-ap \
  --source . \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated
```

---

## Option 3: Deploy to Vercel

`vercel.json` routes all incoming requests to `backend/main.py` using `@vercel/python`:

```bash
npm i -g vercel
vercel --prod
```
> **Note:** On serverless platforms like Vercel, `/tmp` is ephemeral across cold starts. For persistent multi-user bookings in production, swap SQLite in `backend/main.py` for Turso (libSQL), Supabase (PostgreSQL), or Neon.

---

## Post-Deployment Verification Checklist
1. Visit `https://<your-domain>/api/health` and confirm `{"status": "ok"}`.
2. Open `https://<your-domain>/` and verify the top-right badge switches to **Live SQLite API**.
3. Toggle **తెలుగు / English** and test creating a cold-storage booking in **My Bookings & Alerts**.
