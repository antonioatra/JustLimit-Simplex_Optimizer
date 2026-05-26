import subprocess
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]
FLOW_SCRIPT = Path(__file__).with_name("base_ref_m1_v2_flow.py")


def test_base_ref_m1_v2_real_csv_flow() -> None:
    result = subprocess.run(
        [sys.executable, str(FLOW_SCRIPT)],
        cwd=BACKEND_ROOT,
        text=True,
        capture_output=True,
        timeout=120,
    )

    assert result.returncode == 0, (
        f"stdout:\n{result.stdout}\n\nstderr:\n{result.stderr}"
    )
    assert "base_ref_m1_v2 integration ok" in result.stdout
