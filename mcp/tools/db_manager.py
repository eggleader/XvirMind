from __future__ import annotations

from pathlib import Path


def db_list(base: str = "database") -> dict:
    p = Path(base)
    if not p.exists():
        return {"success": False, "databases": []}
    return {"success": True, "databases": sorted([x.name for x in p.iterdir()])}
