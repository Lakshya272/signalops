# SignalOps — Zero-Touch Enterprise Account Intelligence & CRM Routing

**SignalOps** is an open-source, SaaS-ready Revenue Operations (RevOps) automation engine and governance control plane built with **FastAPI (Python)** and **Next.js (TypeScript / Tailwind CSS)**. It converts blank CRM company records and inbound web leads into citation-verified, deterministically scored enterprise accounts—automatically patching structured intelligence back into **HubSpot CRM** and alerting **Slack** only when an account clears the active Tier-1 threshold.

![SignalOps Architecture](docs/architecture.jpg)

---

## Live Console Screenshots

### Tier-1 Enterprise Brief, Deterministic 4×25 Scoring, HubSpot Sync & Slack Alert
![Tier-1 Enterprise Brief and CRM Sync](docs/screenshot-tier1-brief.jpg)

### Autonomous HubSpot Auto-Watcher & `<2s` Non-ICP Fast Gate (`$0.00` Spend)
![Full RevOps Console and Non-ICP Fast Gate](docs/screenshot-fast-gate.jpg)

---

## The Problem Solved

B2B enterprise sales and presales teams routinely spend **4–6 hours per account** stitching together SEC 10-K filings, C-suite hiring news, and cloud/infrastructure job signals into static documents that never update CRM fields, never drive routing, and never alert Account Executives. Meanwhile, inbound web forms mix Fortune 500 executives with personal/student emails that degrade AE speed-to-lead SLAs.

SignalOps closes the entire operational loop autonomously:
- **Zero-Touch HubSpot Auto-Watcher:** Background async worker polling HubSpot every 20 seconds for newly added un-enriched companies (`revops_last_enriched_at = NULL`, `domain` present), enriching them automatically and `PATCH`ing scores, tiers, commercial plays, and tailored AE openers directly onto the existing Company ID (zero duplicates).
- **Inbound Webhook + `<2s` Non-ICP Fast Gate (`POST /api/webhooks/inbound`):** Deterministically filters personal/academic domains (`gmail.com`, `yahoo.com`, `.edu`, etc.) and non-buyer titles (`student`, `intern`, etc.) before making any SEC, Tavily, or LLM calls—routing straight to nurture at `$0.00` cost.
- **Parallel Multi-Source Collectors (`asyncio.gather`):** Fetches full-year US-GAAP XBRL revenue & clickable 10-K/8-K links from **SEC EDGAR** (scanning all revenue tags across 330–385 day periods so discontinued legacy XBRL tags never skew revenue) alongside 4 disambiguated semantic **Tavily** queries with entity and ex-employee headline filtering.
- **Anti-Hallucination & Signal-Lock Guardrails:**
  - **Verbatim URL Citation Verifier:** Drops any LLM-emitted signal whose `source_url` does not appear verbatim in collected SEC/Tavily results.
  - **Temporal Freshness Filter:** Deterministically drops stale executive triggers (`>365 days`) and outdated web signals using publication metadata and URL-embedded dates.
  - **Signal-Locked AE Copy:** Runs 2-stage synthesis—locking the deterministic commercial play *before* generating copy—enforced by regex guardrails that block forbidden topics whenever a signal category has `0` verified citations.
- **Deterministic 4×25 Scoring & `$0` Governance Control Plane:** Pure-Python, auditable `0–100` scoring across four pillars (`Revenue ICP Fit`, `Legacy Modernization`, `Cloud & Enterprise AI`, `Buying Window / Exec`). RevOps leaders can tune weights and Tier-1 cutoffs live in the UI to run **`<20ms`, `$0` dry-run simulations** of queue shifts and Slack noise deltas, then selectively `PATCH` only changed HubSpot records.

---

## Measured Benchmarks

| Metric | Measured Result |
| :--- | :--- |
| **End-to-End Enrichment Latency** | **~10–13s** avg per enterprise account (vs. 4–6 hours manual research) |
| **API Cost per Enriched Account** | **~$0.015–$0.019** (Gemini Flash-Lite + Tavily; SEC EDGAR is free) |
| **Non-ICP Fast-Gate Latency & Cost** | **`<2s` · `$0.00`** (skips SEC, Tavily, and LLM completely) |
| **Policy Control Plane Dry-Run** | **`<20ms` · `$0.00`** (`0` LLM calls; pure-Python re-score across SQLite) |

---

## Customizing for Any B2B GTM Team (`config/icp_config.yaml`)

All ICP criteria, scoring weights, search queries, commercial plays, and copy guardrails are externalized into a single declarative file at **[config/icp_config.yaml](config/icp_config.yaml)**, strictly validated on startup via Pydantic v2 ([backend/services/icp_config.py](backend/services/icp_config.py)).

Default persona: **Enterprise Cloud & AI Consultancy** targeting **$1B+ Public Enterprises**. To adapt SignalOps to your own GTM motion (DevTools, Cybersecurity, FinTech, Data Infrastructure, etc.), edit `config/icp_config.yaml`:

