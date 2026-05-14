from __future__ import annotations

import subprocess


class GateRunner:
    def __init__(self, gate_script: str = "gate/gate_all.sh") -> None:
        self.gate_script = gate_script

    def run(self) -> tuple[bool, str]:
        proc = subprocess.run(
            ["bash", self.gate_script], text=True, capture_output=True
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode == 0, output
