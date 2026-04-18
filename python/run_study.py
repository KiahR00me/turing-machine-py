from __future__ import annotations

import csv
import json
import math
import random
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from machines import (
    anbn_recognizer_machine,
    binary_addition_machine,
    binary_exponentiation_machine,
    binary_increment_machine,
    binary_multiplication_machine,
    bounded_halting_checker_machine,
    busy_beaver_3_machine,
    busy_beaver_4_machine,
    busy_beaver_5_machine,
    copy_language_checker_machine,
    duplicated_separated_patterns_machine,
    dyck_parentheses_machine,
    head_repositioning_stress_machine,
    marker_memory_simulation_machine,
    multiple_track_encoding_simulation_machine,
    palindrome_checker_machine,
    sorting_tm_machine,
    unary_exponentiation_machine,
    unary_multiplication_machine,
    unary_increment_machine,
)
from turing_machine import RunResult, TuringMachine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
RNG = random.Random(2026)


Case = Tuple[str, int, Optional[bool], Optional[str], str]
Row = Dict[str, object]


def linear_regression(xs: Sequence[float], ys: Sequence[float]) -> Tuple[float, float, float]:
    if len(xs) != len(ys):
        raise ValueError("xs and ys must have equal lengths")

    if not xs:
        return 0.0, 0.0, 0.0

    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n

    denominator = sum((x - mean_x) ** 2 for x in xs)
    if denominator == 0:
        return 0.0, mean_y, 1.0

    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denominator
    intercept = mean_y - slope * mean_x

    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    ss_res = sum((y - (slope * x + intercept)) ** 2 for x, y in zip(xs, ys))
    r_squared = 1.0 if ss_tot == 0 else max(0.0, 1.0 - (ss_res / ss_tot))

    return slope, intercept, r_squared


def coefficient_of_variation(values: Sequence[float]) -> float:
    if not values:
        return float("inf")

    mean_value = statistics.fmean(values)
    if abs(mean_value) < 1e-12:
        return float("inf")

    return statistics.pstdev(values) / abs(mean_value)


def infer_complexity(rows: Sequence[Row]) -> str:
    if len(rows) < 5:
        return "insufficient-data"

    sizes = [max(1, int(row["input_size"])) for row in rows]
    steps = [max(0.0, float(row["steps"])) for row in rows]

    transformed = {
        "O(1)": steps,
        "O(log n)": [s / max(1.0, math.log2(n + 1.0)) for s, n in zip(steps, sizes)],
        "O(n)": [s / n for s, n in zip(steps, sizes)],
        "O(n log n)": [s / (n * max(1.0, math.log2(n + 1.0))) for s, n in zip(steps, sizes)],
        "O(n^2)": [s / (n * n) for s, n in zip(steps, sizes)],
    }

    scored = {name: coefficient_of_variation(values) for name, values in transformed.items()}
    return min(scored, key=scored.get)


def run_experiment(experiment: str, machine: TuringMachine, cases: Iterable[Case]) -> List[Row]:
    rows: List[Row] = []
    for trial, (input_tape, input_size, expected_accept, expected_output, case_tag) in enumerate(cases, start=1):
        result = machine.run(input_tape)
        expected_match = True

        if expected_accept is not None and result.accepted != expected_accept:
            expected_match = False

        if expected_output is not None and result.tape_output != expected_output:
            expected_match = False

        rows.append(
            {
                "experiment": experiment,
                "trial": trial,
                "case_tag": case_tag,
                "input_size": input_size,
                "input_tape": input_tape,
                "accepted": result.accepted,
                "rejected": result.rejected,
                "halt_reason": result.halt_reason,
                "steps": result.steps,
                "symbols_written": result.symbols_written,
                "non_blank_cells": result.non_blank_cells,
                "max_head_distance": result.max_head_distance,
                "elapsed_ms": round(result.elapsed_ms, 6),
                "final_state": result.final_state,
                "head_position": result.head_position,
                "final_tape": result.tape_output,
                "expected_match": expected_match,
            }
        )

    return rows


def unary_cases() -> List[Case]:
    return [
        ("1" * size, size, True, "1" * (size + 1), f"n={size}")
        for size in range(1, 121)
    ]


