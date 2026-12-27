# Failure Log (FAILURE_LOG.md)

Record **10–15 real bugs, bad model outputs, or broken inputs** you personally triggered and diagnosed. Real failures make the best interview stories.

---

## Entry Template

Copy this block for each new failure:

```markdown
### F-001: <Short Title>
- **Stage / Date:** Stage X — YYYY-MM-DD
- **Task / Component:** `tool_lora` / `sql_lora` / `cuad_lora` / `router` / `gate` / `fallback`
- **Input (or tweak):** What prompt, Postman payload, or `.env` change triggered it?
- **Expected:** What should have happened?
- **Actual:** What actually happened (include bad token/output/error code)?
- **Root Cause:** Why did it happen?
- **Gate Result:** Caught by deterministic gate / Caught by `p10_prob` / Missed (false negative) / False escalation
- **Fix / Lesson:** What changed or what you learned?
```

---

## Logged Failures

*(None yet — add your first failure in Stage 1 when testing the eval harness and gates.)*
