# Architecture

## Request flow

```
Browser (Next.js 16, Clerk)
  │  Authorization: Bearer <Clerk session JWT>
  ▼
FastAPI (Vercel Function)
  ├─ core/auth.py         verify JWT: RS256 via Clerk JWKS, exp/nbf, iss, azp → user_id
  ├─ api/routes/slips     POST /slips/scan ─► services/slip_extraction ─► Claude API (vision)
  │                                        └► services/categorization (user's merchant history)
  ├─ api/routes/expenses  CRUD + monthly summary
  └─ db/expenses.py       ExpenseRepository (every query filtered by user_id)
        ▼
MongoDB Atlas (database `lsym`, collection `expenses`)
```

### Scanning a slip

1. The browser shrinks the photo to at most 1600 px and re-encodes it as JPEG (`lib/image.ts`). This
   keeps uploads under Vercel's 4.5 MB request limit and strips EXIF data such as GPS location.
2. `POST /slips/scan` checks the file's magic bytes (JPEG, PNG, WebP, GIF) and size, then sends the
   image to Claude with `client.beta.messages.parse(output_format=SlipExtraction)`. The model is
   `claude-opus-5-5` at low effort, with the server-side refusal fallback enabled.
3. `SlipExtraction` asks for amounts and dates as strings, so the model does no float or time zone
   math. The service converts them to integer satang and to a Bangkok-time datetime.
4. Account and phone numbers are banned in the prompt and stripped again from the merchant name.
   The transaction reference is kept only if it is a single alphanumeric token.
5. The category comes from the user's last expense with the same merchant (`category_source:
   "history"`), otherwise from Claude (`"ai"`).
6. Nothing is saved yet. The user reviews the form and the frontend calls `POST /expenses`.
   The image only ever lives in memory for the length of the request.

## MongoDB schema

Collection `expenses`, one document per expense:

| Field             | Type              | Notes                                                        |
| ----------------- | ----------------- | ------------------------------------------------------------ |
| `_id`             | ObjectId          |                                                              |
| `user_id`         | string            | Clerk user id (`sub` claim). Present in every query          |
| `amount_satang`   | int               | 1 baht = 100 satang. Never a float                           |
| `currency`        | string            | Always `"THB"` for now                                       |
| `occurred_at`     | date (UTC)        | When the payment happened. Shown in Asia/Bangkok time        |
| `category`        | string            | `food`, `transport`, `shopping`, `bills`, `health`, `entertainment`, `education`, `transfer`, `other` |
| `merchant`        | string \| null    | Recipient or store name. Never an account number             |
| `bank`            | string \| null    | Sending bank code: `kbank`, `scb`, `bbl`, `ktb`, `bay`, ...  |
| `note`            | string \| null    |                                                              |
| `source`          | string            | `slip` or `manual`                                           |
| `category_source` | string            | `ai`, `history` or `user` (who chose the category)           |
| `reference`       | string \| null    | Slip transaction reference, used only to detect duplicates   |
| `created_at`      | date (UTC)        |                                                              |
| `updated_at`      | date (UTC)        |                                                              |

Indexes (created in the background at startup by `ensure_indexes`):

| Name                    | Keys                                              | Serves                                   |
| ----------------------- | ------------------------------------------------- | ---------------------------------------- |
| `user_occurred_at`      | `user_id ↑, occurred_at ↓`                        | Month listing and summaries              |
| `user_merchant`         | `user_id ↑, merchant ↑, occurred_at ↓`            | "Last category for this merchant" lookup |
| `user_reference_unique` | `user_id ↑, reference ↑` (unique, partial: string) | Rejects the same slip twice (HTTP 409)  |

Why one collection and fixed categories: every screen reads one user's expenses for one month, so a
single collection with a compound index on `(user_id, occurred_at)` answers all of them, and the
summaries are two aggregation pipelines (`$group` by category, and by `$dateToString` in
Asia/Bangkok). Categories are a fixed list shared by the backend schema, the Claude prompt and the
frontend, which keeps AI output constrained to valid values.

## API

| Method | Path                 | Auth | Description                                         |
| ------ | -------------------- | ---- | --------------------------------------------------- |
| GET    | `/health`            | –    | API up; reports whether MongoDB is reachable        |
| GET    | `/categories`        | –    | The fixed category list                             |
| GET    | `/me`                | ✓    | The caller's Clerk user id                          |
| POST   | `/slips/scan`        | ✓    | Multipart `file` → suggested expense (not saved)    |
| GET    | `/expenses`          | ✓    | `?month=YYYY-MM&category=&limit=&offset=`           |
| GET    | `/expenses/summary`  | ✓    | `?month=YYYY-MM` → totals by category and by day    |
| POST   | `/expenses`          | ✓    | Create (409 if the slip reference already exists)   |
| GET    | `/expenses/{id}`     | ✓    |                                                     |
| PATCH  | `/expenses/{id}`     | ✓    | Partial update                                      |
| DELETE | `/expenses/{id}`     | ✓    | 204                                                 |

Interactive docs: `http://localhost:8000/docs`.

## Privacy rules

- Slip images are never written to disk or the database, and never logged.
- Account numbers (full or masked) are never stored.
- Request bodies and raw AI responses are never logged.