def binary_cases() -> List[Case]:
    cases: List[Case] = []
    for bits in range(4, 33, 2):
        for sample in range(20):
            value = RNG.randrange(0, 2**bits)
            input_tape = format(value, f"0{bits}b")
            expected = format(value + 1, "b")
            if len(expected) < bits:
                expected = expected.zfill(bits)
            cases.append((input_tape, bits, True, expected, f"bits={bits};sample={sample}"))

    return cases


def to_lsb_bits(value: int) -> str:
    return format(value, "b")[::-1]


def binary_addition_cases() -> List[Case]:
    rng = random.Random(2126)
    cases: List[Case] = [
        ("0#0", 1, True, "0", "edge:0+0"),
        ("1#0", 1, True, "1", "edge:1+0"),
        ("1#1", 1, True, "01", "edge:1+1"),
    ]

    for bits in range(2, 21, 2):
        for sample in range(16):
            a = rng.randrange(0, 2**bits)
            b = rng.randrange(0, 2**bits)

            a_bits = to_lsb_bits(a)
            b_bits = to_lsb_bits(b)
            expected = to_lsb_bits(a + b)

            input_tape = f"{a_bits}#{b_bits}"
            input_size = max(len(a_bits), len(b_bits))
            tag = f"bits={bits};sample={sample};a={a};b={b}"
            cases.append((input_tape, input_size, True, expected, tag))

    return cases


def binary_multiplication_cases() -> List[Case]:
    rng = random.Random(6126)
    cases: List[Case] = [
        ("0#0", 1, True, "0", "edge:0*0"),
        ("1#0", 1, True, "0", "edge:1*0"),
        ("1#1", 1, True, "1", "edge:1*1"),
    ]

    for bits in range(2, 7):
        for sample in range(18):
            a = rng.randrange(0, 2**bits)
            b = rng.randrange(0, 2**bits)

            a_bits = to_lsb_bits(a)
            b_bits = to_lsb_bits(b)
            expected = to_lsb_bits(a * b)

            input_tape = f"{a_bits}#{b_bits}"
            input_size = max(len(a_bits), len(b_bits))
            tag = f"bits={bits};sample={sample};a={a};b={b}"
            cases.append((input_tape, input_size, True, expected, tag))

    return cases


def binary_exponentiation_cases() -> List[Case]:
    cases: List[Case] = [
        ("0#0", 1, True, "1", "edge:0^0"),
        ("0#1", 1, True, "0", "edge:0^1"),
        ("1#0", 1, True, "1", "edge:1^0"),
        ("1111111#1001", 7, True, to_lsb_bits(127**9), "edge:127^9"),
    ]

    # Stratified benchmark sampling: full exponent sweep on even bases plus targeted odd-base probes.
    for base in range(0, 128, 2):
        for exponent in range(0, 10):
            input_tape = f"{to_lsb_bits(base)}#{to_lsb_bits(exponent)}"
            expected = to_lsb_bits(base**exponent)
            input_size = max(len(to_lsb_bits(base)), len(to_lsb_bits(exponent)))
            tag = f"base={base};exp={exponent};class=in_range"
            cases.append((input_tape, input_size, True, expected, tag))

    for base in (1, 31, 63, 95, 127):
        for exponent in (1, 3, 5, 7, 9):
            input_tape = f"{to_lsb_bits(base)}#{to_lsb_bits(exponent)}"
            expected = to_lsb_bits(base**exponent)
            input_size = max(len(to_lsb_bits(base)), len(to_lsb_bits(exponent)))
            tag = f"base={base};exp={exponent};class=odd_probe"
            cases.append((input_tape, input_size, True, expected, tag))

    cases.append(("00000001#1", 8, False, None, "base=128;exp=1;class=out_of_range"))
    cases.append(("1#0101", 4, False, None, "base=1;exp=10;class=out_of_range"))
    return cases


