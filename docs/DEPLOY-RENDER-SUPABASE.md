# Render + Supabase (required for BHUMI free deploy)

## Why deploy fails with `Network is unreachable`

Supabase **direct** connections use host:

`db.<project-ref>.supabase.co`

That host is often **IPv6-only**. **Render cannot reach it** → `OSError: [Errno 101] Network is unreachable`.

**Fix:** use **Connection pooling → Session mode** (not Direct).

---

## Correct `DATABASE_URL` on Render

1. Your Supabase project → **Connect** (top).
2. **Connection pooling** (or **Pooler** tab).
3. **Session mode** · port **5432**.
4. Copy the URI. It looks like:

```text
postgresql://postgres.zixdhmtwaogydtofcisg:[PASSWORD]@aws-0-ap-south-1.pooler.supabase.com:5432/postgres
```

(Region `ap-south-1` may differ — use **your** pooler host from the dashboard.)

5. Render → **Environment** → `DATABASE_URL`:

```text
postgresql+asyncpg://postgres.zixdhmtwaogydtofcisg:[PASSWORD]@aws-0-XXXX.pooler.supabase.com:5432/postgres
```

- Replace `postgresql://` with `postgresql+asyncpg://`.
- If password contains `#`, encode as `%23`.
- Keep `DATABASE_SSL=true`.

**Wrong (will fail on Render):**

```text
...@db.zixdhmtwaogydtofcisg.supabase.co:5432/...
```

---

## Transaction pooler (port 6543) only

If you must use port **6543**, set on Render:

- `DATABASE_PGBOUNCER=true`

Session mode on **5432** is preferred (migrations + app).

---

## After updating `DATABASE_URL`

1. **Save** environment.
2. **Manual Deploy** → latest commit.
3. Logs should show uvicorn starting; there is no separate graph server — Relate is embedded in the API.
4. Open `/health` → `"graph":"relate"` and a `graph_store` object with the store path and node counts.

## Relate store on Render

The Company Brain graph is an embedded Relate store at `RELATE_STORE_PATH`
(`/data/relate/bhumi_company_brain.rl` in `render.yaml`).

- **Free plan:** Render free web services have no persistent disk. The store is rebuilt from the
  idempotent seed on every deploy or restart, so decisions and memories recorded at runtime are
  lost. Fine for a demo, not for real use.
- **Persistent:** use a paid plan and uncomment the `disk:` block in `render.yaml`
  (`mountPath: /data/relate`). Keep `WEB_CONCURRENCY=1`: a Relate store accepts one writing process.
- `/health` → `graph_store.persistent` only says the store is file-backed; whether the file survives
  a restart depends on the disk above.
