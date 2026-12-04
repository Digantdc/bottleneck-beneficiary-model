# Bottleneck Beneficiaries (M-024)

Which listed US companies are positioned to be paid by the AI build-out's bottlenecks? This model scores
companies on booked demand (RPO and backlog from SEC filings, mechanised 8-K contract events) and on supply
tightness indicators, built point-in-time and validated before use. It runs in **shadow only** (no orders).

Part of [markets.digantdc.com](https://markets.digantdc.com) (Model Hub).

| Where | What |
|---|---|
| `BRIEF.md`, `PROJECT_STATE.md` | the brief, pre-registered hypotheses and progress |
| `MODEL_CARD.json` | model card (status, monitoring, explain blocks) |
| `code/` | dataset builders and evaluation; `code/run_monthly_v1.sh` is the monthly run |
| `validation/`, `results/` | validation tests and outputs |
| `research/B27/` | 2027 AI bottleneck research (supply layers, chokepoints, candidate lists) and `ai_takeoff_model.py`, the 2027-vs-2028 scenario model behind the site's AI takeoff board |
| `launchd/` | scheduler template (replace `__HOME__`) |

Data is not included: price and fundamentals panels come from the Trading Cockpit's TradingView/IBKR pipeline
and SEC filings, and stay local (`data/` is gitignored). Research cites public sources only.
