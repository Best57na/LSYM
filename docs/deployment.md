# Deploying to Vercel

LSYM deploys as **two Vercel projects from the same GitHub repo**:

| Vercel project  | Root Directory | Framework preset | Serves                           |
| --------------- | -------------- | ---------------- | -------------------------------- |
| `lsym`          | `frontend`     | Next.js          | The web app (`lsym.vercel.app`)  |
| `lsym-backend`  | `backend`      | FastAPI          | The API (one Vercel Function)    |

Vercel detects both automatically. The backend runs `app` from `backend/app/main.py` on Python 3.13
(from `.python-version`), with dependencies installed from `pyproject.toml` + `uv.lock`.
`backend/vercel.json` gives the function 60 seconds and keeps `tests/` out of the bundle.

Live: frontend https://lsym.vercel.app, backend https://lsym-backend.vercel.app (Vercel team
`best-fsd-11`). The CORS values below use these domains; change them if yours differ.

## Before you start

1. **MongoDB Atlas**
   - Create a free cluster and a database user.
   - In **Database & Network Access → IP Access List**, allow `0.0.0.0/0`. Vercel Functions don't
     have fixed IP addresses.
   - In **Database & Network Access → Database Users**, add a user just for LSYM (e.g. `lsym`) with
     the built-in role **Read and write to any database**. Don't use an `atlasAdmin` user.
   - Copy the connection string (Cluster → **Connect → Drivers**, with **Legacy URI String** off)
     and put the user's name and password in it: `mongodb+srv://lsym:<password>@cluster0.<id>.mongodb.net/?...`
2. **Clerk**: have the publishable and secret keys ready, plus the JWKS URL (Dashboard → API keys →
   Show JWT public key → JWKS URL, e.g. `https://<name>.clerk.accounts.dev/.well-known/jwks.json`). Development keys work on `*.vercel.app` and
   show a small "Development mode" badge. A production Clerk instance requires your own domain.
   For the Pro plan, enable **Billing** for users on the same instance (`clerk enable billing --for
   users`) and create a plan with slug `pro` in Dashboard → Billing → Plans. On a development
   instance, checkout only accepts test cards such as `4242 4242 4242 4242`.
3. **Claude API**: an API key from the [Claude Console](https://console.anthropic.com).

## 1. Deploy the backend

1. Vercel → **Add New → Project** → import `Best57na/LSYM`.
2. Name it `lsym-backend` and set **Root Directory** to `backend`.
3. Add these environment variables:

   | Name                | Value                                                         |
   | ------------------- | ------------------------------------------------------------- |
   | `APP_ENV`           | `production`                                                  |
   | `MONGODB_URI`       | Your Atlas connection string                                  |
   | `MONGODB_DB_NAME`   | `lsym`                                                        |
   | `CORS_ORIGINS`      | `["https://lsym.vercel.app"]`                                 |
   | `CORS_ORIGIN_REGEX` | `https://lsym-[a-z0-9-]+-best-fsd-11\.vercel\.app`            |
   | `CLERK_JWKS_URL`    | Your Clerk JWKS URL                                           |
   | `CLERK_ISSUER`      | Optional: `https://<name>.clerk.accounts.dev`                  |
   | `CLERK_AUTHORIZED_PARTIES` | `["https://lsym.vercel.app"]` (preview URLs matching `CORS_ORIGIN_REGEX` are allowed too) |
   | `ANTHROPIC_API_KEY` | `sk-ant-...`                                                  |
   | `PRO_PLAN_SLUG`     | Optional: slug of the paid plan in Clerk Billing (default `pro`) |
   | `FREE_SCAN_LIMIT`   | Optional: free slip scans per month (default `30`)            |

4. Deploy, then open `https://<backend-domain>/health`. You should see
   `{"status":"ok","database":"ok"}`. If `database` says `unreachable`, check the Atlas network
   access rule and `MONGODB_URI`.

## 2. Deploy the frontend

1. **Add New → Project** → import the same repo again.
2. Name it `lsym` and set **Root Directory** to `frontend`.
3. Add these environment variables:

   | Name                                              | Value                              |
   | ------------------------------------------------- | ---------------------------------- |
   | `NEXT_PUBLIC_API_URL`                             | `https://<backend-domain>`         |
   | `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`               | `pk_...`                           |
   | `CLERK_SECRET_KEY`                                | `sk_...`                           |
   | `NEXT_PUBLIC_CLERK_SIGN_IN_URL`                   | `/sign-in`                         |
   | `NEXT_PUBLIC_CLERK_SIGN_UP_URL`                   | `/sign-up`                         |
   | `NEXT_PUBLIC_CLERK_SIGN_IN_FALLBACK_REDIRECT_URL` | `/dashboard`                       |
   | `NEXT_PUBLIC_CLERK_SIGN_UP_FALLBACK_REDIRECT_URL` | `/dashboard`                       |

4. Deploy, then open `https://<frontend-domain>/status`. Both **API** and **MongoDB** should show ok.

`NEXT_PUBLIC_*` values are built into the JavaScript bundle. After you change one, redeploy the
frontend so the change takes effect.

If your frontend domain isn't `lsym.vercel.app`, update `CORS_ORIGINS`,
`CLERK_AUTHORIZED_PARTIES` and `CORS_ORIGIN_REGEX` on the backend, then redeploy it (env changes
only apply to new deployments). In the Vercel dashboard, environment variables are under
**Settings → Environments → Production**; redeploy from **Deployments → ⋯ → Redeploy**.

Why the regex ends in the team slug: preview URLs look like `lsym-<hash>-best-fsd-11.vercel.app` or
`lsym-git-<branch>-best-fsd-11.vercel.app`. Anchoring on `-best-fsd-11` allows your own previews
but not someone else's project that happens to start with `lsym-`.

## 3. Only rebuild the project that changed

Each push deploys both projects by default. To skip a project when its folder didn't change, set
**Settings → Build and Deployment → Ignored Build Step** on each project to:

```bash
git diff --quiet HEAD^ HEAD -- .
```

The command runs inside the project's Root Directory. It exits `0` (skip the build) when nothing in
that folder changed.

## Checklist after each deploy

- [ ] `https://<backend-domain>/health` returns `"database": "ok"`
- [ ] `https://<frontend-domain>/status` shows API and MongoDB ok (this also confirms CORS)
- [ ] Sign up works on `https://<frontend-domain>/sign-up` and lands on `/dashboard`
- [ ] `https://<frontend-domain>/scan` reads a slip (a 503 "not configured" means `ANTHROPIC_API_KEY`
      is missing; a 401 means `CLERK_JWKS_URL` or `CLERK_AUTHORIZED_PARTIES` is wrong)
