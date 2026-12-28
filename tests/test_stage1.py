"""Tiny Stage 1 pytest template — copy this pattern to test edge cases."""

from src.confidence import check_confidence, score_logprobs


def test_p10_catches_single_low_confidence_token() -> None:
    # 8 confident tokens (~0.95) + 2 uncertain tokens (~0.30)
    # mean ≈ 0.82 (passes tau=0.80), p10 ≈ 0.30 (caught!)
    logprobs = [-0.05] * 8 + [-1.20] * 2
    scores = score_logprobs(logprobs)

    passed_mean, _ = check_confidence(scores, signal="mean_prob", tau=0.80)
    passed_p10, reason = check_confidence(scores, signal="p10_prob", tau=0.80)

    assert passed_mean is True
    assert passed_p10 is False
    assert reason is not None and reason.startswith("low_confidence:p10_prob=")
