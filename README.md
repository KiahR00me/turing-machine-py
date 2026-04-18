# Turing Machine Study Framework (Python + C++)

This project provides a **research-oriented Turing machine framework** in both Python and C++.  
It is designed to help you generate reproducible data for academic analysis and thesis writing.

## What This Project Includes

- A deterministic single-tape Turing machine simulator in Python.
- A deterministic single-tape Turing machine simulator in C++.
- Built-in machine programs:
  - Unary increment
  - Binary increment
  - Binary addition (true TM carry propagation, LSB-first input format: `a_bits#b_bits`)
  - Binary multiplication transformation (bounded arithmetic transducer over LSB-first `a_bits#b_bits`)
  - Binary exponentiation transformation (bounded arithmetic transducer over LSB-first `a_bits#b_bits`)
  - Palindrome checker over `{a, b}`
  - `a^n b^n` recognizer over `{a, b}`
  - Copy-language checker (`w#w` over `{a, b}`)
  - Duplicated separated patterns (`a^n#b^n#a^n`)
  - Unary multiplication transformation (`1^m#1^n -> 1^m#1^n|1^(m*n)`)
  - Unary exponentiation transformation (`1^b#1^e -> 1^b#1^e|1^(b^e)`, bounded domain)
  - Sorting transformation (`w -> 0^k1^m` for binary strings, bounded length)
  - Dyck language checker (balanced parentheses)
  - Bounded halting checker (`1^t#1^k`, accept iff `t <= k`)
  - Construction stress tests:
    - Head repositioning stress
    - Marker-memory simulation
    - Multiple-track encoding simulation
  - Busy Beaver benchmarks:
    - 3-state Busy Beaver
    - 4-state Busy Beaver
    - 5-state Busy Beaver (bounded-step probe for halting-time exploration)
- A Python study runner that exports:
  - Trial-level data (`CSV`)
  - Aggregated metrics (`JSON`)
  - Human-readable findings (`Markdown`)
- A Python script to validate Python-vs-C++ behavioral consistency.

## Why This Is Useful for a Thesis

You can use the generated results to support chapters on:

1. **Formal computation models**: tape/head/state transition behavior.
2. **Empirical complexity**: growth of transition steps against input size.
3. **Representation impact**: unary vs binary encodings for arithmetic tasks.
4. **Halting and explosiveness**: Busy Beaver as a boundary example.
5. **Implementation comparison**: correctness and runtime differences between interpreted and compiled implementations.

## Project Structure

- `python/turing_machine.py`: Python core simulator.
- `python/machines.py`: Python machine definitions.
- `python/run_study.py`: Main study pipeline and report generator.
- `python/compare_with_cpp.py`: Cross-language validation tool.
- `python/plot_results.py`: Figure generator for thesis-ready charts.
- `cpp/src/turing_machine.h` + `cpp/src/turing_machine.cpp`: C++ core simulator.
- `cpp/src/machines.h` + `cpp/src/machines.cpp`: C++ machine definitions.
- `cpp/src/main.cpp`: C++ CLI (`demo`, `run`, `study`).
- `requirements.txt`: Python plotting dependency list.
- `results/`: Generated datasets and summaries.

## Quick Start

### 1. Run the Python study pipeline

From the repository root:

```bash
python python/run_study.py
```

Expected outputs:

- `results/study_results_python.csv`
- `results/study_summary.json`
- `results/study_summary.md`

### 2. Build and run the C++ implementation

```bash
cmake -S cpp -B cpp/build
cmake --build cpp/build --config Release
```

On Windows, you can also use the short helper wrapper for the same build:

```powershell
./build_cpp.ps1
```

Run demo cases:

```bash
cpp/build/tm_cli demo
```

Run one machine directly:

```bash
cpp/build/tm_cli run palindrome_checker abba
```

Copy-language example:

```bash
cpp/build/tm_cli run copy_language_checker abba#abba
```

Binary addition example (`101#11` means 5 + 3 using LSB-first bit order):

```bash
cpp/build/tm_cli run binary_addition 101#11
```

Binary multiplication example (`101#11` means 5 x 3 in LSB-first bit order):

```bash
cpp/build/tm_cli run binary_multiplication 101#11
```

Binary exponentiation example (`101#11` means 5^3 in LSB-first bit order):

```bash
cpp/build/tm_cli run binary_exponentiation 101#11
```

Unary multiplication example (`111#11` means 3 x 2 in unary):

```bash
cpp/build/tm_cli run unary_multiplication 111#11
```

Unary exponentiation example (`11#111` means 2^3 in unary):

```bash
cpp/build/tm_cli run unary_exponentiation 11#111
```

Sorting transformation example:

```bash
cpp/build/tm_cli run sorting_tm 101001
```

Generate C++ study data:

```bash
cpp/build/tm_cli study results/study_results_cpp.csv
```

### 3. Validate Python vs C++ consistency

```bash
python python/compare_with_cpp.py --exe cpp/build/tm_cli.exe
```

The script writes:

- `results/cross_language_validation.json`

### 4. Generate chapter-ready figures

Install plotting dependency:

```bash
python -m pip install -r requirements.txt
```

