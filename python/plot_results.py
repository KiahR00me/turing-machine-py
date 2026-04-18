from __future__ import annotations

import argparse
import csv
import math
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import fmean
from typing import Dict, List, Tuple

try:
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
except ImportError as exc:
    raise SystemExit(
        "matplotlib is required to generate plots. Install it with: python -m pip install matplotlib"
    ) from exc

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = PROJECT_ROOT / "results"
PLOTS_DIR = RESULTS_DIR / "plots"

PYTHON_RESULTS = RESULTS_DIR / "study_results_python.csv"
CPP_RESULTS = RESULTS_DIR / "study_results_cpp.csv"

IEEE_COLUMN_WIDTH_IN = 3.50
ACM_COLUMN_WIDTH_IN = 3.33
IEEE_DOUBLE_COLUMN_WIDTH_IN = 7.16
ACM_DOUBLE_COLUMN_WIDTH_IN = 7.00

HEIGHT_PRESET_SUFFIX = {
    "single": "_singlecol",
    "double": "_doublecol",
}

VENUE_FIGURE_PRESETS = {
    "conference": {
        "single": (3.50, 2.60),
        "double": (7.20, 2.85),
    },
    "ieee": {
        "single": (IEEE_COLUMN_WIDTH_IN, 2.45),
        "double": (IEEE_DOUBLE_COLUMN_WIDTH_IN, 2.75),
    },
    "acm": {
        "single": (ACM_COLUMN_WIDTH_IN, 2.45),
        "double": (ACM_DOUBLE_COLUMN_WIDTH_IN, 2.70),
    },
}

MATRIX_PROFILE_KEYS = ("conference", "ieee", "acm")
MATRIX_HEIGHT_PRESETS = ("single", "double")


@dataclass(frozen=True)
class PlotProfile:
    key: str
    extension: str
    filename_suffix: str
    figure_size: Tuple[float, float]
    title_size: int
    label_size: int
    tick_size: int
    legend_size: int
    line_width: float
    marker_size: float
    save_dpi: int
    grayscale: bool
    palette: Tuple[str, ...]
    line_styles: Tuple[str, ...]
    markers: Tuple[str, ...]
    acceptance_face: str
    acceptance_edge: str
    acceptance_hatch: str
    runtime_python_face: str
    runtime_cpp_face: str
    runtime_python_hatch: str
    runtime_cpp_hatch: str


SCREEN_PROFILE = PlotProfile(
    key="screen",
    extension="png",
    filename_suffix="",
    figure_size=(11.4, 7.2),
    title_size=15,
    label_size=12,
    tick_size=10,
    legend_size=10,
    line_width=2.0,
    marker_size=3.8,
    save_dpi=320,
    grayscale=False,
    palette=("#1B3A57", "#0B775E", "#C1452F", "#8A6E24", "#5C3B8A", "#37474F"),
    line_styles=("-", "-", "-", "-", "-", "-"),
    markers=("o", "s", "^", "D", "v", "P"),
    acceptance_face="#0B775E",
    acceptance_edge="#173042",
    acceptance_hatch="",
    runtime_python_face="#1B3A57",
    runtime_cpp_face="#C1452F",
    runtime_python_hatch="",
    runtime_cpp_hatch="",
)


PRINT_PROFILE = PlotProfile(
    key="print",
    extension="pdf",
    filename_suffix="_print",
    figure_size=(7.6, 5.6),
    title_size=18,
    label_size=14,
    tick_size=12,
    legend_size=11,
    line_width=2.2,
    marker_size=4.3,
    save_dpi=600,
    grayscale=True,
    palette=("#111111", "#3A3A3A", "#5C5C5C", "#7A7A7A", "#949494", "#2A2A2A"),
    line_styles=("-", "--", "-.", ":", "-", "--"),
    markers=("o", "s", "^", "D", "v", "P"),
    acceptance_face="#6A6A6A",
    acceptance_edge="#222222",
    acceptance_hatch="///",
    runtime_python_face="#2B2B2B",
    runtime_cpp_face="#A8A8A8",
    runtime_python_hatch="///",
    runtime_cpp_hatch="\\\\",
)


