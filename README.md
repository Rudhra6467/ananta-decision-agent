# Ananta: an open, auditable AI trading co-pilot (paper only)

**Status, 28 Nov 2026.** Ananta is a solo-built AI trading co-pilot for retail investors, focused first on India (NSE, through Zerodha's Kite API) with a crypto side on hold. It runs every day **on paper only**: no real money, and no order path is switched on. It is judged by the quality of its decisions, not by profit.

**Where the work is.** This branch (`main`) is the older crypto-era agent. The active work lives on two branches of this repository:

| Branch | What it holds |
|---|---|
| [`jarvis-4`](https://github.com/Rudhra6467/ananta-decision-agent/tree/jarvis-4) | The app and the agent: the FastAPI service, the iPhone/web app's server side, the voice and Ask, the open list, the nightly checks, the change book (`docs/knowledge/changes.jsonl`). |
| [`records`](https://github.com/Rudhra6467/ananta-decision-agent/tree/records) | India: the data lake jobs, the paper books (options line, managed stock book), every study's pre-registration and result (`india/registrations/`), the daily review pages, the pre-live tests, the go-live checklist. |

The research database lives in [ananta-quant-research-db](https://github.com/Rudhra6467/ananta-quant-research-db); the original dashboard in [Ananta](https://github.com/Rudhra6467/Ananta).

**How it works, in short.**
- **Every rule is pre-registered:** its question, data split and pass mark are written and committed before it is tested. Results, including failures, are published as they come.
- **Paper books are hash-chained ledgers,** scored every night against simple yardsticks: random picks, "do nothing", the index fund.
- **Sealed years:** recent market years are kept sealed and opened once per study.
- **Stress tests:** a stress test replays past crashes.
- **Independent graders:** separate agents audit Ananta's answers and code.
- **Real money is gated:** nothing goes live before 30 clean sessions in a row, a written go-live checklist and the owner's written yes.

**Not financial advice.** This is a research and engineering project. Nothing in it is a recommendation to buy or sell anything.

License: [MIT](LICENSE).

---

# Agent Ananta

AI decision / co-pilot layer for the [Ananta](https://github.com/Rudhra6467/Ananta) trading system.

Ananta owns **truth** (market, portfolio, strategies, orders, fills).  
Agent Ananta owns **interpretation, ranking, decisions, explanation, and learning**.

Built with LangGraph. Paper mode only until a Trust Report exists.

## Current phase (2026-08-23)

Wave A **WATCH**. S1–S4 + live vs historical compare **done**. S5 **parked** (tape accumulating).  
Decision Intelligence **foundation now**: typed TAKE/SKIP/WAIT, SAFE/MODERATE/AGGRESSIVE profiles, hard gates outside the LLM.

```text
lab system | lab profile | lab di | lab gates | lab paper-sim | lab experiments
```

`python -m src.intelligence system` works even if `main.py` is the recovery stub.

Emergent hosting is expired. **Do not depend on the Ananta website.** Run the Ananta **backend** locally and point this agent at it.

```text
Agent Ananta  →  Contract/API  →  Ananta backend  →  DB / strategies / execution
```

The UI is just another client of the same backend. See [docs/LOCAL_LOOP.md](docs/LOCAL_LOOP.md) and [docs/ROADMAP.md](docs/ROADMAP.md).

## Local lab loop

1. Start Ananta backend (Ananta repo: `docs/LOCAL_BACKEND.md`).
2. Copy `.env.example` → `.env` and set:

```text
ANANTA_BASE_URL=http://127.0.0.1:8001
ANANTA_EMAIL=...
ANANTA_PASSWORD=...
```

3. Run the agent CLI (see `main.py`). Prove:

```text
status → monitor → sell ARB 1.0 → yes
```

4. Check portfolio/trades **and** local ledgers (`decision_log.json`, `cycle_log.jsonl`, `opportunity_log.jsonl`).

Do not bypass login. Do not write Mongo from the agent.

## Docs

| Doc | Purpose |
|-----|---------|
| [docs/ROADMAP.md](docs/ROADMAP.md) | Locked roadmap |
| [docs/LOCAL_LOOP.md](docs/LOCAL_LOOP.md) | Backend-first operating mode |
| [docs/AGENT_CONTRACT_V0.md](docs/AGENT_CONTRACT_V0.md) | Shared contract with Ananta |
| [docs/LABORATORY_CHARTER.md](docs/LABORATORY_CHARTER.md) | Lab rules |
| [AGENTS.md](AGENTS.md) | Operating contract for coding agents |
