# Deployment & CI activation

The application code, Dockerfile, CI workflow, and Render blueprint are all in
the repo. The remaining steps require **your** accounts/credentials and can't be
done from inside the build environment.

## 1. Push to GitHub (activates CI + the badge)

This repo currently has local commits only. To turn on GitHub Actions CI:

```bash
gh repo create auditlens --private --source=. --remote=origin --push
# or, manually:
#   git remote add origin https://github.com/<you>/auditlens.git
#   git push -u origin master
```

Then edit the badge line in `README.md`, replacing `OWNER/REPO` with your
`<username>/auditlens`. CI (`.github/workflows/ci.yml`) runs ruff + pytest on
every push; it needs no secrets.

To run the optional **live** eval job, add an `ANTHROPIC_API_KEY` repository
secret (Settings → Secrets → Actions) and trigger the `CI` workflow via
"Run workflow" (workflow_dispatch). It is intentionally not run on every push to
avoid per-commit API cost.

## 2. Deploy to Render (public URL)

1. Push to GitHub (step 1).
2. In Render: **New +** → **Blueprint**, point it at the repo. Render reads
   `render.yaml` and provisions a Docker web service.
3. Set the `ANTHROPIC_API_KEY` env var in the Render dashboard (marked
   `sync: false` in the blueprint so it's never committed). Optionally set
   `AUDITLENS_ADMIN_TOKEN` to enable `POST /evals/run`.
4. First boot runs `scripts/bootstrap_db.py` (downloads the dataset, ingests,
   migrates, seeds) then starts uvicorn. Health check: `/health`.
5. Visit `https://<your-service>.onrender.com/docs`.

> Free-tier services cold-start after idle; hit `/health` once before sharing a
> demo link so the first real request isn't slow.

## 3. Verify

```bash
curl https://<your-service>.onrender.com/health
curl -X POST https://<your-service>.onrender.com/audit/1
open  https://<your-service>.onrender.com/docs
```

## Local Docker check

Docker wasn't available in the build environment, so `docker build`/`run`
haven't been executed here — but the app's runtime behaviour (bootstrap → uvicorn
→ `/health` 200) was verified by running uvicorn directly. To verify the image
locally:

```bash
docker build -t auditlens .
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=sk-ant-... auditlens
curl http://localhost:8000/health   # -> {"status":"ok"}
```
