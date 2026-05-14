from __future__ import annotations

from pathlib import Path


def report_generate(path: str = "报告示例_疾控中心关注版.html") -> dict:
    p = Path(path)
    return {"success": p.exists(), "path": str(p)}
