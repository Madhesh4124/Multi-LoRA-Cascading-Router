"""Token logprob confidence scoring and threshold gating."""

from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from src.telemetry import ConfidenceSignal


class ConfidenceScores(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mean_prob: float = Field(ge=0.0, le=1.0)
    p10_prob: float = Field(ge=0.0, le=1.0)
    min_prob: float = Field(ge=0.0, le=1.0)
    token_count: int = Field(ge=0)


def score_logprobs(logprobs: Sequence[float]) -> ConfidenceScores:
    """Convert token logprobs to summary probabilities (mean, p10, min)."""
    if not logprobs:
        return ConfidenceScores(
            mean_prob=0.0, p10_prob=0.0, min_prob=0.0, token_count=0
        )

    for lp in logprobs:
        # Reject raw probabilities (>0) or NaN/Inf loudly instead of silently clamping.
        if not math.isfinite(lp) or lp > 0.0:
            raise ValueError(f"Expected finite logprob <= 0.0, got {lp!r}")

    probs = np.exp(np.asarray(logprobs, dtype=np.float64))
    return ConfidenceScores(
        mean_prob=round(float(np.mean(probs)), 6),
        p10_prob=round(float(np.percentile(probs, 10)), 6),
        min_prob=round(float(np.min(probs)), 6),
        token_count=len(logprobs),
    )


def check_confidence(
    scores: ConfidenceScores,
    *,
    signal: ConfidenceSignal = "p10_prob",
    tau: float = 0.75,
) -> tuple[bool, str | None]:
    """Return (passed, reason) comparing the chosen signal against tau."""
    if scores.token_count == 0:
        return False, "empty_logprobs"

    value = getattr(scores, signal)
    if value < tau:
        return False, f"low_confidence:{signal}={value:.4f}<tau={tau:.4f}"
    return True, None
