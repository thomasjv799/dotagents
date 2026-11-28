---
name: homeserver
description: "Use when transferring files to the home server, setting up a new Jellyfin client, SSHing into the box (remotely via Tailscale or on-LAN), looking up what services run on it and their URLs, or finding where the Postgres database / NocoDB / Postgres MCP live and how they're configured. The home server is a Mac mini running Ubuntu, reached remotely via Tailscale by default. For querying or editing the homelab Postgres database, use the homelab-postgres MCP tools directly, not this skill and not SSH."
---

# Home Server Operations

The home server is a **Mac mini running Ubuntu** (single host). It serves media via
Jellyfin and runs a monitoring stack, self-hosted GitHub Actions runners, and a
Postgres stack (Postgres + NocoDB + Postgres MCP).

## Load the local config first

Host-specific values (IPs, usernames, paths) are **not** in this repo. They live in a
local, gitignored env file. Before running any command below, load it:

```bash
set -a; source "${HOMESERVER_ENV:-$HOME/.config/agent-toolkit/homeserver.env}"; set +a
```

If the file doesn't exist, copy `homeserver.env.example` from this skill's folder to
that path and ask the user to fill it in. Never write real values back into this skill.

| Variable | Meaning |
|---|---|
| `HS_TS_HOST` | Tailscale IP or MagicDNS name (primary, works anywhere on the tailnet) |
| `HS_LAN_HOST` | LAN IP (only works on the home network; fallback) |
| `HS_USER` | SSH user |
| `HS_MEDIA_DIR` | Jellyfin media root (Movies library) |
| `HS_DB_DIR` | Directory of the Postgres docker compose stack |
| `HS_GH_OWNER` | GitHub owner of the runner repos |

**Credentials are never stored in this skill or its config.** Jellyfin, Grafana and
Postgres passwords live in the user's password manager or in the stack's `.env` on the
server. Ask the user for them; don't guess or print them.

Remote access is Tailscale only: both the server and your device must be on the same
tailnet (`tailscale status` should show the Mac mini online). No public ports are
forwarded.

## Transfer a movie to the server

Use rsync over SSH with the `aes128-gcm@openssh.com` cipher. It is faster than the
default, so large `.mkv` transfers finish quicker.

```bash
rsync -av --progress -e "ssh -c aes128-gcm@openssh.com" \
  "/path/to/local/file.mkv" "$HS_USER@$HS_TS_HOST:$HS_MEDIA_DIR/"
```

On the home network you can swap in `$HS_LAN_HOST` for a slightly faster local hop.

### After transferring an `.mkv`, fix permissions

Jellyfin needs read access. Set the file to `644` on the server:

```bash
ssh "$HS_USER@$HS_TS_HOST" "chmod 644 \"$HS_MEDIA_DIR/file.mkv\""
```

## SSH into the server

```bash
ssh "$HS_USER@$HS_TS_HOST"     # default, via Tailscale
ssh "$HS_USER@$HS_LAN_HOST"    # fallback, same LAN only
```

If Tailscale SSH hangs or refuses: confirm Tailscale is up on the client
(`tailscale status`) and that the server shows as online in the tailnet.

## Set up a new Jellyfin client

Point the client (TV app, phone app, browser) at `http://$HS_TS_HOST:8096`
(or `http://$HS_LAN_HOST:8096` at home), then log in with the admin account.
Get the password from the user.

## Services running on the box

| Service | Port | Notes |
|---|---|---|
| Jellyfin | 8096 | Media server; Movies library |
| Netdata | 19999 | Real-time host monitoring + Telegram alerts |
| Grafana | 3000 | Dashboards (grafana-stack) |
| Postgres | 5432 | `homelab` DB; stack in `$HS_DB_DIR` |
| NocoDB | 8090 | Airtable-style UI over the homelab DB |
| Postgres MCP | 8000 (`/sse`) | `crystaldba/postgres-mcp`, SSE, read/write |
| GitHub Actions runners | — | Jobs needing a residential IP or local DB access |
| Tailscale | — | Mesh VPN for all remote access |

