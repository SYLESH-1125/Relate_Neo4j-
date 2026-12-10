# BHUMI frontend

Next.js 16 / React 19 / TypeScript / Tailwind CSS 4 dashboard for BHUMI. It talks to the FastAPI
backend, whose Company Brain graph is an embedded [Relate](https://relatedb.ai/docs/) store.

## Run

```bash
cp .env.example .env.local
# then uncomment / set, in .env.local:
#   NEXT_PUBLIC_DEMO_MODE=false
#   NEXT_PUBLIC_API_URL=http://localhost:8000
npm ci
npm run dev                  # http://localhost:3000
```

The live API is used only when **both** `NEXT_PUBLIC_DEMO_MODE=false` and `NEXT_PUBLIC_API_URL`
are set (`src/application/services/container.ts`). Otherwise the app runs in preview mode on
in-browser fixtures, and the Company Brain page says so: the header badge reads "Preview fixtures —
no graph connected", answers carry a "Preview fixture: no Relate graph was queried" banner with no
path and no Cypher, and the decision and fact forms refuse to write.

With the live API, every Company Brain answer, path and source comes from `POST /api/brain/ask`,
and the header shows the store status from `GET /api/brain/brief`. Company Brain calls never fall
back to fixtures: if the API or the Relate store is down, the page shows the API's error (503).

Other pages may still fill empty or failed list responses with demo fixtures
(`NEXT_PUBLIC_MOCK_EMPTY_FALLBACK`, on by default; set it to `false` to turn that off).

## Checks

```bash
npm ci
npm run lint
npm run build
```

## Deploy

Vercel, root directory `frontend`; set `NEXT_PUBLIC_DEMO_MODE=false` and `NEXT_PUBLIC_API_URL` to
the deployed API. See the repository [README](../README.md).
