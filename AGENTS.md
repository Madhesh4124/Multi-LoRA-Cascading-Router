# AGENTS.md — Project Context for AI Agents

*(Gitignored — local/agent reference for new conversations.)*

## Project Goal
**Cost-Aware Multi-LoRA Cascading Router** (Spec Sheet v2.2) — a single-GPU inference gateway project where **Learn-As-You-Build matters more than finishing quickly**.

## Core Rules
1. **\$0-First Compute:**
   - Local dev, gates, telemetry, eval harness, and TF-IDF router run on **CPU (\$0)** with `INFERENCE_MODE=mock`.
   - Training (3 QLoRA adapters), vLLM Multi-LoRA serving, and `d3.1-nano-INT4` run in **Google Colab free T4 (16 GB, FP16)** when GPU is needed.
   - Serverless/spot 24 GB L4 (GCP/AWS) is only a final fallback if Colab T4 isn't enough.
   - Tier 2 frontier fallback uses **free-tier APIs** (Gemini AI Studio / Groq / OpenRouter) while logging simulated production `$/1M` pricing from `.env`.
2. **Learn-As-You-Build Pre-Merge Rule:**
   Before asking the user to accept any major implementation file, provide in plain English (no code dumps):
   1. Trace what goes **IN**, what transforms happen, and what comes **OUT** in 5 short bullets.
   2. The **#1 trade-off** made here + **1 alternative** we could have picked.
   3. **1 weird input / manual Postman or `curl` payload / `.env` tweak** that breaks it so the user can test it themselves (no Postman plugin — user tests manually to learn).
3. **Coding Style:**
   - Follow `karpathy-guidelines` (surgical changes, surface assumptions, clear verification criteria) and `ponytail` (smallest working solution, no bloat/premature abstractions).
   - Use `impeccable` only when building/polishing the Stage 4 React Control Plane.
   - Do **not** commit `.env`, model weights/adapters, `AGENTS.md`, or `SKILLS_AND_PLUGINS.md`.
4. **Check Docs First:**
   - `README.md` — overview, \$0 strategy, phased roadmap
   - `DECISIONS.md` — ADRs (ADR-001..003 already accepted; keep updating)
   - `LEARNING_LOG.md` — Stage 1–4 exercises and 60s whiteboard script
   - `FAILURE_LOG.md` — real bugs & gate failures the user triggers
   - `SKILLS_AND_PLUGINS.md` — how to activate/use skills and plugins

## Key Spec v2.2 Facts
- **Base Generator:** `Qwen/Qwen2.5-3B-Instruct` (36 layers, `hidden_size=2048`, GQA: 16 Q-heads / 2 KV-heads, `head_dim=128`, ~6.0 GB FP16/BF16).
- **LoRA Adapters (r=16, alpha=32, ~55 MB each):**
  - Tier 0 (`base`): Structured formatting & classification (zero-shot, 200 eval prompts)
  - Adapter 1 (`tool_lora`): `Salesforce/xlam-function-calling-60k` (300 eval) — Gate: JSON + Pydantic v2
  - Adapter 2 (`sql_lora`): `b-mc2/sql-create-context`, eval Spider dev (300) — Gate: `sqlglot` AST + DDL cross-check
  - Adapter 3 (`cuad_lora`): CUAD (250 eval) — Gate: JSON + exact source substring
- **Router:** `vllm-sr/d3.1-nano` (2.21B; ~2.48 GB INT4 / ~4.43 GB BF16, single non-autoregressive pass). Baseline: CPU TF-IDF + LogReg.
- **Confidence Gate:** `p10_prob` and `min_prob` (benchmarked against `mean_prob`) vs. task threshold `tau`.
- **VRAM Budget:** ~8.65 GB co-served weights (fits on 16 GB Colab T4 or 24 GB L4).

## Current Status
- Initial repo setup, Learn-As-You-Build docs, `.gitignore`, `.env.example`, `requirements.txt`, and `Makefile` are committed and pushed on `main`.
- **Project code has NOT started yet.** Next step: **Stage 1** (unified telemetry schema + deterministic gates + mock engine).
