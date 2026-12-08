from __future__ import annotations

def clamp_duration(value: float, low: float = 6.0, high: float = 60.0) -> float:
    try: v = float(value)
    except Exception: v = low
    return max(low, min(high, v))

def seconds_to_frame(t: float, fps: int) -> int:
    return int(round(float(t) * int(fps)))

def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)