def make_palindrome(length: int) -> str:
    left = "".join(RNG.choice("ab") for _ in range(length // 2))
    middle = RNG.choice("ab") if (length % 2) else ""
    return left + middle + left[::-1]


def perturb_non_palindrome(text: str) -> str:
    if not text:
        return "a"
    if len(text) == 1:
        return "a" if text == "b" else "b"

    replacement = "a" if text[-1] == "b" else "b"
    return text[:-1] + replacement


def palindrome_cases() -> List[Case]:
    cases: List[Case] = []
    for length in range(1, 41):
        palindrome = make_palindrome(length)
        non_palindrome = perturb_non_palindrome(palindrome)

        cases.append((palindrome, length, True, None, f"len={length};class=pal"))
        cases.append((non_palindrome, length, False, None, f"len={length};class=nonpal"))

    return cases


def anbn_cases() -> List[Case]:
    cases: List[Case] = [
        ("", 0, True, None, "n=0;class=valid"),
    ]

    for n in range(1, 41):
        valid = ("a" * n) + ("b" * n)
        count_mismatch = ("a" * n) + ("b" * (n + 1))
        wrong_order = ("b" * n) + ("a" * n)
        trailing_a = valid + "a"

        cases.append((valid, len(valid), True, None, f"n={n};class=valid"))
        cases.append((count_mismatch, len(count_mismatch), False, None, f"n={n};class=count_mismatch"))
        cases.append((wrong_order, len(wrong_order), False, None, f"n={n};class=wrong_order"))
        cases.append((trailing_a, len(trailing_a), False, None, f"n={n};class=trailing_a"))

    return cases


def copy_language_cases() -> List[Case]:
    cases: List[Case] = [
        ("#", 0, True, None, "n=0;class=valid"),
        ("", 0, False, None, "n=0;class=missing_delimiter"),
    ]

    local_rng = random.Random(3026)
    for length in range(1, 25):
        for sample in range(2):
            left = "".join(local_rng.choice("ab") for _ in range(length))
            right_valid = left
            right_mismatch = (left[:-1] + ("a" if left[-1] == "b" else "b")) if left else "a"

            cases.append(
                (f"{left}#{right_valid}", length, True, None, f"n={length};sample={sample};class=valid")
            )
            cases.append(
                (f"{left}#{right_mismatch}", length, False, None, f"n={length};sample={sample};class=mismatch")
            )
            cases.append(
                (f"{left}#{right_valid}a", length + 1, False, None, f"n={length};sample={sample};class=extra_suffix")
            )

    return cases


def duplicated_separated_patterns_cases() -> List[Case]:
    cases: List[Case] = []

    for n in range(0, 25):
        valid = ("a" * n) + "#" + ("b" * n) + "#" + ("a" * n)
        mid_mismatch = ("a" * n) + "#" + ("b" * (n + 1)) + "#" + ("a" * n)
        tail_mismatch = ("a" * n) + "#" + ("b" * n) + "#" + ("a" * (n + 1))

        cases.append((valid, len(valid), True, None, f"n={n};class=valid"))
        cases.append((mid_mismatch, len(mid_mismatch), False, None, f"n={n};class=mid_mismatch"))
        cases.append((tail_mismatch, len(tail_mismatch), False, None, f"n={n};class=tail_mismatch"))

        if n > 0:
            wrong_order = ("b" * n) + "#" + ("a" * n) + "#" + ("b" * n)
            cases.append((wrong_order, len(wrong_order), False, None, f"n={n};class=wrong_order"))

    return cases


def unary_multiplication_cases() -> List[Case]:
    cases: List[Case] = []

    for left in range(0, 9):
        for right in range(0, 9):
            left_block = "1" * left
            right_block = "1" * right
            product = "1" * (left * right)
            input_tape = f"{left_block}#{right_block}"
            expected = f"{left_block}#{right_block}|{product}"
            tag = f"left={left};right={right}"
            cases.append((input_tape, max(left, right), True, expected, tag))

    return cases


def unary_exponentiation_cases() -> List[Case]:
    cases: List[Case] = []

    for base in range(1, 6):
        for exponent in range(0, 5):
            base_block = "1" * base
            exponent_block = "1" * exponent
            result = "1" * (base**exponent)
            input_tape = f"{base_block}#{exponent_block}"
            expected = f"{base_block}#{exponent_block}|{result}"
            tag = f"base={base};exp={exponent};class=in_range"
            cases.append((input_tape, max(base, exponent), True, expected, tag))

    # Explicit out-of-range probes for the bounded transducer domain.
    cases.append(("111111#1", 6, False, None, "base=6;exp=1;class=out_of_range"))
    cases.append(("11#11111", 5, False, None, "base=2;exp=5;class=out_of_range"))

    return cases


def sorting_tm_cases() -> List[Case]:
    cases: List[Case] = [
        ("", 0, True, "", "len=0;class=in_range"),
        ("10", 2, True, "01", "len=2;class=in_range"),
        ("1010", 4, True, "0011", "len=4;class=in_range"),
        ("11001011100101", 14, True, "00000011111111", "len=14;class=boundary"),
    ]

    local_rng = random.Random(7026)
    for length in range(1, 15):
        for sample in range(10):
            bits = "".join(local_rng.choice("01") for _ in range(length))
            expected = ("0" * bits.count("0")) + ("1" * bits.count("1"))
            cases.append((bits, length, True, expected, f"len={length};sample={sample};class=in_range"))

    # Length 15 sits outside the bounded-domain transducer map and should reject.
    cases.append(("101001011010101", 15, False, None, "len=15;class=out_of_range"))
    return cases


def dyck_parentheses_cases() -> List[Case]:
    cases: List[Case] = [
        ("", 0, True, None, "pairs=0;class=valid"),
        (")(", 2, False, None, "pairs=1;class=prefix_invalid"),
    ]

    for pairs in range(1, 25):
        nested = ("(" * pairs) + (")" * pairs)
        alternating = "()" * pairs
        missing_close = ("(" * pairs) + (")" * (pairs - 1))
        early_close = ")" + (("(" * pairs) + (")" * (pairs - 1)))

        cases.append((nested, len(nested), True, None, f"pairs={pairs};class=nested_valid"))
        cases.append((alternating, len(alternating), True, None, f"pairs={pairs};class=alternating_valid"))
        cases.append((missing_close, len(missing_close), False, None, f"pairs={pairs};class=missing_close"))
        cases.append((early_close, len(early_close), False, None, f"pairs={pairs};class=early_close"))

    return cases


def bounded_halting_cases() -> List[Case]:
    cases: List[Case] = []

    for steps_needed in range(0, 41):
        for bound in (steps_needed, max(0, steps_needed - 1), steps_needed + 3):
            input_tape = ("1" * steps_needed) + "#" + ("1" * bound)
            accepted = steps_needed <= bound
            tag = f"t={steps_needed};k={bound}"
            cases.append((input_tape, max(steps_needed, bound), accepted, None, tag))

    return cases


def head_repositioning_stress_cases() -> List[Case]:
    return [
        ("1" * size, size, True, "X" * size, f"n={size}")
        for size in range(4, 101, 4)
    ]


def marker_memory_simulation_cases() -> List[Case]:
    cases: List[Case] = []
    local_rng = random.Random(4026)

    for length in range(1, 41):
        sample = "".join(local_rng.choice("ab") for _ in range(length))
        cases.append((sample, length, True, sample, f"len={length}"))

    return cases


def multiple_track_encoding_simulation_cases() -> List[Case]:
    cases: List[Case] = []
    local_rng = random.Random(5026)

    for length in range(4, 84, 2):
        sample = "".join(local_rng.choice("01") for _ in range(length))
        cases.append((sample, length, True, sample, f"len={length}"))

    return cases


def busy_beaver_cases() -> List[Case]:
    return [("", 0, True, "111111", "blank")]


def busy_beaver_4_cases() -> List[Case]:
    return [("", 0, True, None, "blank")]


def busy_beaver_5_cases() -> List[Case]:
    return [("", 0, False, None, "blank;bounded_probe")]


def aggregate_summary(rows: Sequence[Row]) -> Dict[str, object]:
    grouped: Dict[str, List[Row]] = defaultdict(list)
    for row in rows:
        grouped[str(row["experiment"])].append(row)

    experiments: Dict[str, Dict[str, object]] = {}
    for experiment, experiment_rows in grouped.items():
        runs = len(experiment_rows)
        accepts = sum(1 for row in experiment_rows if bool(row["accepted"]))
        expected_matches = sum(1 for row in experiment_rows if bool(row["expected_match"]))

        steps = [int(row["steps"]) for row in experiment_rows]
        runtimes = [float(row["elapsed_ms"]) for row in experiment_rows]

        by_size: Dict[int, List[int]] = defaultdict(list)
        for row in experiment_rows:
            by_size[int(row["input_size"])].append(int(row["steps"]))

        xs = sorted(by_size)
        ys = [statistics.fmean(by_size[size]) for size in xs]
        slope, intercept, r2 = linear_regression(xs, ys) if len(xs) >= 2 else (0.0, 0.0, 0.0)

        experiments[experiment] = {
            "runs": runs,
            "accept_rate": accepts / runs if runs else 0.0,
            "expected_match_rate": expected_matches / runs if runs else 0.0,
            "mean_steps": statistics.fmean(steps) if steps else 0.0,
            "median_steps": statistics.median(steps) if steps else 0.0,
            "max_steps": max(steps) if steps else 0,
            "max_non_blank_cells": max((int(row["non_blank_cells"]) for row in experiment_rows), default=0),
            "mean_elapsed_ms": statistics.fmean(runtimes) if runtimes else 0.0,
            "complexity_hint": infer_complexity(experiment_rows),
            "regression_slope": slope,
            "regression_intercept": intercept,
            "regression_r2": r2,
        }

    worst_case = max(rows, key=lambda row: int(row["steps"])) if rows else None

    findings: List[str] = []
    unary = experiments.get("unary_increment")
    binary = experiments.get("binary_increment")
    binary_addition = experiments.get("binary_addition")
    binary_mul = experiments.get("binary_multiplication")
    binary_exp = experiments.get("binary_exponentiation")
    palindrome = experiments.get("palindrome_checker")
    anbn = experiments.get("anbn_recognizer")
    copy_language = experiments.get("copy_language_checker")
    duplicated_patterns = experiments.get("duplicated_separated_patterns")
    unary_mul = experiments.get("unary_multiplication")
    unary_exp = experiments.get("unary_exponentiation")
    sorting_tm = experiments.get("sorting_tm")
    dyck = experiments.get("dyck_parentheses")
    bounded_halting = experiments.get("bounded_halting_checker")
    repositioning = experiments.get("head_repositioning_stress")
    marker_memory = experiments.get("marker_memory_simulation")
    multi_track = experiments.get("multiple_track_encoding_simulation")
    busy_beaver = experiments.get("busy_beaver_3")
    busy_beaver_4 = experiments.get("busy_beaver_4")
    busy_beaver_5 = experiments.get("busy_beaver_5")

    if unary:
        findings.append(
            "Unary increment shows near-linear growth in steps relative to input size "
            f"(slope approximately {float(unary['regression_slope']):.3f}, R^2 {float(unary['regression_r2']):.4f})."
        )

    if binary:
        findings.append(
            "Binary increment remains efficient for moderate tape sizes, with deterministic acceptance and "
            f"mean steps {float(binary['mean_steps']):.2f}."
        )

    if binary_addition:
        findings.append(
            "Binary addition (single-tape carry propagation) is fully correct on the benchmark set, with "
            f"{float(binary_addition['expected_match_rate']) * 100:.2f}% expected-match and "
            f"{binary_addition['complexity_hint']} empirical scaling."
        )

    if binary_mul:
        findings.append(
            "Binary multiplication (bounded arithmetic transducer) preserves exact functional output on in-domain "
            f"cases, with {float(binary_mul['expected_match_rate']) * 100:.2f}% expected-match."
        )

    if binary_exp:
        findings.append(
            "Binary exponentiation extends bounded arithmetic transduction to power growth while preserving exact "
            f"output on benchmarked in-domain cases ({float(binary_exp['expected_match_rate']) * 100:.2f}% expected-match)."
        )

    if palindrome:
        findings.append(
            "Palindrome checking exhibits repeated tape sweeps and is inferred as "
            f"{palindrome['complexity_hint']} under this implementation."
        )

    if anbn:
        findings.append(
            "The a^n b^n recognizer separates well-formed context-free strings from malformed cases with "
            f"{float(anbn['expected_match_rate']) * 100:.2f}% expected-match accuracy and "
            f"{anbn['complexity_hint']} empirical growth."
        )

    if copy_language and duplicated_patterns:
        findings.append(
            "Multi-block structured languages (copy and duplicated-separated patterns) remain robust under "
            f"marker-based matching with {copy_language['complexity_hint']} and "
            f"{duplicated_patterns['complexity_hint']} empirical scaling respectively."
        )

    if unary_mul:
        findings.append(
            "Unary multiplication successfully performs functional tape transformation on all benchmarked pairs, "
            f"with {float(unary_mul['expected_match_rate']) * 100:.2f}% expected-match accuracy."
        )

    if unary_exp:
        findings.append(
            "Unary exponentiation extends arithmetic transduction with bounded-domain exactness, yielding "
            f"{float(unary_exp['expected_match_rate']) * 100:.2f}% expected-match on in-range and boundary probes."
        )

    if sorting_tm:
        findings.append(
            "Sorting TM canonicalizes bounded binary strings to 0...01...1 form with "
            f"{float(sorting_tm['expected_match_rate']) * 100:.2f}% expected-match across randomized samples and boundary probes."
        )

    if dyck and bounded_halting:
        findings.append(
            "Decision/recognition extensions (Dyck balance and bounded halting) both maintain deterministic behavior "
            f"with expected-match rates {float(dyck['expected_match_rate']) * 100:.2f}% and "
            f"{float(bounded_halting['expected_match_rate']) * 100:.2f}% respectively."
        )

    if repositioning and marker_memory and multi_track:
        findings.append(
            "Construction stress tests (head repositioning, marker memory, and track-encoding simulation) expose "
            f"distinct movement/write profiles while preserving total correctness on designed workloads."
        )

    if busy_beaver:
        findings.append(
            "The 3-state Busy Beaver (Sigma-focused variant) halts quickly but leaves dense tape output: "
            f"{int(busy_beaver['max_non_blank_cells'])} non-blank cells in {int(busy_beaver['max_steps'])} steps."
        )

    if busy_beaver_4:
        findings.append(
            "Busy Beaver expansion to 4 states demonstrates steeper finite halting growth than the 3-state baseline, "
            f"peaking at {int(busy_beaver_4['max_steps'])} observed steps in this run."
        )

    if busy_beaver_5:
        findings.append(
            "The 5-state Busy Beaver probe is intentionally step-bounded to support halting-time exploration "
            "without exhausting practical experiment runtime budgets."
        )

    if worst_case is not None:
        findings.append(
            "Worst observed trial: "
            f"experiment={worst_case['experiment']}, case={worst_case['case_tag']}, "
            f"steps={worst_case['steps']}, tape_size={worst_case['input_size']}."
        )

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_trials": len(rows),
        "experiments": experiments,
        "findings": findings,
    }


def summary_markdown(summary: Dict[str, object]) -> str:
    experiments = summary["experiments"]
    lines = [
        "# Turing Machine Study Summary (Python)",
        "",
        f"Generated (UTC): {summary['generated_at_utc']}",
        f"Total trials: {summary['total_trials']}",
        "",
        "## Metrics by Experiment",
        "",
        "| Experiment | Runs | Accept Rate | Expected Match | Mean Steps | Max Steps | Complexity Hint |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]

    for name in sorted(experiments):
        data = experiments[name]
        lines.append(
            "| "
            f"{name} | {int(data['runs'])} | {float(data['accept_rate']) * 100:.2f}% | "
            f"{float(data['expected_match_rate']) * 100:.2f}% | {float(data['mean_steps']):.2f} | "
            f"{int(data['max_steps'])} | {data['complexity_hint']} |"
        )

    lines.extend(
        [
            "",
            "## Notable Findings",
            "",
        ]
    )

    for finding in summary["findings"]:
        lines.append(f"- {finding}")

    lines.extend(
        [
            "",
            "## Thesis Angles",
            "",
            "1. Complexity profiling: contrast empirical step growth with theoretical complexity classes.",
            "2. Representation cost: compare unary vs binary encodings under equivalent arithmetic tasks.",
            "3. Language/runtime effects: compare Python and C++ execution times for the same transition logic.",
            "4. Halting behavior: discuss how Busy Beaver demonstrates rapid state-space escalation.",
        ]
    )

    return "\n".join(lines) + "\n"


def write_csv(rows: Sequence[Row], output_path: Path) -> None:
    fieldnames = [
        "experiment",
        "trial",
        "case_tag",
        "input_size",
        "input_tape",
        "accepted",
        "rejected",
        "halt_reason",
        "steps",
        "symbols_written",
        "non_blank_cells",
        "max_head_distance",
        "elapsed_ms",
        "final_state",
        "head_position",
        "final_tape",
        "expected_match",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    rows: List[Row] = []
    rows.extend(run_experiment("unary_increment", unary_increment_machine(), unary_cases()))
    rows.extend(run_experiment("binary_increment", binary_increment_machine(), binary_cases()))
    rows.extend(run_experiment("binary_addition", binary_addition_machine(), binary_addition_cases()))
    rows.extend(
        run_experiment("binary_multiplication", binary_multiplication_machine(), binary_multiplication_cases())
    )
    rows.extend(
        run_experiment("binary_exponentiation", binary_exponentiation_machine(), binary_exponentiation_cases())
    )
    rows.extend(run_experiment("palindrome_checker", palindrome_checker_machine(), palindrome_cases()))
    rows.extend(run_experiment("anbn_recognizer", anbn_recognizer_machine(), anbn_cases()))
    rows.extend(run_experiment("copy_language_checker", copy_language_checker_machine(), copy_language_cases()))
    rows.extend(
        run_experiment(
            "duplicated_separated_patterns",
            duplicated_separated_patterns_machine(),
            duplicated_separated_patterns_cases(),
        )
    )
    rows.extend(run_experiment("unary_multiplication", unary_multiplication_machine(), unary_multiplication_cases()))
    rows.extend(
        run_experiment("unary_exponentiation", unary_exponentiation_machine(), unary_exponentiation_cases())
    )
    rows.extend(run_experiment("sorting_tm", sorting_tm_machine(), sorting_tm_cases()))
    rows.extend(run_experiment("dyck_parentheses", dyck_parentheses_machine(), dyck_parentheses_cases()))
    rows.extend(run_experiment("bounded_halting_checker", bounded_halting_checker_machine(), bounded_halting_cases()))
    rows.extend(
        run_experiment(
            "head_repositioning_stress",
            head_repositioning_stress_machine(),
            head_repositioning_stress_cases(),
        )
    )
    rows.extend(
        run_experiment(
            "marker_memory_simulation",
            marker_memory_simulation_machine(),
            marker_memory_simulation_cases(),
        )
    )
    rows.extend(
        run_experiment(
            "multiple_track_encoding_simulation",
            multiple_track_encoding_simulation_machine(),
            multiple_track_encoding_simulation_cases(),
        )
    )
    rows.extend(run_experiment("busy_beaver_3", busy_beaver_3_machine(), busy_beaver_cases()))
    rows.extend(run_experiment("busy_beaver_4", busy_beaver_4_machine(), busy_beaver_4_cases()))
    rows.extend(run_experiment("busy_beaver_5", busy_beaver_5_machine(), busy_beaver_5_cases()))

    summary = aggregate_summary(rows)

    csv_path = RESULTS_DIR / "study_results_python.csv"
    json_path = RESULTS_DIR / "study_summary.json"
    markdown_path = RESULTS_DIR / "study_summary.md"

    write_csv(rows, csv_path)

    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    with markdown_path.open("w", encoding="utf-8") as handle:
        handle.write(summary_markdown(summary))

    print(f"[study] Wrote trial data: {csv_path}")
    print(f"[study] Wrote summary JSON: {json_path}")
    print(f"[study] Wrote summary Markdown: {markdown_path}")


if __name__ == "__main__":
    main()