CONFERENCE_PROFILE = PlotProfile(
    key="conference",
    extension="pdf",
    filename_suffix="_conference",
    figure_size=(3.5, 2.6),
    title_size=10,
    label_size=8,
    tick_size=7,
    legend_size=6,
    line_width=1.25,
    marker_size=2.8,
    save_dpi=600,
    grayscale=True,
    palette=("#111111", "#2F2F2F", "#555555", "#777777", "#999999", "#1E1E1E"),
    line_styles=("-", "--", "-.", ":", "-", "--"),
    markers=("o", "s", "^", "D", "v", "P"),
    acceptance_face="#B5B5B5",
    acceptance_edge="#222222",
    acceptance_hatch="///",
    runtime_python_face="#3A3A3A",
    runtime_cpp_face="#C6C6C6",
    runtime_python_hatch="///",
    runtime_cpp_hatch="\\\\",
)


IEEE_PROFILE = PlotProfile(
    key="ieee",
    extension="pdf",
    filename_suffix="_ieee",
    figure_size=(IEEE_COLUMN_WIDTH_IN, 2.45),
    title_size=8,
    label_size=8,
    tick_size=7,
    legend_size=6,
    line_width=1.15,
    marker_size=2.6,
    save_dpi=600,
    grayscale=True,
    palette=("#121212", "#333333", "#565656", "#767676", "#969696", "#222222"),
    line_styles=("-", "--", "-.", ":", "-", "--"),
    markers=("o", "s", "^", "D", "v", "P"),
    acceptance_face="#BDBDBD",
    acceptance_edge="#222222",
    acceptance_hatch="///",
    runtime_python_face="#404040",
    runtime_cpp_face="#CCCCCC",
    runtime_python_hatch="///",
    runtime_cpp_hatch="\\\\",
)


ACM_PROFILE = PlotProfile(
    key="acm",
    extension="pdf",
    filename_suffix="_acm",
    figure_size=(ACM_COLUMN_WIDTH_IN, 2.45),
    title_size=9,
    label_size=8,
    tick_size=7,
    legend_size=6,
    line_width=1.15,
    marker_size=2.6,
    save_dpi=600,
    grayscale=True,
    palette=("#111111", "#2E2E2E", "#4F4F4F", "#727272", "#939393", "#1E1E1E"),
    line_styles=("-", "--", "-.", ":", "-", "--"),
    markers=("o", "s", "^", "D", "v", "P"),
    acceptance_face="#B9B9B9",
    acceptance_edge="#222222",
    acceptance_hatch="///",
    runtime_python_face="#3A3A3A",
    runtime_cpp_face="#C8C8C8",
    runtime_python_hatch="///",
    runtime_cpp_hatch="\\\\",
)


PROFILE_MAP = {
    "screen": SCREEN_PROFILE,
    "print": PRINT_PROFILE,
    "conference": CONFERENCE_PROFILE,
    "ieee": IEEE_PROFILE,
    "acm": ACM_PROFILE,
}


COMPACT_PROFILE_KEYS = {"conference", "ieee", "acm"}


CONFERENCE_LABELS = {
    "anbn_recognizer": "anbn",
    "binary_addition": "bin_add",
    "binary_exponentiation": "bin_exp",
    "binary_increment": "bin_inc",
    "binary_multiplication": "bin_mul",
    "bounded_halting_checker": "halt_k",
    "busy_beaver_3": "beaver3",
    "busy_beaver_4": "beaver4",
    "busy_beaver_5": "beaver5",
    "copy_language_checker": "copy",
    "duplicated_separated_patterns": "dup_sep",
    "dyck_parentheses": "dyck",
    "head_repositioning_stress": "head_stress",
    "marker_memory_simulation": "marker_mem",
    "multiple_track_encoding_simulation": "multitrack",
    "palindrome_checker": "palin",
    "sorting_tm": "sort_tm",
    "unary_exponentiation": "unary_exp",
    "unary_multiplication": "unary_mul",
    "unary_increment": "unary_inc",
}