```yaml
persona:
  company_name: "Your Company Name"
  target_icp_label: "$500M+ Healthcare Enterprises"
  min_icp_revenue_billions: 0.5

routing_defaults:
  tier1_cutoff: 82
  tier2_cutoff: 55
  weights:
    revenue_icp: 25
    legacy_debt: 25
    gcp_ai: 25
    buying_trigger: 25

plays:
  legacy_modernization:
    name: "Legacy Modernization — Fixed-Bid Migration PoV"
    short_label: "Legacy Mod"
    pitch_focus: "fixed-bid automated legacy, mainframe, and ERP modernization"
  cloud_ai_cosell:
    name: "Cloud & Generative AI Co-Sell"
    short_label: "Cloud & AI"
    pitch_focus: "joint cloud, Vertex AI, and enterprise generative AI delivery"
```

You can also customize:
- **`collectors.tavily_queries`:** Parameterized `{brand}`, `{anchor}`, `{subject}`, and `{domain}` semantic search templates per signal bucket.
- **`fast_gate`:** Blocked personal/academic email domains, TLD suffixes, and non-buyer title keywords.
- **`guardrails`:** Freshness age cutoffs (`exec_trigger`, `ai_initiative`, `infrastructure`), banned buzzwords, max AE opener length, and forbidden-topic regexes.
- **`llm`:** Primary/fallback Gemini models, temperature, HTTP timeout, failover cooldown, and token cost rates.
- Override the config file path in any environment via `ICP_CONFIG_PATH=/path/to/icp_config.yaml`.

---

## Quickstart (Bring Your Own Credentials)

> **Safe Dry-Run Mode:** HubSpot and Slack credentials are optional. If `HUBSPOT_ACCESS_TOKEN` or `SLACK_WEBHOOK_URL` are left blank, SignalOps runs cleanly in `dry_run` mode and displays the exact CRM/Slack payloads that would be dispatched.

### 1. Clone & Configure Backend

```bash
git clone https://github.com/Lakshya272/signalops.git
cd signalops

cp backend/.env.example backend/.env
```

Edit `backend/.env`:

| Variable | Required | Description |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | Yes | Google Gemini API key ([Google AI Studio](https://aistudio.google.com/apikey)) |
| `TAVILY_API_KEY` | Yes | Tavily Search API key ([tavily.com](https://app.tavily.com/)) |
| `SEC_USER_AGENT` | Yes | Descriptive User-Agent with contact email (required by SEC EDGAR, free) |
| `HUBSPOT_ACCESS_TOKEN` | Optional | HubSpot Private App token (leave blank for `dry_run`) |
| `HUBSPOT_PORTAL_ID` | Optional | Numeric HubSpot Portal ID for clickable CRM record links |
| `HUBSPOT_APP_BASE_URL` | Optional | `https://app.hubspot.com` (or `https://app-na2.hubspot.com` / `https://app-eu1.hubspot.com`) |
| `SLACK_WEBHOOK_URL` | Optional | Slack Incoming Webhook URL for Tier-1 Block Kit alerts (leave blank for `dry_run`) |
| `CORS_ORIGINS` | Optional | Comma-separated allowed frontend origins (default `http://localhost:3000,http://127.0.0.1:3000`) |

**Required HubSpot Private App Scopes** *(only if enabling live CRM sync)*:
- `crm.objects.companies.read`, `crm.objects.companies.write`
- `crm.objects.contacts.read`, `crm.objects.contacts.write`
- `crm.schemas.companies.read`, `crm.schemas.companies.write`, `crm.schemas.contacts.read`, `crm.schemas.contacts.write` *(one-time bootstrap)*

### 2. Run Backend

```bash
cd backend
python -m venv .venv

# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# (Optional — only when HUBSPOT_ACCESS_TOKEN is set)
python scripts/bootstrap_hubspot.py

uvicorn main:app --reload --port 8000
```

### 3. Run Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open **`http://localhost:3000`**. On first launch with an empty SQLite database, SignalOps auto-hydrates a sanitized 9-account Fortune 500 demo queue (`backend/data/demo_seed_snapshot.json`) in `dry_run` mode at `$0` API cost so you can explore the workspace and Routing Policy simulator immediately.

---

## Testing

```bash
# Deterministic unit tests + config validation + de-branding regression (0 API keys required)
pytest backend/tests/test_signalops.py -k "not live" -v

# Full suite including live SEC + Tavily + Gemini E2E verification (requires backend/.env keys)
pytest backend/tests/test_signalops.py -v
```

---

## Deployment (Render + Vercel)

- **Backend ([render.yaml](render.yaml)):** Deploy `backend/` as a Python Web Service (`pip install -r requirements.txt` / `uvicorn main:app --host 0.0.0.0 --port $PORT`, `PYTHON_VERSION=3.13.2`) and set env vars from `backend/.env.example`.
- **Frontend ([vercel.json](vercel.json)):** Deploy `frontend/` on Vercel with `NEXT_PUBLIC_API_URL` pointing to your Render backend URL, then add your Vercel domain to `CORS_ORIGINS` on Render.

---

## License

MIT — see [LICENSE](LICENSE).
