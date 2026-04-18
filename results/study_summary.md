# Turing Machine Study Summary (Python)

Generated (UTC): 2026-04-18T13:17:48.021389+00:00
Total trials: 2415

## Metrics by Experiment

| Experiment | Runs | Accept Rate | Expected Match | Mean Steps | Max Steps | Complexity Hint |
|---|---:|---:|---:|---:|---:|---|
| anbn_recognizer | 161 | 25.47% | 100.00% | 1284.48 | 4921 | O(n^2) |
| binary_addition | 163 | 100.00% | 100.00% | 840.02 | 2310 | O(n log n) |
| binary_exponentiation | 671 | 99.70% | 100.00% | 46.33 | 89 | O(n) |
| binary_increment | 300 | 100.00% | 100.00% | 21.11 | 40 | O(n) |
| binary_multiplication | 93 | 100.00% | 100.00% | 20.99 | 39 | O(n) |
| bounded_halting_checker | 123 | 67.48% | 100.00% | 1680.35 | 4961 | O(n^2) |
| busy_beaver_3 | 1 | 100.00% | 100.00% | 14.00 | 14 | insufficient-data |
| busy_beaver_4 | 1 | 100.00% | 100.00% | 107.00 | 107 | insufficient-data |
| busy_beaver_5 | 1 | 0.00% | 100.00% | 50000.00 | 50000 | insufficient-data |
| copy_language_checker | 146 | 33.56% | 100.00% | 650.32 | 1850 | O(n^2) |
| duplicated_separated_patterns | 99 | 25.25% | 100.00% | 820.44 | 3098 | O(n^2) |
| dyck_parentheses | 98 | 50.00% | 100.00% | 419.12 | 1801 | O(n^2) |
| head_repositioning_stress | 25 | 100.00% | 100.00% | 7229.00 | 20301 | O(n^2) |
| marker_memory_simulation | 40 | 100.00% | 100.00% | 43.00 | 82 | O(n) |
| multiple_track_encoding_simulation | 40 | 100.00% | 100.00% | 88.00 | 166 | O(n) |
| palindrome_checker | 80 | 51.25% | 98.75% | 309.01 | 1681 | O(n log n) |
| sorting_tm | 145 | 99.31% | 100.00% | 24.23 | 44 | O(n) |
| unary_exponentiation | 27 | 92.59% | 100.00% | 67.33 | 658 | O(n^2) |
| unary_increment | 120 | 100.00% | 100.00% | 61.50 | 121 | O(n) |
| unary_multiplication | 81 | 100.00% | 100.00% | 866.44 | 5654 | O(n^2) |

## Notable Findings

- Unary increment shows near-linear growth in steps relative to input size (slope approximately 1.000, R^2 1.0000).
- Binary increment remains efficient for moderate tape sizes, with deterministic acceptance and mean steps 21.11.
- Binary addition (single-tape carry propagation) is fully correct on the benchmark set, with 100.00% expected-match and O(n log n) empirical scaling.
- Binary multiplication (bounded arithmetic transducer) preserves exact functional output on in-domain cases, with 100.00% expected-match.
- Binary exponentiation extends bounded arithmetic transduction to power growth while preserving exact output on benchmarked in-domain cases (100.00% expected-match).
- Palindrome checking exhibits repeated tape sweeps and is inferred as O(n log n) under this implementation.
- The a^n b^n recognizer separates well-formed context-free strings from malformed cases with 100.00% expected-match accuracy and O(n^2) empirical growth.
- Multi-block structured languages (copy and duplicated-separated patterns) remain robust under marker-based matching with O(n^2) and O(n^2) empirical scaling respectively.
- Unary multiplication successfully performs functional tape transformation on all benchmarked pairs, with 100.00% expected-match accuracy.
- Unary exponentiation extends arithmetic transduction with bounded-domain exactness, yielding 100.00% expected-match on in-range and boundary probes.
- Sorting TM canonicalizes bounded binary strings to 0...01...1 form with 100.00% expected-match across randomized samples and boundary probes.
- Decision/recognition extensions (Dyck balance and bounded halting) both maintain deterministic behavior with expected-match rates 100.00% and 100.00% respectively.
- Construction stress tests (head repositioning, marker memory, and track-encoding simulation) expose distinct movement/write profiles while preserving total correctness on designed workloads.
- The 3-state Busy Beaver (Sigma-focused variant) halts quickly but leaves dense tape output: 6 non-blank cells in 14 steps.
- Busy Beaver expansion to 4 states demonstrates steeper finite halting growth than the 3-state baseline, peaking at 107 observed steps in this run.
- The 5-state Busy Beaver probe is intentionally step-bounded to support halting-time exploration without exhausting practical experiment runtime budgets.
- Worst observed trial: experiment=busy_beaver_5, case=blank;bounded_probe, steps=50000, tape_size=0.

## Thesis Angles

1. Complexity profiling: contrast empirical step growth with theoretical complexity classes.
2. Representation cost: compare unary vs binary encodings under equivalent arithmetic tasks.
3. Language/runtime effects: compare Python and C++ execution times for the same transition logic.
4. Halting behavior: discuss how Busy Beaver demonstrates rapid state-space escalation.