def configure_profile_style(profile: PlotProfile) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams.update(
        {
            "figure.dpi": profile.save_dpi,
            "savefig.dpi": profile.save_dpi,
            "font.family": "serif",
            "font.serif": ["STIX Two Text", "Times New Roman", "DejaVu Serif"],
            "mathtext.fontset": "stix",
            "axes.titleweight": "bold",
            "axes.titlesize": profile.title_size,
            "axes.labelsize": profile.label_size,
            "axes.linewidth": 1.05,
            "grid.alpha": 0.28,
            "grid.linestyle": "--",
            "legend.frameon": True,
            "legend.fancybox": False,
            "legend.edgecolor": "#333333",
            "legend.fontsize": profile.legend_size,
            "xtick.labelsize": profile.tick_size,
            "ytick.labelsize": profile.tick_size,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def output_path(base_name: str, profile: PlotProfile, height_preset: str = "auto") -> Path:
    suffix = profile.filename_suffix
    if height_preset != "auto" and profile.key in VENUE_FIGURE_PRESETS:
        suffix = f"{suffix}{HEIGHT_PRESET_SUFFIX[height_preset]}"
    return PLOTS_DIR / f"{base_name}{suffix}.{profile.extension}"


def apply_height_preset(profile: PlotProfile, height_preset: str) -> PlotProfile:
    if height_preset == "auto":
        return profile

    figure_presets = VENUE_FIGURE_PRESETS.get(profile.key)
    if figure_presets is None:
        return profile

    return replace(profile, figure_size=figure_presets[height_preset])


def is_compact_profile(profile: PlotProfile) -> bool:
    return profile.key in COMPACT_PROFILE_KEYS


def display_label(experiment: str, profile: PlotProfile) -> str:
    if is_compact_profile(profile):
        return CONFERENCE_LABELS.get(experiment, experiment)
    return experiment


def apply_tighter_ticks(profile: PlotProfile, *, x_integer: bool = False) -> None:
    axis = plt.gca()
    if is_compact_profile(profile):
        if x_integer:
            axis.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        axis.yaxis.set_major_locator(MaxNLocator(nbins=4))
        axis.tick_params(axis="both", which="major", pad=1.0, length=2.2)


def parse_bool(value: str) -> bool:
    return value.strip().lower() == "true"


def mean_ci95(values: List[float]) -> Tuple[float, float]:
    if not values:
        return 0.0, 0.0

    mean_value = fmean(values)
    if len(values) <= 1:
        return mean_value, 0.0

    variance = sum((v - mean_value) ** 2 for v in values) / (len(values) - 1)
    standard_error = math.sqrt(variance / len(values))
    return mean_value, 1.96 * standard_error


def proportion_ci95(successes: int, trials: int) -> Tuple[float, float]:
    if trials <= 0:
        return 0.0, 0.0

    p = successes / trials
    standard_error = math.sqrt(max(0.0, p * (1.0 - p)) / trials)
    return p * 100.0, 1.96 * standard_error * 100.0


def load_rows(path: Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(
                {
                    "experiment": row["experiment"],
                    "input_size": int(row["input_size"]),
                    "accepted": parse_bool(row["accepted"]),
                    "rejected": parse_bool(row["rejected"]),
                    "steps": int(row["steps"]),
                    "elapsed_ms": float(row["elapsed_ms"]),
                }
            )

    return rows


def plot_steps_vs_input_size(rows: List[Dict[str, object]], output_path: Path, profile: PlotProfile) -> None:
    grouped: Dict[str, Dict[int, List[int]]] = defaultdict(lambda: defaultdict(list))

    for row in rows:
        experiment = str(row["experiment"])
        size = int(row["input_size"])
        steps = int(row["steps"])
        grouped[experiment][size].append(steps)

    configure_profile_style(profile)
    plt.figure(figsize=profile.figure_size)

    for index, experiment in enumerate(sorted(grouped)):
        size_to_values = grouped[experiment]
        xs = sorted(size_to_values)
        means: List[float] = []
        lower: List[float] = []
        upper: List[float] = []

        for x in xs:
            mean_value, ci = mean_ci95([float(v) for v in size_to_values[x]])
            means.append(mean_value)
            lower.append(max(0.0, mean_value - ci))
            upper.append(mean_value + ci)

        color = profile.palette[index % len(profile.palette)]
        line_style = profile.line_styles[index % len(profile.line_styles)]
        marker = profile.markers[index % len(profile.markers)]
        plt.plot(
            xs,
            means,
            marker=marker,
            linewidth=profile.line_width,
            linestyle=line_style,
            markersize=profile.marker_size,
            label=display_label(experiment, profile),
            color=color,
        )
        band_alpha = 0.10 if profile.grayscale else 0.16
        plt.fill_between(xs, lower, upper, color=color, alpha=band_alpha, linewidth=0)

    plt.title("Step Growth by Input Size (Python)")
    plt.xlabel("Input Size")
    plt.ylabel("Mean Steps")
    if is_compact_profile(profile):
        plt.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, 1.35),
            ncol=2,
            columnspacing=0.65,
            handlelength=1.25,
            labelspacing=0.2,
            borderaxespad=0.15,
        )
    else:
        plt.legend(loc="upper left")
    apply_tighter_ticks(profile, x_integer=True)
    note_size = 6 if is_compact_profile(profile) else 9
    plt.text(
        0.99,
        0.02,
        "Shaded bands show 95% CI",
        transform=plt.gca().transAxes,
        ha="right",
        va="bottom",
        fontsize=note_size,
    )
    plt.tight_layout(pad=1.05)
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()


def plot_acceptance_behavior(rows: List[Dict[str, object]], output_path: Path, profile: PlotProfile) -> None:
    accepted_counts: Dict[str, int] = defaultdict(int)
    trial_counts: Dict[str, int] = defaultdict(int)

    for row in rows:
        experiment = str(row["experiment"])
        trial_counts[experiment] += 1
        if bool(row["accepted"]):
            accepted_counts[experiment] += 1

    experiments = sorted(trial_counts)
    rates: List[float] = []
    cis: List[float] = []

    for name in experiments:
        rate, ci = proportion_ci95(accepted_counts[name], trial_counts[name])
        rates.append(rate)
        cis.append(ci)

    configure_profile_style(profile)
    plt.figure(figsize=profile.figure_size)

    x_positions = list(range(len(experiments)))
    capsize = 3 if is_compact_profile(profile) else 5
    plt.bar(
        x_positions,
        rates,
        yerr=cis,
        capsize=capsize,
        color=profile.acceptance_face,
        edgecolor=profile.acceptance_edge,
        linewidth=1.0,
        hatch=profile.acceptance_hatch,
        label="Acceptance Rate (95% CI)",
    )

    labels = [display_label(experiment, profile) for experiment in experiments]
    rotation = 28 if is_compact_profile(profile) else 20
    plt.xticks(x_positions, labels, rotation=rotation, ha="right")
    plt.ylim(0, 105)
    plt.title("Acceptance Behavior by Experiment (Python)")
    plt.xlabel("Experiment")
    plt.ylabel("Acceptance Rate (%)")
    if is_compact_profile(profile):
        plt.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, 1.22),
            ncol=1,
            handlelength=1.2,
            borderaxespad=0.15,
        )
    else:
        plt.legend()
    apply_tighter_ticks(profile)
    plt.tight_layout(pad=1.05)
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()


