from __future__ import annotations

from typing import Iterable


DEFAULT_THRESHOLDS: dict[str, int] = {
    "aphid": 10,
    "armyworm": 8,
    "beetle": 12,
    "cutworm": 6,
    "locust": 5,
}


def evaluate_thresholds(
    device_id: str,
    pest_counts: dict[str, int],
    thresholds: dict[str, int] | None = None,
) -> Iterable[dict]:
    active_thresholds = thresholds or DEFAULT_THRESHOLDS
    for pest_type, count in pest_counts.items():
        threshold = active_thresholds.get(pest_type, 10)
        if count >= threshold:
            yield {
                "device_id": device_id,
                "pest_type": pest_type,
                "count": count,
                "threshold": threshold,
                "message": f"{pest_type} count {count} exceeded threshold {threshold}",
            }
