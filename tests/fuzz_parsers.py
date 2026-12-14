"""Fuzz public-guard, Scoop manifest validation, and TOML parsing with Atheris.

python3 tests/fuzz_parsers.py CORPUS_DIR -max_total_time=60
"""

from __future__ import annotations

import functools
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING

import atheris

if TYPE_CHECKING:
    from types import ModuleType

ROOT = Path(__file__).resolve().parent.parent
GUARD_SCRIPT = ROOT / "scripts" / "public-guard.sh"
BASH = shutil.which("bash") or "/bin/bash"
CANARY = "LB_FUZZ_CANARY_9821"


def clean_text(raw: str) -> str:
    return raw.replace("\x00", "")


@functools.lru_cache(maxsize=1)
def _load_validator_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "validate_manifest",
        ROOT / "tests" / "validate_manifest.py",
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load validate_manifest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fuzz_public_guard(provider: atheris.FuzzedDataProvider) -> None:
    include_canary = provider.ConsumeBool()
    payload = clean_text(provider.ConsumeUnicodeNoSurrogates(2048))
    if include_canary:
        payload = f"{payload}\n{CANARY}\n"

    with tempfile.TemporaryDirectory() as tmp:
        payload_file = Path(tmp) / "payload.txt"
        payload_file.write_text(payload, encoding="utf-8")
        env = os.environ.copy()
        env["PUBLIC_GUARD_TERMS"] = f"test\t={CANARY}"
        env.pop("PUBLIC_GUARD_TERMS_FILE", None)
        result = subprocess.run(
            [BASH, str(GUARD_SCRIPT), "text", f"payload={payload_file}"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        assert CANARY not in result.stdout, "canary leaked to stdout"
        assert CANARY not in result.stderr, "canary leaked to stderr"
        if include_canary:
            assert result.returncode == 1, f"canary missed: rc={result.returncode}"
        else:
            assert result.returncode in (0, 1), f"guard error: rc={result.returncode}"


def fuzz_manifest_and_toml(provider: atheris.FuzzedDataProvider) -> None:
    toml_text = clean_text(provider.ConsumeUnicodeNoSurrogates(1024))
    try:
        parsed_toml = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError:
        pass
    else:
        assert isinstance(parsed_toml, dict)

    manifest_text = clean_text(provider.ConsumeUnicodeNoSurrogates(2048))
    validator = _load_validator_module()
    try:
        version, url, expected_hash = validator.validate_manifest_text(manifest_text)
    except (json.JSONDecodeError, TypeError, ValueError):
        return
    assert isinstance(version, str)
    assert url.startswith("https://github.com/LogBrewCo/cli/releases/download/")
    assert len(expected_hash) == 64


def test_one_input(data: bytes) -> None:
    provider = atheris.FuzzedDataProvider(data)
    if provider.ConsumeBool():
        fuzz_public_guard(provider)
    else:
        fuzz_manifest_and_toml(provider)


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