def runtime_by_experiment(rows: List[Dict[str, object]]) -> Dict[str, List[float]]:
    grouped: Dict[str, List[float]] = defaultdict(list)
    for row in rows:
        grouped[str(row["experiment"])].append(float(row["elapsed_ms"]))
    return grouped


def plot_runtime_comparison(
    python_rows: List[Dict[str, object]],
    cpp_rows: List[Dict[str, object]],
    output_path: Path,
    profile: PlotProfile,
) -> None:
    python_grouped = runtime_by_experiment(python_rows)
    cpp_grouped = runtime_by_experiment(cpp_rows)

    experiments = sorted(set(python_grouped) | set(cpp_grouped))

    py_values: List[float] = []
    py_cis: List[float] = []
    cpp_values: List[float] = []
    cpp_cis: List[float] = []

    for name in experiments:
        py_mean, py_ci = mean_ci95(python_grouped.get(name, []))
        cpp_mean, cpp_ci = mean_ci95(cpp_grouped.get(name, []))
        py_values.append(py_mean)
        py_cis.append(py_ci)
        cpp_values.append(cpp_mean)
        cpp_cis.append(cpp_ci)

    configure_profile_style(profile)
    plt.figure(figsize=profile.figure_size)

    x_positions = list(range(len(experiments)))
    width = 0.38
    left = [x - (width / 2) for x in x_positions]
    right = [x + (width / 2) for x in x_positions]

    capsize = 3 if is_compact_profile(profile) else 4
    plt.bar(
        left,
        py_values,
        width=width,
        yerr=py_cis,
        capsize=capsize,
        label="Python",
        color=profile.runtime_python_face,
        edgecolor="#222222",
        hatch=profile.runtime_python_hatch,
        linewidth=1.0,
    )
    plt.bar(
        right,
        cpp_values,
        width=width,
        yerr=cpp_cis,
        capsize=capsize,
        label="C++",
        color=profile.runtime_cpp_face,
        edgecolor="#222222",
        hatch=profile.runtime_cpp_hatch,
        linewidth=1.0,
    )

    labels = [display_label(experiment, profile) for experiment in experiments]
    rotation = 28 if is_compact_profile(profile) else 20
    plt.xticks(x_positions, labels, rotation=rotation, ha="right")
    plt.title("Runtime Comparison by Experiment (Python vs C++)")
    plt.xlabel("Experiment")
    plt.ylabel("Mean Runtime per Trial (ms)")
    if is_compact_profile(profile):
        plt.legend(
            loc="upper center",
            bbox_to_anchor=(0.5, 1.22),
            ncol=2,
            columnspacing=0.8,
            handlelength=1.2,
            borderaxespad=0.15,
        )
    else:
        plt.legend()
    apply_tighter_ticks(profile)
    note_size = 6 if is_compact_profile(profile) else 9
    plt.text(
        0.99,
        0.02,
        "Error bars show 95% CI",
        transform=plt.gca().transAxes,
        ha="right",
        va="bottom",
        fontsize=note_size,
    )
    plt.tight_layout(pad=1.05)
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()


