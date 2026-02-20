# 🚀 Deploy Qnnex Network to Render.com (Free)
## Complete Step-by-Step Guide

This guide gets your Qnnex platform running on Render.com with a free PostgreSQL
database — completely replacing your Replit subscription.

---

## What You'll Get
- ✅ Public URL like `https://qnnex-network.onrender.com`
- ✅ Free PostgreSQL 1GB database
- ✅ Auto-deploy on every GitHub push
- ✅ HTTPS included automatically
- ✅ No credit card required

---

## STEP 1 — Push Code to GitHub

Render deploys from GitHub, so first get your code there.

### Option A: New Repository
1. Go to https://github.com/new
2. Create a repo named `qnnex-network` (private is fine)
3. On your computer, open a terminal in the project folder:

```bash
cd /path/to/qnnex-project   # wherever you extracted the files

git init
git add .
git commit -m "Initial Qnnex deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/qnnex-network.git
git push -u origin main
```

### Option B: Upload via GitHub Website
1. Create the repo at https://github.com/new
2. Use "Upload files" to drag and drop the entire project folder

---

## STEP 2 — Create Free Render Account

1. Go to **https://render.com**
2. Click **"Get Started for Free"**
3. Sign up with your GitHub account (this links them together)

---

## STEP 3 — Deploy Using render.yaml (Blueprint)

The `render.yaml` file in your project automatically sets up BOTH the web
service AND the database in one click.

1. In Render dashboard, click **"New +"** → **"Blueprint"**
2. Connect your GitHub repo (`qnnex-network`)
3. Render reads `render.yaml` and shows you a preview:
   - ✅ Web service: `qnnex-network`
   - ✅ Database: `qnnex-db` (free PostgreSQL)
4. Click **"Apply"**

That's it. Render will:
- Build your Docker container (~5-8 minutes first time)
- Create the PostgreSQL database
- Inject the `DATABASE_URL` automatically
- Generate secure random values for `SESSION_SECRET` and `JWT_SECRET_KEY`
- Start the app at your public URL

---

## STEP 4 — Watch the Build

1. Click on the `qnnex-network` service
2. Go to the **"Logs"** tab
3. You'll see the Docker build progress, then:
   ```
   Database tables created successfully
   Created admin user
   Application initialized successfully
   ```
4. When you see **"Your service is live"** — you're done! 🎉

---

## STEP 5 — Access Your App

Your app will be at:
```
https://qnnex-network.onrender.com
```

(Or whatever name you chose — visible in the service settings)

### Default Admin Login
- **Username:** admin
- **Password:** admin123
- ⚠️ Change this immediately after first login!

---

## Troubleshooting

### Build fails with "module not found"
The Dockerfile automatically creates stub modules for any missing integrations.
If you see specific module errors, share the log and I can fix them.

### App starts but pages show errors
Check the Logs tab for the specific template or route that's failing.
Most issues are missing templates that can be added easily.

### Database connection errors
1. Go to Render Dashboard → your `qnnex-db` database
2. Copy the "External Connection String"
3. Go to your web service → Environment → update `DATABASE_URL`

### Free tier goes to sleep
Render's free tier sleeps after 15 minutes of inactivity (first request
takes ~30 seconds to wake up). To avoid this:
- Upgrade to Render Starter ($7/month) for always-on
- Or use a free uptime monitor like https://uptimerobot.com to ping every 14 minutes

---

## Updating Your App

After any code changes:
```bash
git add .
git commit -m "Your update description"
git push
```
Render automatically rebuilds and redeploys. Zero downtime.

---

## Environment Variables Reference

These are set automatically by `render.yaml`, but here's what they do:

| Variable | Purpose | Set By |
|----------|---------|--------|
| `DATABASE_URL` | PostgreSQL connection | Render (auto from DB) |
| `SESSION_SECRET` | Flask session encryption | Render (auto-generated) |
| `JWT_SECRET_KEY` | JWT token signing | Render (auto-generated) |
| `PORT` | Port for gunicorn | Render (always 10000) |

Optional variables you can add manually in Render Dashboard → Environment:

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | AI features in the platform |
| `STRIPE_SECRET_KEY` | Payment processing |
| `STRIPE_PUBLISHABLE_KEY` | Stripe frontend key |

---

## Cost Summary

| Resource | Plan | Cost |
|----------|------|------|
| Web Service | Free | $0/month |
| PostgreSQL | Free (1GB) | $0/month |
| **Total** | | **$0/month** |

Compared to Replit: **saves you ~$25-84/month** depending on your plan.

---

## Need Help?

If you hit any issues during deployment, share the error from the Render
Logs tab and I can help fix it immediately.