URLs are `http://$HS_TS_HOST:<port>` (primary) or `http://$HS_LAN_HOST:<port>` (LAN).

## Database stack

Everything lives in `$HS_DB_DIR` as a single docker compose stack:
Postgres + NocoDB + the Postgres MCP server.

| Thing | Value |
|---|---|
| Database | `homelab` (schema `public`) |
| Superuser | `homelab` (password in `$HS_DB_DIR/.env` on the server) |
| Agent role | `claude_rw` (write-scoped: SELECT/INSERT/UPDATE, no DELETE/DDL) |

Notes:
- The `initdb/` scripts (`000_helpers.sql`, `001_vehicles.sql`, …) only run on the
  FIRST `docker compose up` while the data volume is empty. For new tables after that,
  run the SQL against the live DB; they will NOT auto-run.
- Inside the compose network, services reach Postgres as host `postgres` (the service
  name), not an IP. This matters for NocoDB data sources and the MCP `DATABASE_URI`.
- NocoDB connects to `homelab` as an external data source (needs
  `NC_ALLOW_LOCAL_EXTERNAL_DBS: "true"`); its own metadata lives in a separate volume.
- A shared `set_updated_at()` trigger function bumps `updated_at` on UPDATE and is
  reusable by new tables.

### `vehicles` table

Personal vehicle / RC records, one row per vehicle, natural key
`registration_number` (UNIQUE). Main columns: `nickname`, `status`, `vehicle_class`,
`fuel_type`, `emission_norms`, `model`, `manufacturer`, `rto`, `state`, `owner_name`,
`registration_date`, validity dates (`fitness_valid_until`, `mv_tax_valid_until`,
`pucc_valid_until`, `insurance_valid_until`, `permit_valid_until`), `insurance_company`,
`insurance_policy_no` (TEXT, keeps leading zeros), `permit_type`, `permit_no`,
`created_at`, `updated_at`.

All validity fields are `DATE`. RC fields shown as "Not Available" are stored as NULL,
so filter with `IS NOT NULL`. Expiry queries are usually
`WHERE <field> BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL 'N days'`
(the three main validity columns are indexed).

### Querying or editing the database

Use the **homelab-postgres MCP**, not SSH and not this skill. From Claude Desktop it is
wired up with `mcp-remote` over Tailscale:

```json
"homelab-postgres": {
  "command": "npx",
  "args": ["mcp-remote", "http://<HS_TS_HOST>:8000/sse", "--allow-http", "--transport", "sse-only"]
}
```

Going over Tailscale is what makes this work remotely and encrypts the hop.
To (re)start the MCP server: `cd "$HS_DB_DIR" && docker compose up -d postgres-mcp`.

## Self-hosted GitHub Actions runners

Both runners are registered on this box and pick up jobs that need a residential IP
(Cloudflare-protected sites) or local DB access.

### DropHunter (`$HS_GH_OWNER/DropHunter`)

| Workflow | Schedule (cron) | What it does |
|---|---|---|
| Game Price Check | `0 */12 * * *` | Sweeps tracked games via the ITAD API; Discord DM on price drops |
| Watch Price Check | `30 */12 * * *` | Sweeps watch prices (needs residential IP); Discord DM |
| Supabase Backup | `0 3 */3 * *` | Upserts local `drophunter` schema to Supabase as cold backup |

Secrets (names only, set in GitHub): `LOCAL_DB_URL`, `ITAD_API_KEY`,
`DISCORD_WEBHOOK_URL`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `AI_PROVIDER`,
`SUPABASE_URL`, `SUPABASE_KEY`.

### Smart Reminder System (`$HS_GH_OWNER/Smart_Reminder_System`)

| Workflow | Schedule (cron) | What it does |
|---|---|---|
| Reminder Sweep | `30 1 * * *` (07:00 IST) | Checks vehicle document expiry dates; sends Telegram alerts |

Secrets (names only): `DATABASE_URI`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
