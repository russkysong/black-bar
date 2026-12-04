"""Model libraries must stay offline unless downloads are explicitly allowed."""

from __future__ import annotations

import json
import os
import subprocess
import sys

KEYS = [
    "HF_HUB_OFFLINE",
    "TRANSFORMERS_OFFLINE",
    "HF_DATASETS_OFFLINE",
    "HF_HUB_DISABLE_TELEMETRY",
    "PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK",
]

PROBE = (
    "import json, os, redactor;"
    "import huggingface_hub.constants as c;"
    f"print(json.dumps({{'env': {{k: os.environ.get(k) for k in {KEYS!r}}}, 'hub_offline': c.HF_HUB_OFFLINE}}))"
)


def _probe(extra_env: dict[str, str]) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in KEYS and k != "REDACTOR_ALLOW_MODEL_DOWNLOADS"}
    env.update(extra_env)
    out = subprocess.run([sys.executable, "-c", PROBE], env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_importing_redactor_forces_offline_before_hub_loads():
    result = _probe({"HF_HUB_OFFLINE": "0"})
    assert result["env"]["HF_HUB_OFFLINE"] == "1"
    assert result["env"]["TRANSFORMERS_OFFLINE"] == "1"
    assert result["env"]["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] == "True"
    assert result["hub_offline"] is True


def test_explicit_opt_in_allows_downloads():
    result = _probe({"REDACTOR_ALLOW_MODEL_DOWNLOADS": "1"})
    assert result["env"]["HF_HUB_OFFLINE"] is None
    assert result["hub_offline"] is False
