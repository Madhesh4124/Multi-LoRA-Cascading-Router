# Cost-Aware Multi-LoRA Cascading Router

A **learn-as-you-build** single-GPU inference gateway project based on Spec Sheet v2.2.

Instead of paying frontier API prices for every prompt or blindly trusting a small local model, the gateway:
1. Routes each prompt with calibrated probabilities across `[base, tool_lora, sql_lora, cuad_lora]`.
2. Generates locally using `Qwen2.5-3B-Instruct` + the matching rank-16 QLoRA adapter (in vLLM).
3. Verifies output with a **deterministic gate** (Pydantic v2 / `sqlglot` AST + DDL / JSON + substring check) and a **tail-sensitive confidence gate** (`p10_prob`, `min_prob` vs. `mean_prob`).
4. Escalates uncertain or invalid outputs to a **Tier 2 frontier API** and logs full per-request telemetry.

---

## Compute Strategy ($0-First)

| Phase | Where It Runs | Est. Cost |
|---|---|---|
| **Local dev & gate testing** | Local CPU (mock/recorded engine + TF-IDF router) | $0 |
| **QLoRA training, vLLM & `d3.1-nano-INT4`** | Google Colab free T4 (16 GB, FP16) | $0 |
| **Tier 2 Frontier fallback** | Free-tier APIs (Gemini / Groq / OpenRouter) with simulated $/1M pricing in telemetry | $0 |
| **Optional final L4 benchmark** | Serverless/spot L4 (24 GB) on GCP/AWS only if Colab T4 isn't enough | ~$1–$2 |

> **VRAM note (Spec v2.2):** `Qwen2.5-3B` (FP16 ≈ 6.0 GB) + 3 LoRAs (≈ 0.17 GB) + `d3.1-nano-INT4` (≈ 2.48 GB) ≈ **8.65 GB weights**. That fits on a free **16 GB Colab T4** (tighter KV-cache than a 24 GB L4, so final concurrency numbers can optionally run on an L4 later).

---

## Phased Roadmap

- [ ] **Stage 1: Baseline, Gates & Adapter 1 (`tool_lora`)** — Eval harness, deterministic gates (Pydantic, `sqlglot` + DDL, substring), unified JSON telemetry logger (`mean_prob`, `p10_prob`, `min_prob`), and Adapter 1 trained in Colab.
- [ ] **Stage 2: Multi-LoRA & KV-Cache Load Test** — Train Adapters 2 (SQL) & 3 (CUAD), co-serve all 3 in vLLM, compare weight vs. KV-cache VRAM and p50/p95 latency.
- [ ] **Stage 3: `d3.1-nano` Router & Pareto Sweep** — Benchmark TF-IDF (CPU) vs. `d3.1-nano-INT4` (Colab) vs. cloud API baseline; sweep `tau` in `[0.1, 0.95]` + 100-sample misrouting stress test.
- [ ] **Stage 4: Control Plane & Packaging** — 4-tab React dashboard (Live SSE + $0 Static Replay Mode), Docker Compose, optional Terraform L4 script, README GIF, and complete logs.

---

## Learn-As-You-Build Docs

Start here and keep these updated yourself—they are your interview cheat sheet:
- [`LEARNING_LOG.md`](LEARNING_LOG.md) — Stage-by-stage concepts, 15-minute hands-on exercises, and the 60-second whiteboard script.
- [`DECISIONS.md`](DECISIONS.md) — Short Architecture Decision Records (ADRs) for every trade-off we make.
- [`FAILURE_LOG.md`](FAILURE_LOG.md) — Real bugs, bad predictions, and gate edge cases you trigger and diagnose.

---

## Quick Local Setup (CPU, $0)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

*(Or run `make setup` if `make` is installed.)*
