from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

from machines import build_machine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"

TEST_CASES: Dict[str, List[str]] = {
    "unary_increment": ["1", "11", "111111"],
    "binary_increment": ["0", "1", "0111", "101011"],
    "binary_addition": ["0#0", "1#1", "101#11", "011#001", "111#1", "1001#101"],
    "binary_multiplication": ["0#0", "1#1", "101#11", "01#011"],
    "binary_exponentiation": [
        "0#0",
        "11#11",
        "101#011",
        "1111111#1001",
        "00000001#1",
        "1#0101",
    ],
    "palindrome_checker": ["abba", "ababa", "abab", "aabb"],
    "anbn_recognizer": ["", "ab", "aabb", "aaabbb", "aba", "abb", "bbaa"],
    "copy_language_checker": ["#", "abba#abba", "abba#abbb", "ab#abaa"],
    "duplicated_separated_patterns": ["##", "aa#bb#aa", "aa#bbb#aa", "aa#bb#aaa"],
    "unary_multiplication": ["#", "1#1", "11#111", "111#11"],
    "unary_exponentiation": ["1#", "11#111", "11111#1111", "111111#1", "11#11111"],
    "sorting_tm": ["", "1010", "1100101", "11001011100101", "101001011010101"],
    "dyck_parentheses": ["", "()", "(()())", "())(", "(()"],
    "bounded_halting_checker": ["#", "111#111", "1111#111", "11#11111"],
    "head_repositioning_stress": ["1", "1111", "11111111"],
    "marker_memory_simulation": ["a", "abba", "babaabb"],
    "multiple_track_encoding_simulation": ["0", "1010", "111000111"],
    "busy_beaver_3": [""],
    "busy_beaver_4": [""],
    "busy_beaver_5": [""],
}


def run_cpp(executable: Path, machine_name: str, input_tape: str) -> Dict[str, object]:
    command = [str(executable), "run", machine_name, input_tape]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)

    if completed.returncode != 0:
        raise RuntimeError(
            f"C++ command failed: {' '.join(command)}\n"
            f"stdout: {completed.stdout}\n"
            f"stderr: {completed.stderr}"
        )

    payload = completed.stdout.strip().splitlines()
    if not payload:
        raise RuntimeError(f"No output from C++ command: {' '.join(command)}")

    return json.loads(payload[-1])


def run_python(machine_name: str, input_tape: str) -> Dict[str, object]:
    machine = build_machine(machine_name)
    result = machine.run(input_tape)

    return {
        "machine": machine_name,
        "input": input_tape,
        "accepted": result.accepted,
        "halt_reason": result.halt_reason,
        "steps": result.steps,
        "final_tape": result.tape_output,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare Python and C++ Turing machine outputs.")
    parser.add_argument(
        "--exe",
        type=Path,
        default=PROJECT_ROOT / "cpp" / "build" / "tm_cli.exe",
        help="Path to the tm_cli executable",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=RESULTS_DIR / "cross_language_validation.json",
        help="Where to write validation report",
    )
    args = parser.parse_args()

    executable = args.exe.resolve()
    if not executable.exists():
        print(f"[compare] Missing executable: {executable}", file=sys.stderr)
        return 2

    mismatches: List[Dict[str, object]] = []
    checked = 0

    for machine_name, inputs in TEST_CASES.items():
        for input_tape in inputs:
            py_result = run_python(machine_name, input_tape)
            cpp_result = run_cpp(executable, machine_name, input_tape)
            checked += 1

            if (
                py_result["accepted"] != cpp_result.get("accepted")
                or py_result["halt_reason"] != cpp_result.get("halt_reason")
                or py_result["steps"] != cpp_result.get("steps")
                or py_result["final_tape"] != cpp_result.get("final_tape")
            ):
                mismatches.append(
                    {
                        "machine": machine_name,
                        "input": input_tape,
                        "python": py_result,
                        "cpp": cpp_result,
                    }
                )

    report = {
        "checked_cases": checked,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)

    print(f"[compare] Cases checked: {checked}")
    print(f"[compare] Mismatches: {len(mismatches)}")
    print(f"[compare] Report: {args.output}")

    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
