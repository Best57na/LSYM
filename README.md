# LSYM: Let's Save Your Money

AI-powered expense tracker for Thai bank transfer slips and receipts. Upload a slip, Claude reads the
amount, date, bank and recipient and suggests a category, and you confirm before anything is saved.

| Layer    | Tech                                        |
| -------- | ------------------------------------------- |
| Frontend | Next.js 16 (App Router, TypeScript), Tailwind CSS 4 |
| Backend  | Python 3.13, FastAPI, Pydantic              |
| Database | MongoDB Atlas (PyMongo async driver)        |
| Auth     | Clerk                                       |
| AI       | Claude API (vision + structured outputs)    |

## Features

- **Authentication**: Clerk sign-up/sign-in. The frontend sends the Clerk session JWT as a Bearer
  token; FastAPI verifies it against Clerk's JWKS and scopes every query to that user.
- **AI slip scanning**: upload a Thai bank transfer slip (K PLUS, SCB EASY, Krungthai NEXT, ...) or a
  receipt. Claude vision returns amount, date (Buddhist Era years converted), bank, recipient and
  transaction reference as a validated Pydantic model. You review and edit before saving.
- **Auto categorization**: Claude suggests one of 9 categories; if you have paid the same merchant
  before, your own past choice wins. Duplicate slips are caught by their transaction reference.
- **Plans**: Free has 30 slip scans a month; Pro (Clerk Billing) has no limit. Checkout runs in
  Clerk's pricing table, and the API reads the plan from the session token.
- **Dashboard**: monthly total vs last month, daily average, spending by day and by category.
- **Expenses**: filter by month and category, add by hand, edit, delete.

See [docs/architecture.md](docs/architecture.md) for the request flow, MongoDB schema and API.

## Repository layout

```
frontend/   Next.js app (pages, components, typed API client)
backend/    FastAPI service (routes, schemas, services, MongoDB access, tests)
docs/       Architecture notes and screenshots
```

## Prerequisites

- Node.js 20+ and npm
- Python 3.13 managed by [uv](https://docs.astral.sh/uv/) (`pip install uv`, or see the uv docs)
- A MongoDB connection string: [Atlas free tier](https://www.mongodb.com/cloud/atlas) or a local `mongod`

## Setup

### Backend

```bash
cd backend
uv sync                    # creates .venv/ and installs dependencies from uv.lock
cp .env.example .env       # then set MONGODB_URI, CLERK_JWKS_URL and ANTHROPIC_API_KEY
```

`CLERK_JWKS_URL` is in the Clerk dashboard under API keys → Show JWT public key → JWKS URL. Get an
`ANTHROPIC_API_KEY` from the [Claude Console](https://console.anthropic.com). Without it, the app runs
but slip scanning returns "not configured" and you can still add expenses by hand.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local # NEXT_PUBLIC_API_URL defaults to http://localhost:8000
```

Clerk keys: either copy them from the [Clerk dashboard](https://dashboard.clerk.com) (API keys) into
`.env.local`, or run `npx clerk init --accountless` in `frontend/` to get temporary development keys
without an account. Set the instance's minimum password length to 8 so it matches the sign-up form.

In development, sign up with an email containing `+clerk_test` (e.g. `jane+clerk_test@example.com`)
and use the code `424242`. No real email is sent.

## Run

Use two terminals:

```bash
# Terminal 1: API at http://localhost:8000 (interactive docs at /docs)
cd backend
uv run fastapi dev app/main.py

# Terminal 2: web app at http://localhost:3000
cd frontend
npm run dev
```

Sign up, then open http://localhost:3000/scan to scan a slip. http://localhost:3000/status shows
whether the frontend reaches FastAPI and FastAPI reaches MongoDB.

## Test and lint

```bash
cd backend
uv run pytest              # tests (repository tests also run against MONGODB_URI when reachable)
uv run ruff check .        # lint
uv run ruff format .       # format
uv run pyright             # type check
# On Windows, if `uv run pytest` fails with "trampoline failed to canonicalize script path"
# (the repo path contains an apostrophe), use `uv run python -m pytest` / `python -m pyright`.

cd frontend
npm run lint
npx tsc --noEmit
npm run build              # catches prerender errors that `npm run dev` doesn't show
```

## Deploy

Both apps deploy to Vercel as two projects from this repo. See [docs/deployment.md](docs/deployment.md).

## Privacy

Slip images are processed in memory and never stored. Account numbers are never stored, in full or
in part. Only the fields needed to track an expense (amount, date, bank, recipient, category) are
saved.
