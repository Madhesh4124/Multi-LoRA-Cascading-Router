# Learn-As-You-Build Playbook (LEARNING_LOG.md)

Finishing this repo is secondary to **understanding how every piece works and why**. Follow this checklist at each stage.

---

## Pre-Merge Review Rule (Use Before Accepting Any Major File)

Before merging any implementation file written with an AI coding agent, ask:

> "Before I accept this file, do three things in plain English (no code dumps):
> 1. Trace what goes IN, what transforms happen, and what comes OUT in 5 short bullets.
> 2. Tell me the #1 technical trade-off you made here and 1 alternative we could have picked.
> 3. Give me 1 weird Postman input or `.env` tweak that will break this file so I can test it myself."

---

## Stage 1: Baseline, Gates & Adapter 1 (`tool_lora`)
**Concepts to understand:**
- Why QLoRA freezes base weights $W_0$ and only trains small low-rank matrices $A$ and $B$.
- What token logprobs mean (`prob = exp(logprob)`) and why `p10_prob` catches single-token mistakes better than `mean_prob`.
- Why AST + DDL schema checking beats raw regex or string matching.

**15-minute hands-on exercises:**
- [ ] Open 5 eval JSON rows where `Qwen2.5-3B` got SQL/JSON wrong. Find the exact token where probability dropped.
- [ ] Review `gate.py` with the 3-point prompt above and note 1 input that fools it.
- [ ] Send that exact bad input via Postman/`curl` and log it in `FAILURE_LOG.md`.

**My Stage 1 notes:**
- _TBD_

---

## Stage 2: Multi-LoRA & KV-Cache Load Test (Colab T4)
**Concepts to understand:**
- How vLLM holds 1 base model + 3 tiny LoRA slices in VRAM simultaneously.
- What KV-cache is and why saving model-weight VRAM boosts concurrency.
- Difference between `p50` (typical) and `p95` (slowest 5%) latency.

**15-minute hands-on exercises:**
- [ ] Read `nvidia-smi` output before and after loading 3 LoRAs (notice how little VRAM moves).
- [ ] Stop the inference backend while FastAPI is running, send a request, and inspect the error response.

**My Stage 2 notes:**
- _TBD_

---

## Stage 3: `d3.1-nano` Router & Pareto Sweep
**Concepts to understand:**
- How non-autoregressive decision models (`d3.1-nano`) output class probabilities in 1 forward pass with **no generated tokens**.
- Why INT4 saves VRAM (~2.48 GB vs. ~4.43 GB BF16) even though compute unpacks to BF16/FP16.
- How threshold `tau` trades accuracy against cost and latency penalty.

**15-minute hands-on exercises:**
- [ ] Send an ambiguous prompt to `d3.1-nano` and inspect all 4 class probabilities.
- [ ] Fill out the router comparison table in `DECISIONS.md` (ADR-007).
- [ ] Break your Tier 2 API key in `.env` and verify graceful fallback behavior.

**My Stage 3 notes:**
- _TBD_

---

## Stage 4: Control Plane & Packaging
**Concepts to understand:**
- How FastAPI streams Server-Sent Events (SSE) to React.
- How static Replay Mode renders real GPU traces with $0 runtime cost.
- Exact `Qwen2.5-3B` GQA shapes (`q_proj`: 2048→2048 with 16 Q-heads; `k_proj`/`v_proj`: 2048→256 with 2 KV-heads).

**15-minute hands-on exercises:**
- [ ] Explain Tab 1 & Tab 2 out loud for 90 seconds without reading notes.
- [ ] Pick 2 real failures from `FAILURE_LOG.md` and rehearse them as interview stories.

---

## 60-Second Whiteboard Script (Draft)

Fill in your own words as you build each stage:
1. **Request arrives** → FastAPI receives prompt + task metadata.
2. **Router** → `d3.1-nano` (or TF-IDF baseline) outputs calibrated probabilities across `[base, tool_lora, sql_lora, cuad_lora]` in one pass.
3. **Local Generation** → `Qwen2.5-3B-Instruct` in vLLM runs GQA + active rank-16 LoRA bypass (`h -> A -> B * alpha/r`) and emits token logprobs.
4. **Dual Gate** → Deterministic check (`Pydantic` / `sqlglot`+DDL / substring) **and** confidence check (`p10_prob >= tau`).
5. **Return or Escalate** → If both pass, return local output. Otherwise retry Tier 2 frontier API and log reason, latency penalty, and cost delta.