def resolve_profiles(selection: str) -> List[PlotProfile]:
    if selection == "both":
        return [SCREEN_PROFILE, PRINT_PROFILE]
    if selection == "paper":
        return [CONFERENCE_PROFILE, IEEE_PROFILE, ACM_PROFILE]
    if selection == "all":
        return [SCREEN_PROFILE, PRINT_PROFILE, CONFERENCE_PROFILE, IEEE_PROFILE, ACM_PROFILE]
    return [PROFILE_MAP[selection]]


def resolve_render_jobs(profile_selection: str, height_preset: str) -> List[Tuple[PlotProfile, str]]:
    if profile_selection == "matrix":
        jobs: List[Tuple[PlotProfile, str]] = []
        for key in MATRIX_PROFILE_KEYS:
            base_profile = PROFILE_MAP[key]
            for preset in MATRIX_HEIGHT_PRESETS:
                jobs.append((base_profile, preset))
        return jobs

    return [(profile, height_preset) for profile in resolve_profiles(profile_selection)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate study plots from CSV outputs.")
    parser.add_argument(
        "--profile",
        choices=["screen", "print", "conference", "ieee", "acm", "matrix", "both", "paper", "all"],
        default="both",
        help="Render screen/print/venue presets or grouped bundles.",
    )
    parser.add_argument(
        "--height-preset",
        choices=["auto", "single", "double"],
        default="auto",
        help="Apply venue-specific single/double-column aspect presets for conference/IEEE/ACM profiles.",
    )
    args = parser.parse_args()

    if not PYTHON_RESULTS.exists():
        raise SystemExit(f"Missing required input file: {PYTHON_RESULTS}")

    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    python_rows = load_rows(PYTHON_RESULTS)
    cpp_rows = load_rows(CPP_RESULTS) if CPP_RESULTS.exists() else None

    render_jobs = resolve_render_jobs(args.profile, args.height_preset)
    if args.profile == "matrix":
        print(
            "[plots] (matrix) Running venue-column matrix: "
            "conference/ieee/acm x single/double"
        )

    for base_profile, job_height_preset in render_jobs:
        profile = apply_height_preset(base_profile, job_height_preset)

        if job_height_preset != "auto" and base_profile.key in VENUE_FIGURE_PRESETS:
            width, height = profile.figure_size
            print(
                f"[plots] ({profile.key}) Applied {job_height_preset}-column preset: "
                f"{width:.2f}in x {height:.2f}in"
            )

        steps_path = output_path("steps_vs_input_size_python", profile, job_height_preset)
        acceptance_path = output_path("acceptance_behavior_python", profile, job_height_preset)
        runtime_path = output_path("runtime_comparison_python_vs_cpp", profile, job_height_preset)

        plot_steps_vs_input_size(python_rows, steps_path, profile)
        plot_acceptance_behavior(python_rows, acceptance_path, profile)

        if cpp_rows is not None:
            plot_runtime_comparison(
                python_rows,
                cpp_rows,
                runtime_path,
                profile,
            )
            print(f"[plots] ({profile.key}) Wrote runtime comparison: {runtime_path}")
        else:
            print(f"[plots] ({profile.key}) Skipped runtime comparison (missing C++ CSV)")

        print(f"[plots] ({profile.key}) Wrote steps plot: {steps_path}")
        print(f"[plots] ({profile.key}) Wrote acceptance plot: {acceptance_path}")


if __name__ == "__main__":
    main()
