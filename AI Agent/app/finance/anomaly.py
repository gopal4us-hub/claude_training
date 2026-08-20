"""Anomaly detection: robust z-score (MAD) and IQR (CLAUDE.md section 6.4).

Outputs are always "review required" candidates with reason/magnitude/source
and a confidence label - never a fraud or error accusation.
"""
from __future__ import annotations

from dataclasses import dataclass

MIN_SAMPLE_SIZE = 5


@dataclass
class AnomalyCandidate:
    account: str
    period: str
    value: float
    method: str
    magnitude: float
    reason: str
    confidence: str  # low, medium, high
    source: str
    status: str = "review_required"


def _median(values: list[float]) -> float:
    s = sorted(values)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2


def _mad(values: list[float], median: float) -> float:
    deviations = [abs(v - median) for v in values]
    return _median(deviations)


def detect_mad_outliers(
    account: str, periods: list[str], values: list[float], sources: list[str], threshold: float = 3.5
) -> list[AnomalyCandidate]:
    if len(values) < MIN_SAMPLE_SIZE:
        return []
    median = _median(values)
    mad = _mad(values, median)
    if mad == 0:
        return []
    candidates = []
    for period, value, source in zip(periods, values, sources):
        robust_z = 0.6745 * (value - median) / mad
        if abs(robust_z) >= threshold:
            confidence = "high" if abs(robust_z) >= threshold * 1.5 else "medium"
            candidates.append(
                AnomalyCandidate(
                    account=account,
                    period=period,
                    value=value,
                    method="robust_z_mad",
                    magnitude=round(robust_z, 4),
                    reason=f"Robust z-score {round(robust_z, 2)} exceeds threshold {threshold} (median={median}, MAD={mad})",
                    confidence=confidence,
                    source=source,
                )
            )
    return candidates


def detect_iqr_outliers(
    account: str, periods: list[str], values: list[float], sources: list[str], k: float = 1.5
) -> list[AnomalyCandidate]:
    if len(values) < MIN_SAMPLE_SIZE:
        return []
    s = sorted(values)
    n = len(s)
    q1 = s[n // 4]
    q3 = s[(3 * n) // 4]
    iqr = q3 - q1
    if iqr == 0:
        return []
    lower_bound = q1 - k * iqr
    upper_bound = q3 + k * iqr
    candidates = []
    for period, value, source in zip(periods, values, sources):
        if value < lower_bound or value > upper_bound:
            candidates.append(
                AnomalyCandidate(
                    account=account,
                    period=period,
                    value=value,
                    method="iqr",
                    magnitude=round(min(abs(value - lower_bound), abs(value - upper_bound)), 4),
                    reason=f"Value {value} outside IQR bounds [{round(lower_bound, 4)}, {round(upper_bound, 4)}] (Q1={q1}, Q3={q3})",
                    confidence="medium",
                    source=source,
                )
            )
    return candidates
