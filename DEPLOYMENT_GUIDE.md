# Deployment Guide - IGCSE Computer Science Chapter Sorter

## Quick Deployment Options

### Option 1: Railway (Easiest - Both Frontend + Backend)

**Steps:**
1. Go to [railway.app](https://railway.app) and sign up with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your `igcse_chapter_sorter_live` repository
4. Railway will auto-detect:
   - Backend (Python/FastAPI)
   - Frontend (Node.js/Vite)
5. Click "Deploy"
6. Wait for deployment (~2-3 minutes)
7. You'll get a public URL like `https://your-app.railway.app`

**After Deployment:**
- Update `frontend/.env.production` with your Railway backend URL
- Redeploy frontend

**Cost:** Free tier available, then $5/month

---

### Option 2: Render (Backend) + Vercel (Frontend)

#### Step 1: Deploy Backend to Render

1. Go to [render.com](https://render.com) and sign up
2. Click "New +" → "Web Service"
3. Connect your GitHub repository
4. Configure:
   - **Name:** `igcse-backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Click "Create Web Service"
6. Wait for deployment (~2 minutes)
7. Copy your backend URL (e.g., `https://igcse-backend.onrender.com`)

#### Step 2: Deploy Frontend to Vercel

1. Go to [vercel.com](https://vercel.com) and sign up
2. Click "Add New Project" → "Import Git Repository"
3. Select your repository
4. Configure:
   - **Framework Preset:** Vite
   - **Root Directory:** `frontend`
   - **Environment Variables:**
     - `VITE_API_URL`: `https://your-backend-url.onrender.com`
5. Click "Deploy"
6. Wait for deployment (~1 minute)
7. Copy your frontend URL

**Cost:** Both have free tiers

---

### Option 3: ngrok (Temporary Sharing)

**For quick testing only (not permanent):**

1. Install ngrok:
   ```bash
   brew install ngrok  # Mac
   ```

2. Start your backend:
   ```bash
   cd backend
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. In another terminal, run ngrok:
   ```bash
   ngrok http 8000
   ```

4. Copy the ngrok URL (e.g., `https://abc123.ngrok.io`)

5. Update frontend to use ngrok URL temporarily

**Note:** ngrok URL changes every time you restart it. Not suitable for permanent sharing.

---

## Pre-Deployment Checklist

- [ ] Push code to GitHub
- [ ] Ensure `backend/requirements.txt` exists
- [ ] Ensure `frontend/package.json` exists
- [ ] Test locally: `npm run dev` (frontend) + `uvicorn app.main:app` (backend)
- [ ] Update frontend API URL for production

---

## GitHub Setup

If you haven't pushed to GitHub yet:

```bash
cd /Users/waliurrahaman/Downloads/igcse_chapter_sorter_live
git init
git add .
git commit -m "Initial commit - IGCSE Chapter Sorter"
git remote add origin https://github.com/YOUR_USERNAME/igcse-chapter-sorter.git
git branch -M main
git push -u origin main
```

---

## Environment Variables

**Frontend (.env.production):**
```
VITE_API_URL=https://your-backend-url.onrender.com
```

**Backend (Render/Railway):**
- No additional environment variables needed

---

## Troubleshooting

**Backend fails to deploy:**
- Check `requirements.txt` has all dependencies
- Ensure start command is correct
- Check Render/Railway logs

**Frontend can't connect to backend:**
- Verify `VITE_API_URL` is set correctly
- Check backend is running
- Check CORS settings in backend

**Images not loading:**
- Ensure images are in `frontend/public/`
- Check file paths in code

---

## Recommended: Railway

**Why Railway?**
- Handles both frontend and backend in one place
- Automatic networking between services
- Easy to use
- Good free tier

**Steps:**
1. Go to railway.app
2. Sign up with GitHub
3. Click "New Project"
4. Select your repo
5. Deploy

That's it! Railway handles the rest.
