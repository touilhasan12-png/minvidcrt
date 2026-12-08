from __future__ import annotations
import math

SAFE_RADIUS = {
    "villager": 0.65,
    "chicken": 0.35,
    "human": 0.55,
    "tnt": 0.55,
    "prop": 0.45,
}

def radius(kind: str) -> float:
    return SAFE_RADIUS.get((kind or "prop").lower(), 0.5)

def too_close(a, b, margin=0.18) -> bool:
    ax, ay, az = a["pos"]; bx, by, bz = b["pos"]
    d = math.sqrt((ax-bx)**2 + (az-bz)**2)
    return d < radius(a.get("type")) + radius(b.get("type")) + margin

def separate_actors(actors):
    """Deterministically push actors apart on X until all safety margins pass."""
    actors = [dict(a) for a in actors]
    for _ in range(24):
        changed = False
        for i in range(len(actors)):
            for j in range(i+1, len(actors)):
                if too_close(actors[i], actors[j]):
                    actors[i]["pos"][0] -= 0.18
                    actors[j]["pos"][0] += 0.18
                    changed = True
        if not changed: break
    return actors
