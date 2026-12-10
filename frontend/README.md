# BHUMI frontend

Next.js 16 / React 19 / TypeScript / Tailwind CSS 4 dashboard for BHUMI. It talks to the FastAPI
backend, whose Company Brain graph is an embedded [Relate](https://relatedb.ai/docs/) store.

## Run

```bash
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev                  # http://localhost:3000
```

Without `NEXT_PUBLIC_API_URL` the app runs in preview mode on embedded fixtures, and the Company
Brain page says so ("Preview — set NEXT_PUBLIC_API_URL"). With it set, every Company Brain answer,
path and source comes from `POST /api/brain/ask`, and the header shows the graph engine and store
status reported by `GET /api/brain/brief`.

Some list endpoints fall back to demo fixtures when the API returns an empty list
(`NEXT_PUBLIC_MOCK_EMPTY_FALLBACK`, on by default). Company Brain answers are never mocked when the
API is configured.

## Checks

```bash
npm run lint
npm run build
```

## Deploy

Vercel, root directory `frontend`; set `NEXT_PUBLIC_API_URL` to the deployed API.
See the repository [README](../README.md).
