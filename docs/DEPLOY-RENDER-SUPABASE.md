# Render + Supabase deployment (BHUMI API with embedded Relate)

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
postgresql://postgres.<project-ref>:[PASSWORD]@aws-0-ap-south-1.pooler.supabase.com:5432/postgres
```

(Region `ap-south-1` may differ — use **your** pooler host from the dashboard.)

5. Render → **Environment** → `DATABASE_URL`:

```text
postgresql+asyncpg://postgres.<project-ref>:[PASSWORD]@aws-0-XXXX.pooler.supabase.com:5432/postgres
```

- Replace `postgresql://` with `postgresql+asyncpg://`.
- If password contains `#`, encode as `%23`.
- Keep `DATABASE_SSL=true`.

**Wrong (will fail on Render):**

```text
...@db.<project-ref>.supabase.co:5432/...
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
(`/data/relate/bhumi_company_brain.rl` in `render.yaml`). Relate runs inside the API process;
there is no graph service to deploy. A file-backed store accepts **one writing process**, so keep
`WEB_CONCURRENCY=1` and a single instance.

Pick one option. `render.yaml` ships with **Option A**.

### Option A — free plan, re-seeded on boot (default in `render.yaml`)

| | |
|---|---|
| Plan | `plan: free`, `backend/Dockerfile.free` |
| Disk | None. Render's free web services have an ephemeral filesystem. |
| On every deploy / restart / spin-down | The `.rl` file is gone. On boot the API re-applies the idempotent seed (`RELATE_SEED_ON_STARTUP=true`), so the synthetic Company Brain graph is always there. |
| Runtime writes | Decisions, facts and memories recorded while it runs are **lost** on the next restart. |
| Declared in env | `RELATE_DEPLOYMENT_PERSISTENCE=ephemeral` |
| Good for | A demo. |

### Option B — paid plan with a persistent disk at `/data/relate`

1. Change the service to a paid instance type (Render charges for this and for the disk; check
   current pricing on Render — nothing in this repo changes billing for you).
2. In `render.yaml`, uncomment the `disk:` block (`mountPath: /data/relate`, `sizeGB: 1`), or add
   the disk in the Render dashboard with the same mount path.
3. Set `RELATE_DEPLOYMENT_PERSISTENCE=volume`.
4. Keep `RELATE_STORE_PATH=/data/relate/bhumi_company_brain.rl` (inside the mount) and
   `WEB_CONCURRENCY=1`. Render disks attach to one instance only, which matches Relate's
   single-writer rule; zero-downtime deploys are not available with a disk, which also avoids two
   processes opening the store at once.
5. Redeploy. The seed still runs on boot but is idempotent (`MERGE` on stable ids), so runtime
   writes are kept.

### What `/health` tells you

```json
"graph_store": {
  "engine": "relate",
  "storage_mode": "file",
  "file_backed": true,
  "store_available": true,
  "deployment_persistence": "ephemeral",
  "nodes": 43,
  "relationships": 60
}
```

- `file_backed` only means Relate writes to a file at `store_path`.
- `deployment_persistence` is **declared** by `RELATE_DEPLOYMENT_PERSISTENCE`, not detected: the
  API cannot see whether Render will keep the disk. `unknown` means nobody declared it.
- Counts are for the freshly seeded graph; they grow with recorded decisions, facts and memories.

### Live deployment status

No deployment URL is published in this repository. A Render hostname that appeared in older
history did not answer `/health` within 60 s when checked on 2026-12-10, so no live demo is
claimed here.
