"""Unified per-request telemetry schema and simulated production cost math."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AdapterName = Literal["base", "tool_lora", "sql_lora", "cuad_lora"]
ConfidenceSignal = Literal["mean_prob", "p10_prob", "min_prob"]


class CostBreakdown(BaseModel):
    model_config = ConfigDict(extra="forbid")

    local_gpu: float = 0.0
    frontier_api: float = 0.0


class TelemetryRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    inference_mode: str = "mock"
    router_engine: str = "tfidf"
    selected_adapter: AdapterName
    router_probs: dict[AdapterName, float]

    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    latency_ms: float = Field(ge=0.0)

    mean_prob: float = Field(ge=0.0, le=1.0)
    p10_prob: float = Field(ge=0.0, le=1.0)
    min_prob: float = Field(ge=0.0, le=1.0)
    confidence_signal: ConfidenceSignal = "p10_prob"
    tau: float = Field(ge=0.0, le=1.0)
    confidence_passed: bool

    gate_passed: bool
    gate_reason: str | None = None
    escalated: bool
    escalation_reason: str | None = None
    cost_usd: CostBreakdown = Field(default_factory=CostBreakdown)


def compute_cost_usd(
    *,
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
    escalated: bool,
) -> CostBreakdown:
    """Estimate simulated production $/request from .env pricing rates."""
    gpu_per_hr = float(os.getenv("GPU_COST_PER_HOUR_USD", "0.70"))
    util = max(float(os.getenv("GPU_UTILIZATION_PCT", "50")) / 100.0, 0.01)
    local_gpu = (gpu_per_hr / util) * (latency_ms / 3_600_000.0)

    frontier_api = 0.0
    if escalated:
        in_rate = float(os.getenv("FRONTIER_INPUT_USD_PER_1M", "0.30"))
        out_rate = float(os.getenv("FRONTIER_OUTPUT_USD_PER_1M", "2.50"))
        frontier_api = (
            input_tokens * in_rate + output_tokens * out_rate
        ) / 1_000_000.0

    return CostBreakdown(
        local_gpu=round(local_gpu, 8),
        frontier_api=round(frontier_api, 8),
    )


def append_telemetry(record: TelemetryRecord, path: str | Path | None = None) -> Path:
    """Append one validated telemetry record as a single JSONL line."""
    target = Path(path or os.getenv("TELEMETRY_LOG_PATH", "logs/telemetry.jsonl"))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")
    return target
