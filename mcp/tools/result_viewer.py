from __future__ import annotations

from pathlib import Path


def result_list(base: str = "results") -> dict:
    p = Path(base)
    if not p.exists():
        return {"success": False, "results": []}
    return {"success": True, "results": sorted([x.name for x in p.iterdir()])}
