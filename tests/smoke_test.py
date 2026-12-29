#!/usr/bin/env python3
"""Offline smoke test for BeeEvidenceBench.

Runs on Linux, Windows and macOS in CI. No network access:
- citation-check/check.py compiles and imports
- title/author normalization behaves as documented
- the acceptance set and the sample extraction are valid JSON
  with the expected shape
"""
import importlib.util
import json
import platform
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_PY = ROOT / "citation-check" / "check.py"


def load_check_module():
    spec = importlib.util.spec_from_file_location("citation_check", CHECK_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    print(f"system={platform.system()} machine={platform.machine()} "
          f"python={sys.version.split()[0]}")

    py_compile.compile(str(CHECK_PY), doraise=True)
    check = load_check_module()

    # Normalization: accents stripped, case/punctuation folded.
    assert check.norm("Łódź: A Study!") == "lodz a study", check.norm("Łódź: A Study!")
    assert check.norm("Honey-Bee  Learning") == "honey bee learning"
    assert check.surname_norm("Van Der Berg") == "vanderberg"

    # Acceptance set: 25 real + 5 fabricated references.
    test_set = json.loads(
        (ROOT / "citation-check" / "test_set.json").read_text(encoding="utf-8"))
    assert isinstance(test_set, list) and len(test_set) == 30, len(test_set)
    for item in test_set:
        assert {"id", "doi", "title", "first_author", "year"} <= set(item), item

    # Recorded acceptance results stay readable.
    results = json.loads(
        (ROOT / "citation-check" / "results.json").read_text(encoding="utf-8"))
    assert isinstance(results, list) and len(results) == 30, len(results)

    # Sample extraction example is valid JSON.
    sample = json.loads(
        (ROOT / "examples" / "sample-extraction.json").read_text(encoding="utf-8"))
    assert sample, "sample-extraction.json is empty"

    print("smoke test OK")


if __name__ == "__main__":
    main()
