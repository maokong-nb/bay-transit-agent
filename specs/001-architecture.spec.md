# Spec 001: BayTransit Copilot — GBA Intermodal MCP Agent, Pareto Solver & NL2SQL

## 1. Context & Problem Statement
Cross-border travel across the Greater Bay Area spans rail, ferry, HZMB shuttle, and cross-border bus with conflicting preferences (time vs cost vs transfers) and stochastic port delays.

## 2. Goals & Non-Goals
- **Goals**:
  - Separate soft preferences (`weight_time`, `weight_cost`, `weight_wait`) from hard constraints (`max_fare`, `arrive_by`, `blocked_modes`).
  - Expose deterministic MCP 3-tool server (`list_transit_stations`, `plan_transit`, `simulate_transit_route`) + Pareto frontier solver + Monte Carlo stress sweep.
  - Provide Read-Only SQLite NL2SQL (`/nl2sql`) over the 11-station, 67-service schedule database with `SELECT`-only safety validation.
- **Non-Goals**:
  - Uses curated static timetable snapshots (`transit/fixtures/`), not live ticket-booking APIs.

## 3. API Contracts
- `POST /plan` → `{ status: "ok"|"clarify"|"no_route", routes, solver_ms }`
- `POST /simulate` & `POST /stress-test` → Monte Carlo connection success rate & P90 arrival.
- `POST /chat` → Multi-turn MCP agent with `telemetry: { chat_ms, tool_calls, context_tokens_est }`.
- `POST /nl2sql` → Read-only SQL generation + execution over `stations` & `services`.
- `GET /eval` → 5-scenario online benchmark (`100%` pass rate).

## 4. Acceptance Criteria (CI Gate)
- `python -m pytest tests/ -q` must pass 100% on every push/PR (`ubuntu-latest`).
