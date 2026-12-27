# Architecture Decision Records (DECISIONS.md)

Write 4–5 lines every time we choose between alternatives. Keep it honest and short—this is what you'll reference in interviews when asked *"Why did you pick X over Y?"*

---

## ADR-001: $0-First Compute Strategy (Local CPU → Colab T4 → Serverless L4)
- **Date:** 2026-12-27
- **Status:** Accepted
- **Decision:** Develop and test all gateway logic, gates, and telemetry on local CPU first. Run QLoRA training, vLLM Multi-LoRA serving, and `d3.1-nano-INT4` in Google Colab free T4 (16 GB). Only spin up a serverless/spot 24 GB L4 on GCP/AWS if Colab isn't sufficient for final benchmarks.
- **Why:** Prioritizes learning internals without ongoing GPU bills. Total model weights (~8.65 GB) fit in a 16 GB T4 with FP16.
- **Trade-off:** T4 lacks native BF16 (must use FP16) and leaves less KV-cache headroom than a 24 GB L4 (~5–7 GB vs. ~13–15 GB).

---

## ADR-002: Free-Tier Tier 2 Fallback with Simulated Production Cost Math
- **Date:** 2026-12-27
- **Status:** Accepted
- **Decision:** Point Tier 2 escalation at a free-tier API (Gemini AI Studio / Groq / OpenRouter) while logging `cost_usd.frontier_api` from configurable per-1M-token rates in `.env`.
- **Why:** Gives us real HTTP latency, rate limits, timeouts, and fallback debugging at $0 while keeping Pareto curves (Tab 3 CFO Lab) realistic.
- **Trade-off:** Free-tier model latency and rate limits differ slightly from paid frontier SLAs.

---

## ADR-003: Start with CPU TF-IDF Router Before `d3.1-nano-INT4`
- **Date:** 2026-12-27
- **Status:** Accepted
- **Decision:** Build the routing interface with a CPU TF-IDF + Logistic Regression baseline first (~1 ms, $0), then swap in `vllm-sr/d3.1-nano-INT4` in Stage 3.
- **Why:** Matches Spec v2.2's required router benchmark while unblocking Stage 1–2 locally without a GPU.
- **Trade-off:** TF-IDF cannot understand nuanced semantic intent as well as a 2B non-autoregressive decision model.

---

## Upcoming Decisions (Fill In As We Build)

### ADR-004: `p10_prob` vs. `mean_prob` vs. `min_prob`
- **Status:** Pending (Stage 1 / Stage 3)
- **Context:** How should we score token-level confidence to catch single-token hallucinations (e.g., wrong SQL column name)?

### ADR-005: `sqlglot` AST + DDL Cross-Check vs. Syntax-Only Validation
- **Status:** Pending (Stage 1)
- **Context:** What kinds of SQL errors slip past syntax parsing alone?

### ADR-006: `vLLM` Multi-LoRA vs. `Ollama` / 3 Merged 3B Models
- **Status:** Pending (Stage 2)
- **Context:** Measure actual VRAM footprint, KV-cache headroom, and concurrency trade-offs.

### ADR-007: `d3.1-nano-INT4` vs. `BF16` vs. `TF-IDF` vs. Cloud Decisions API
- **Status:** Pending (Stage 3)
- **Comparison Table (fill in real numbers):**

| Engine | Accuracy | p50 / p95 Latency (ms) | VRAM (GB) | Cost / 1M Calls |
|---|---|---|---|---|
| TF-IDF + LogReg (CPU) | _TBD_ | _TBD_ | 0.0 | $0 |
| `d3.1-nano-INT4` (Colab T4) | _TBD_ | _TBD_ | ~2.48 weights | $0 (free T4) |
| `d3.1-nano-BF16` | _TBD_ | _TBD_ | ~4.43 weights | _TBD_ |
| Cloud Decisions API | _TBD_ | _TBD_ | 0.0 | _TBD_ |