Generate plots:

```bash
python python/plot_results.py
```

Profile options:

```bash
python python/plot_results.py --profile screen
python python/plot_results.py --profile print
python python/plot_results.py --profile conference
python python/plot_results.py --profile ieee
python python/plot_results.py --profile acm
python python/plot_results.py --profile matrix
python python/plot_results.py --profile both
python python/plot_results.py --profile paper
python python/plot_results.py --profile all

# strict venue aspect presets
python python/plot_results.py --profile ieee --height-preset single
python python/plot_results.py --profile ieee --height-preset double
python python/plot_results.py --profile acm --height-preset single
python python/plot_results.py --profile acm --height-preset double
python python/plot_results.py --profile paper --height-preset double
```

`both` is the default and generates screen + print figures.
`paper` generates conference + IEEE + ACM variants.
`all` generates every profile.
`matrix` generates the full venue-column grid in one run: conference/IEEE/ACM x single/double.
`--height-preset auto|single|double` defaults to `auto`.

When `--height-preset` is `single` or `double`, venue profiles (`conference`, `ieee`, `acm`) use strict column-geometry figure sizes and outputs are suffixed so runs do not overwrite each other:

- `*_conference_singlecol.pdf` / `*_conference_doublecol.pdf`
- `*_ieee_singlecol.pdf` / `*_ieee_doublecol.pdf`
- `*_acm_singlecol.pdf` / `*_acm_doublecol.pdf`

`matrix` always renders all six combinations above, independent of `--height-preset`.

Expected figure outputs:

- `results/plots/steps_vs_input_size_python.png`
- `results/plots/acceptance_behavior_python.png`
- `results/plots/runtime_comparison_python_vs_cpp.png`
- `results/plots/steps_vs_input_size_python_print.pdf`
- `results/plots/acceptance_behavior_python_print.pdf`
- `results/plots/runtime_comparison_python_vs_cpp_print.pdf`
- `results/plots/steps_vs_input_size_python_conference.pdf`
- `results/plots/acceptance_behavior_python_conference.pdf`
- `results/plots/runtime_comparison_python_vs_cpp_conference.pdf`
- `results/plots/steps_vs_input_size_python_ieee.pdf`
- `results/plots/acceptance_behavior_python_ieee.pdf`
- `results/plots/runtime_comparison_python_vs_cpp_ieee.pdf`
- `results/plots/steps_vs_input_size_python_acm.pdf`
- `results/plots/acceptance_behavior_python_acm.pdf`
- `results/plots/runtime_comparison_python_vs_cpp_acm.pdf`

Plot characteristics:

- 95% confidence intervals for step-growth curves (shaded bands)
- 95% confidence intervals for acceptance-rate bars
- 95% confidence intervals for runtime comparison bars
- Print profile uses larger journal-style labels and grayscale-safe color variants
- Conference profile uses fixed-width two-column sizing, compact legends, and tighter tick spacing
- IEEE profile uses exact single-column width (3.50 in) with IEEE-style compact font presets (8 pt title/labels)
- ACM profile uses exact single-column width (3.33 in) with ACM-style compact font presets (9 pt title, 8 pt labels)
- Height presets add strict venue geometry: IEEE (3.50 x 2.45 in single, 7.16 x 2.75 in double), ACM (3.33 x 2.45 in single, 7.00 x 2.70 in double)

## Data Fields in the Main CSV

Each trial record includes:

- `experiment`
- `input_size`
- `input_tape`
- `accepted`, `rejected`, `halt_reason`
- `steps`
- `symbols_written`
- `non_blank_cells`
- `max_head_distance`
- `elapsed_ms`
- `final_tape`
- `expected_match`

These fields are enough to reproduce plots and statistical summaries in common thesis workflows.

## Suggested Study Workflow

1. Run `python/run_study.py`.
2. Build figures from `study_results_python.csv`:
   - step count vs input size
   - acceptance/rejection distribution
  - runtime comparison across Python and C++ for each machine
3. Compare with `study_results_cpp.csv` for runtime and implementation-level effects.
4. Use `study_summary.md` to seed your discussion chapter.
5. Add your own machine definitions in `python/machines.py` and `cpp/src/machines.cpp`.

## Notes on Theoretical vs Practical Limits

- The tape is implemented as **expandable sparse storage**, approximating infinite tape behavior.
- Real hardware is finite, so memory and step limits remain practical constraints.
- Turing machines are intentionally inefficient compared with modern algorithms; the goal is explanatory value, not speed.
- Extremely large-growth machines (for example 5-state Busy Beaver) are included with bounded-step probing defaults to keep experiments tractable.
- Arithmetic/transformation transducers currently include bounded domains for the heaviest tasks (binary multiplication, binary exponentiation, unary exponentiation, and sorting) to keep experiments reproducible and runtime-stable.

## Stage-2 Roadmap (Next Additions)

The framework now includes practical representatives for each advanced category while keeping run times manageable.
The following higher-complexity items are tracked as future additions:

- Encoded automata/machine decision problems (acceptance, emptiness, equivalence).
- Universal/interpreter-style simulation families.
- Resource-bounded graph reachability and richer simulation benchmarks.
