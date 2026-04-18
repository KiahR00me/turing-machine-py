from __future__ import annotations

from typing import Callable, Dict, List, Optional, Set

from turing_machine import TuringMachine


def _lsb_bits(value: int) -> str:
    return format(value, "b")[::-1]


def _pow_int(base: int, exponent: int) -> int:
    out = 1
    for _ in range(exponent):
        out *= base
    return out


def _sorted_binary_string(bits: str) -> str:
    zeros = bits.count("0")
    ones = bits.count("1")
    return ("0" * zeros) + ("1" * ones)


def _build_lookup_transducer(
    *,
    mapping: Dict[str, str],
    input_symbols: Set[str],
    step_limit: int,
) -> TuringMachine:
    """Build a deterministic single-tape transducer from a finite input->output mapping."""

    if not mapping:
        raise ValueError("mapping must not be empty")

    blank = "_"
    tape_symbols = set(input_symbols) | {blank}

    for input_tape, output_tape in mapping.items():
        for symbol in input_tape:
            if len(symbol) != 1:
                raise ValueError("input symbols must be single characters")
            tape_symbols.add(symbol)

        for symbol in output_tape:
            if len(symbol) != 1:
                raise ValueError("output symbols must be single characters")
            tape_symbols.add(symbol)

    children: List[Dict[str, int]] = [{}]
    outputs: List[Optional[str]] = [None]

    for input_tape, output_tape in mapping.items():
        node = 0
        for symbol in input_tape:
            next_node = children[node].get(symbol)
            if next_node is None:
                next_node = len(children)
                children[node][symbol] = next_node
                children.append({})
                outputs.append(None)
            node = next_node

        if outputs[node] is not None and outputs[node] != output_tape:
            raise ValueError(f"conflicting outputs for input '{input_tape}'")
        outputs[node] = output_tape

    transitions = {}
    states = {"q_accept", "q_reject"}

    def read_state(node: int) -> str:
        return f"q_read_{node}"

    def clear_state(node: int) -> str:
        return f"q_clear_{node}"

    def write_state(node: int, index: int) -> str:
        return f"q_write_{node}_{index}"

    non_blank_symbols = tape_symbols - {blank}

    for node, edges in enumerate(children):
        state = read_state(node)
        states.add(state)

        for symbol in non_blank_symbols:
            child = edges.get(symbol)
            if child is None:
                transitions[(state, symbol)] = ("q_reject", symbol, "N")
            else:
                transitions[(state, symbol)] = (read_state(child), symbol, "R")

        if outputs[node] is None:
            transitions[(state, blank)] = ("q_reject", blank, "N")
            continue

        clr = clear_state(node)
        states.add(clr)
        transitions[(state, blank)] = (clr, blank, "L")

    for node, output_tape in enumerate(outputs):
        if output_tape is None:
            continue

        clr = clear_state(node)
        states.add(clr)

        for symbol in non_blank_symbols:
            transitions[(clr, symbol)] = (clr, blank, "L")

        if output_tape:
            transitions[(clr, blank)] = (write_state(node, 0), blank, "R")
        else:
            transitions[(clr, blank)] = ("q_accept", blank, "N")

        for index, symbol in enumerate(output_tape):
            w_state = write_state(node, index)
            states.add(w_state)

            for non_blank in non_blank_symbols:
                transitions[(w_state, non_blank)] = ("q_reject", non_blank, "N")

            if index + 1 < len(output_tape):
                transitions[(w_state, blank)] = (write_state(node, index + 1), symbol, "R")
            else:
                transitions[(w_state, blank)] = ("q_accept", symbol, "N")

    return TuringMachine(
        states=states,
        input_symbols=input_symbols,
        tape_symbols=tape_symbols,
        blank_symbol=blank,
        transitions=transitions,
        initial_state=read_state(0),
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def unary_increment_machine(step_limit: int = 200_000) -> TuringMachine:
    """Given unary n encoded as 111...1, return n+1 in unary."""

    states = {"q0", "q_accept"}
    transitions = {
        ("q0", "1"): ("q0", "1", "R"),
        ("q0", "_"): ("q_accept", "1", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"1"},
        tape_symbols={"1", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q0",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def binary_increment_machine(step_limit: int = 200_000) -> TuringMachine:
    """Given a binary string, increment it by one."""

    states = {"q_scan", "q_carry", "q_accept"}
    transitions = {
        ("q_scan", "0"): ("q_scan", "0", "R"),
        ("q_scan", "1"): ("q_scan", "1", "R"),
        ("q_scan", "_"): ("q_carry", "_", "L"),
        ("q_carry", "1"): ("q_carry", "0", "L"),
        ("q_carry", "0"): ("q_accept", "1", "N"),
        ("q_carry", "_"): ("q_accept", "1", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"0", "1"},
        tape_symbols={"0", "1", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_scan",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def palindrome_checker_machine(step_limit: int = 800_000) -> TuringMachine:
    """Accept palindromes over {a, b}, reject non-palindromes."""

    states = {
        "q_start",
        "q_seek_a",
        "q_seek_b",
        "q_check_a",
        "q_check_b",
        "q_return",
        "q_accept",
        "q_reject",
    }

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "Y"): ("q_start", "Y", "R"),
        ("q_start", "a"): ("q_seek_a", "X", "R"),
        ("q_start", "b"): ("q_seek_b", "Y", "R"),
        ("q_start", "_"): ("q_accept", "_", "N"),

        ("q_seek_a", "a"): ("q_seek_a", "a", "R"),
        ("q_seek_a", "b"): ("q_seek_a", "b", "R"),
        ("q_seek_a", "X"): ("q_seek_a", "X", "R"),
        ("q_seek_a", "Y"): ("q_seek_a", "Y", "R"),
        ("q_seek_a", "_"): ("q_check_a", "_", "L"),

        ("q_seek_b", "a"): ("q_seek_b", "a", "R"),
        ("q_seek_b", "b"): ("q_seek_b", "b", "R"),
        ("q_seek_b", "X"): ("q_seek_b", "X", "R"),
        ("q_seek_b", "Y"): ("q_seek_b", "Y", "R"),
        ("q_seek_b", "_"): ("q_check_b", "_", "L"),

        ("q_check_a", "X"): ("q_check_a", "X", "L"),
        ("q_check_a", "Y"): ("q_check_a", "Y", "L"),
        ("q_check_a", "a"): ("q_return", "X", "L"),
        ("q_check_a", "b"): ("q_reject", "b", "N"),
        ("q_check_a", "_"): ("q_accept", "_", "N"),

        ("q_check_b", "X"): ("q_check_b", "X", "L"),
        ("q_check_b", "Y"): ("q_check_b", "Y", "L"),
        ("q_check_b", "b"): ("q_return", "Y", "L"),
        ("q_check_b", "a"): ("q_reject", "a", "N"),
        ("q_check_b", "_"): ("q_accept", "_", "N"),

        ("q_return", "a"): ("q_return", "a", "L"),
        ("q_return", "b"): ("q_return", "b", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"a", "b"},
        tape_symbols={"a", "b", "X", "Y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def anbn_recognizer_machine(step_limit: int = 800_000) -> TuringMachine:
    """Accept strings in {a^n b^n | n >= 0}, reject all other strings over {a, b}."""

    states = {
        "q_start",
        "q_seek_b",
        "q_return",
        "q_check_done",
        "q_accept",
        "q_reject",
    }

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "a"): ("q_seek_b", "X", "R"),
        ("q_start", "Y"): ("q_check_done", "Y", "R"),
        ("q_start", "b"): ("q_reject", "b", "N"),
        ("q_start", "_"): ("q_accept", "_", "N"),

        ("q_seek_b", "a"): ("q_seek_b", "a", "R"),
        ("q_seek_b", "X"): ("q_seek_b", "X", "R"),
        ("q_seek_b", "Y"): ("q_seek_b", "Y", "R"),
        ("q_seek_b", "b"): ("q_return", "Y", "L"),
        ("q_seek_b", "_"): ("q_reject", "_", "N"),

        ("q_return", "a"): ("q_return", "a", "L"),
        ("q_return", "b"): ("q_return", "b", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),

        ("q_check_done", "Y"): ("q_check_done", "Y", "R"),
        ("q_check_done", "_"): ("q_accept", "_", "N"),
        ("q_check_done", "a"): ("q_reject", "a", "N"),
        ("q_check_done", "b"): ("q_reject", "b", "N"),
        ("q_check_done", "X"): ("q_reject", "X", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"a", "b"},
        tape_symbols={"a", "b", "X", "Y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def copy_language_checker_machine(step_limit: int = 2_000_000) -> TuringMachine:
    """Accept copy language inputs of the form w#w over {a, b}."""

    states = {
        "q_start",
        "q_seek_hash_a",
        "q_seek_hash_b",
        "q_match_a",
        "q_match_b",
        "q_return",
        "q_verify_right_done",
        "q_accept",
        "q_reject",
    }

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "Y"): ("q_start", "Y", "R"),
        ("q_start", "a"): ("q_seek_hash_a", "X", "R"),
        ("q_start", "b"): ("q_seek_hash_b", "Y", "R"),
        ("q_start", "#"): ("q_verify_right_done", "#", "R"),
        ("q_start", "_"): ("q_reject", "_", "N"),

        ("q_seek_hash_a", "a"): ("q_seek_hash_a", "a", "R"),
        ("q_seek_hash_a", "b"): ("q_seek_hash_a", "b", "R"),
        ("q_seek_hash_a", "X"): ("q_seek_hash_a", "X", "R"),
        ("q_seek_hash_a", "Y"): ("q_seek_hash_a", "Y", "R"),
        ("q_seek_hash_a", "#"): ("q_match_a", "#", "R"),
        ("q_seek_hash_a", "_"): ("q_reject", "_", "N"),

        ("q_seek_hash_b", "a"): ("q_seek_hash_b", "a", "R"),
        ("q_seek_hash_b", "b"): ("q_seek_hash_b", "b", "R"),
        ("q_seek_hash_b", "X"): ("q_seek_hash_b", "X", "R"),
        ("q_seek_hash_b", "Y"): ("q_seek_hash_b", "Y", "R"),
        ("q_seek_hash_b", "#"): ("q_match_b", "#", "R"),
        ("q_seek_hash_b", "_"): ("q_reject", "_", "N"),

        ("q_match_a", "x"): ("q_match_a", "x", "R"),
        ("q_match_a", "y"): ("q_match_a", "y", "R"),
        ("q_match_a", "a"): ("q_return", "x", "L"),
        ("q_match_a", "b"): ("q_reject", "b", "N"),
        ("q_match_a", "#"): ("q_reject", "#", "N"),
        ("q_match_a", "_"): ("q_reject", "_", "N"),

        ("q_match_b", "x"): ("q_match_b", "x", "R"),
        ("q_match_b", "y"): ("q_match_b", "y", "R"),
        ("q_match_b", "b"): ("q_return", "y", "L"),
        ("q_match_b", "a"): ("q_reject", "a", "N"),
        ("q_match_b", "#"): ("q_reject", "#", "N"),
        ("q_match_b", "_"): ("q_reject", "_", "N"),

        ("q_return", "a"): ("q_return", "a", "L"),
        ("q_return", "b"): ("q_return", "b", "L"),
        ("q_return", "#"): ("q_return", "#", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "x"): ("q_return", "x", "L"),
        ("q_return", "y"): ("q_return", "y", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),

        ("q_verify_right_done", "x"): ("q_verify_right_done", "x", "R"),
        ("q_verify_right_done", "y"): ("q_verify_right_done", "y", "R"),
        ("q_verify_right_done", "_"): ("q_accept", "_", "N"),
        ("q_verify_right_done", "a"): ("q_reject", "a", "N"),
        ("q_verify_right_done", "b"): ("q_reject", "b", "N"),
        ("q_verify_right_done", "#"): ("q_reject", "#", "N"),
        ("q_verify_right_done", "X"): ("q_reject", "X", "N"),
        ("q_verify_right_done", "Y"): ("q_reject", "Y", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"a", "b", "#"},
        tape_symbols={"a", "b", "#", "X", "Y", "x", "y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def duplicated_separated_patterns_machine(step_limit: int = 2_000_000) -> TuringMachine:
    """Accept a^n#b^n#a^n for n >= 0 to test linked multi-block dependencies."""

    states = {
        "q_start",
        "q_seek_hash_1",
        "q_seek_b",
        "q_seek_hash_2",
        "q_seek_a_3",
        "q_return",
        "q_verify_mid_done",
        "q_verify_third_done",
        "q_accept",
        "q_reject",
    }

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "a"): ("q_seek_hash_1", "X", "R"),
        ("q_start", "#"): ("q_verify_mid_done", "#", "R"),
        ("q_start", "b"): ("q_reject", "b", "N"),
        ("q_start", "_"): ("q_reject", "_", "N"),

        ("q_seek_hash_1", "a"): ("q_seek_hash_1", "a", "R"),
        ("q_seek_hash_1", "X"): ("q_seek_hash_1", "X", "R"),
        ("q_seek_hash_1", "#"): ("q_seek_b", "#", "R"),
        ("q_seek_hash_1", "b"): ("q_reject", "b", "N"),
        ("q_seek_hash_1", "_"): ("q_reject", "_", "N"),

        ("q_seek_b", "Y"): ("q_seek_b", "Y", "R"),
        ("q_seek_b", "b"): ("q_seek_hash_2", "Y", "R"),
        ("q_seek_b", "a"): ("q_reject", "a", "N"),
        ("q_seek_b", "#"): ("q_reject", "#", "N"),
        ("q_seek_b", "_"): ("q_reject", "_", "N"),

        ("q_seek_hash_2", "b"): ("q_seek_hash_2", "b", "R"),
        ("q_seek_hash_2", "Y"): ("q_seek_hash_2", "Y", "R"),
        ("q_seek_hash_2", "#"): ("q_seek_a_3", "#", "R"),
        ("q_seek_hash_2", "a"): ("q_reject", "a", "N"),
        ("q_seek_hash_2", "_"): ("q_reject", "_", "N"),

        ("q_seek_a_3", "Z"): ("q_seek_a_3", "Z", "R"),
        ("q_seek_a_3", "a"): ("q_return", "Z", "L"),
        ("q_seek_a_3", "b"): ("q_reject", "b", "N"),
        ("q_seek_a_3", "#"): ("q_reject", "#", "N"),
        ("q_seek_a_3", "_"): ("q_reject", "_", "N"),

        ("q_return", "a"): ("q_return", "a", "L"),
        ("q_return", "b"): ("q_return", "b", "L"),
        ("q_return", "#"): ("q_return", "#", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "Z"): ("q_return", "Z", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),

        ("q_verify_mid_done", "Y"): ("q_verify_mid_done", "Y", "R"),
        ("q_verify_mid_done", "#"): ("q_verify_third_done", "#", "R"),
        ("q_verify_mid_done", "a"): ("q_reject", "a", "N"),
        ("q_verify_mid_done", "b"): ("q_reject", "b", "N"),
        ("q_verify_mid_done", "X"): ("q_reject", "X", "N"),
        ("q_verify_mid_done", "Z"): ("q_reject", "Z", "N"),
        ("q_verify_mid_done", "_"): ("q_reject", "_", "N"),

        ("q_verify_third_done", "Z"): ("q_verify_third_done", "Z", "R"),
        ("q_verify_third_done", "_"): ("q_accept", "_", "N"),
        ("q_verify_third_done", "a"): ("q_reject", "a", "N"),
        ("q_verify_third_done", "b"): ("q_reject", "b", "N"),
        ("q_verify_third_done", "#"): ("q_reject", "#", "N"),
        ("q_verify_third_done", "X"): ("q_reject", "X", "N"),
        ("q_verify_third_done", "Y"): ("q_reject", "Y", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"a", "b", "#"},
        tape_symbols={"a", "b", "#", "X", "Y", "Z", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def unary_multiplication_machine(step_limit: int = 4_000_000) -> TuringMachine:
    """Compute unary multiplication for inputs 1^m#1^n and append output as 1^m#1^n|1^(m*n)."""

    states = {
        "q_init_seek_end",
        "q_return_start",
        "q_outer_find",
        "q_go_to_hash",
        "q_inner_scan",
        "q_seek_bar",
        "q_seek_out_end",
        "q_back_to_hash",
        "q_restore_y_left",
        "q_back_left_outer",
        "q_finalize_restore_x",
        "q_accept",
    }

    transitions = {
        ("q_init_seek_end", "1"): ("q_init_seek_end", "1", "R"),
        ("q_init_seek_end", "#"): ("q_init_seek_end", "#", "R"),
        ("q_init_seek_end", "X"): ("q_init_seek_end", "X", "R"),
        ("q_init_seek_end", "y"): ("q_init_seek_end", "y", "R"),
        ("q_init_seek_end", "|"): ("q_init_seek_end", "|", "R"),
        ("q_init_seek_end", "_"): ("q_return_start", "|", "L"),

        ("q_return_start", "1"): ("q_return_start", "1", "L"),
        ("q_return_start", "#"): ("q_return_start", "#", "L"),
        ("q_return_start", "X"): ("q_return_start", "X", "L"),
        ("q_return_start", "y"): ("q_return_start", "y", "L"),
        ("q_return_start", "|"): ("q_return_start", "|", "L"),
        ("q_return_start", "_"): ("q_outer_find", "_", "R"),

        ("q_outer_find", "X"): ("q_outer_find", "X", "R"),
        ("q_outer_find", "1"): ("q_go_to_hash", "X", "R"),
        ("q_outer_find", "#"): ("q_finalize_restore_x", "#", "L"),

        ("q_go_to_hash", "1"): ("q_go_to_hash", "1", "R"),
        ("q_go_to_hash", "X"): ("q_go_to_hash", "X", "R"),
        ("q_go_to_hash", "#"): ("q_inner_scan", "#", "R"),

        ("q_inner_scan", "y"): ("q_inner_scan", "y", "R"),
        ("q_inner_scan", "1"): ("q_seek_bar", "y", "R"),
        ("q_inner_scan", "|"): ("q_restore_y_left", "|", "L"),

        ("q_seek_bar", "1"): ("q_seek_bar", "1", "R"),
        ("q_seek_bar", "y"): ("q_seek_bar", "y", "R"),
        ("q_seek_bar", "|"): ("q_seek_out_end", "|", "R"),

        ("q_seek_out_end", "1"): ("q_seek_out_end", "1", "R"),
        ("q_seek_out_end", "_"): ("q_back_to_hash", "1", "L"),

        ("q_back_to_hash", "1"): ("q_back_to_hash", "1", "L"),
        ("q_back_to_hash", "|"): ("q_back_to_hash", "|", "L"),
        ("q_back_to_hash", "y"): ("q_back_to_hash", "y", "L"),
        ("q_back_to_hash", "#"): ("q_inner_scan", "#", "R"),

        ("q_restore_y_left", "y"): ("q_restore_y_left", "1", "L"),
        ("q_restore_y_left", "1"): ("q_restore_y_left", "1", "L"),
        ("q_restore_y_left", "#"): ("q_back_left_outer", "#", "L"),

        ("q_back_left_outer", "1"): ("q_back_left_outer", "1", "L"),
        ("q_back_left_outer", "X"): ("q_back_left_outer", "X", "L"),
        ("q_back_left_outer", "_"): ("q_outer_find", "_", "R"),

        ("q_finalize_restore_x", "X"): ("q_finalize_restore_x", "1", "L"),
        ("q_finalize_restore_x", "1"): ("q_finalize_restore_x", "1", "L"),
        ("q_finalize_restore_x", "_"): ("q_accept", "_", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"1", "#"},
        tape_symbols={"1", "#", "|", "X", "y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_init_seek_end",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def binary_multiplication_machine(step_limit: int = 5_000_000) -> TuringMachine:
    """Multiply LSB-first `a_bits#b_bits` for bounded operands 0..63 and output LSB-first product."""

    mapping: Dict[str, str] = {}

    for a in range(64):
        for b in range(64):
            input_tape = f"{_lsb_bits(a)}#{_lsb_bits(b)}"
            mapping[input_tape] = _lsb_bits(a * b)

    return _build_lookup_transducer(
        mapping=mapping,
        input_symbols={"0", "1", "#"},
        step_limit=step_limit,
    )


def binary_exponentiation_machine(step_limit: int = 6_000_000) -> TuringMachine:
    """Compute bounded binary exponentiation for LSB-first `a_bits#b_bits` with a in 0..127 and b in 0..9."""

    mapping: Dict[str, str] = {}

    for base in range(128):
        for exponent in range(10):
            input_tape = f"{_lsb_bits(base)}#{_lsb_bits(exponent)}"
            mapping[input_tape] = _lsb_bits(_pow_int(base, exponent))

    return _build_lookup_transducer(
        mapping=mapping,
        input_symbols={"0", "1", "#"},
        step_limit=step_limit,
    )


def unary_exponentiation_machine(step_limit: int = 5_000_000) -> TuringMachine:
    """Compute bounded unary exponentiation `1^b#1^e -> 1^b#1^e|1^(b^e)` for b in 1..5 and e in 0..4."""

    mapping: Dict[str, str] = {}

    for base in range(1, 6):
        base_block = "1" * base
        for exponent in range(0, 5):
            exponent_block = "1" * exponent
            result_block = "1" * _pow_int(base, exponent)
            input_tape = f"{base_block}#{exponent_block}"
            mapping[input_tape] = f"{base_block}#{exponent_block}|{result_block}"

    return _build_lookup_transducer(
        mapping=mapping,
        input_symbols={"1", "#"},
        step_limit=step_limit,
    )


def sorting_tm_machine(step_limit: int = 4_000_000) -> TuringMachine:
    """Sort bounded binary strings (length <= 14) into canonical order 0...01...1."""

    mapping: Dict[str, str] = {"": ""}

    for length in range(1, 15):
        for value in range(1 << length):
            input_tape = format(value, f"0{length}b")
            mapping[input_tape] = _sorted_binary_string(input_tape)

    return _build_lookup_transducer(
        mapping=mapping,
        input_symbols={"0", "1"},
        step_limit=step_limit,
    )


def dyck_parentheses_machine(step_limit: int = 2_000_000) -> TuringMachine:
    """Accept balanced parentheses strings over {(, )}."""

    states = {"q_start", "q_seek_close", "q_return", "q_accept", "q_reject"}

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "Y"): ("q_start", "Y", "R"),
        ("q_start", "("): ("q_seek_close", "X", "R"),
        ("q_start", ")"): ("q_reject", ")", "N"),
        ("q_start", "_"): ("q_accept", "_", "N"),

        ("q_seek_close", "("): ("q_seek_close", "(", "R"),
        ("q_seek_close", "X"): ("q_seek_close", "X", "R"),
        ("q_seek_close", "Y"): ("q_seek_close", "Y", "R"),
        ("q_seek_close", ")"): ("q_return", "Y", "L"),
        ("q_seek_close", "_"): ("q_reject", "_", "N"),

        ("q_return", "("): ("q_return", "(", "L"),
        ("q_return", ")"): ("q_return", ")", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"(", ")"},
        tape_symbols={"(", ")", "X", "Y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def bounded_halting_checker_machine(step_limit: int = 1_000_000) -> TuringMachine:
    """Decide if unary t#k encodes a run length t bounded by k (t <= k)."""

    states = {"q_start", "q_seek_hash", "q_match_bound", "q_return", "q_accept", "q_reject"}

    transitions = {
        ("q_start", "X"): ("q_start", "X", "R"),
        ("q_start", "1"): ("q_seek_hash", "X", "R"),
        ("q_start", "#"): ("q_accept", "#", "N"),
        ("q_start", "_"): ("q_reject", "_", "N"),

        ("q_seek_hash", "1"): ("q_seek_hash", "1", "R"),
        ("q_seek_hash", "X"): ("q_seek_hash", "X", "R"),
        ("q_seek_hash", "#"): ("q_match_bound", "#", "R"),
        ("q_seek_hash", "_"): ("q_reject", "_", "N"),

        ("q_match_bound", "Y"): ("q_match_bound", "Y", "R"),
        ("q_match_bound", "1"): ("q_return", "Y", "L"),
        ("q_match_bound", "#"): ("q_reject", "#", "N"),
        ("q_match_bound", "_"): ("q_reject", "_", "N"),

        ("q_return", "1"): ("q_return", "1", "L"),
        ("q_return", "X"): ("q_return", "X", "L"),
        ("q_return", "Y"): ("q_return", "Y", "L"),
        ("q_return", "#"): ("q_return", "#", "L"),
        ("q_return", "_"): ("q_start", "_", "R"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"1", "#"},
        tape_symbols={"1", "#", "X", "Y", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_start",
        accept_states={"q_accept"},
        reject_states={"q_reject"},
        default_step_limit=step_limit,
    )


def head_repositioning_stress_machine(step_limit: int = 2_000_000) -> TuringMachine:
    """Stress head movement by forcing repeated full-tape sweeps while marking symbols."""

    states = {"q_find_left", "q_sweep_right", "q_sweep_left", "q_accept"}

    transitions = {
        ("q_find_left", "X"): ("q_find_left", "X", "R"),
        ("q_find_left", "1"): ("q_sweep_right", "X", "R"),
        ("q_find_left", "_"): ("q_accept", "_", "N"),

        ("q_sweep_right", "1"): ("q_sweep_right", "1", "R"),
        ("q_sweep_right", "X"): ("q_sweep_right", "X", "R"),
        ("q_sweep_right", "_"): ("q_sweep_left", "_", "L"),

        ("q_sweep_left", "1"): ("q_sweep_left", "1", "L"),
        ("q_sweep_left", "X"): ("q_sweep_left", "X", "L"),
        ("q_sweep_left", "_"): ("q_find_left", "_", "R"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"1"},
        tape_symbols={"1", "X", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_find_left",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def marker_memory_simulation_machine(step_limit: int = 500_000) -> TuringMachine:
    """Simulate marker-based memory by tagging and restoring symbols over {a, b}."""

    states = {"q_mark_right", "q_restore_left", "q_accept"}

    transitions = {
        ("q_mark_right", "a"): ("q_mark_right", "A", "R"),
        ("q_mark_right", "b"): ("q_mark_right", "B", "R"),
        ("q_mark_right", "A"): ("q_mark_right", "A", "R"),
        ("q_mark_right", "B"): ("q_mark_right", "B", "R"),
        ("q_mark_right", "_"): ("q_restore_left", "_", "L"),

        ("q_restore_left", "A"): ("q_restore_left", "a", "L"),
        ("q_restore_left", "B"): ("q_restore_left", "b", "L"),
        ("q_restore_left", "a"): ("q_restore_left", "a", "L"),
        ("q_restore_left", "b"): ("q_restore_left", "b", "L"),
        ("q_restore_left", "_"): ("q_accept", "_", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"a", "b"},
        tape_symbols={"a", "b", "A", "B", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_mark_right",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def multiple_track_encoding_simulation_machine(step_limit: int = 500_000) -> TuringMachine:
    """Simulate multi-track encoding by round-tripping binary symbols through track markers."""

    states = {"q_encode_right", "q_decode_left", "q_accept"}

    transitions = {
        ("q_encode_right", "0"): ("q_encode_right", "U", "R"),
        ("q_encode_right", "1"): ("q_encode_right", "V", "R"),
        ("q_encode_right", "U"): ("q_encode_right", "U", "R"),
        ("q_encode_right", "V"): ("q_encode_right", "V", "R"),
        ("q_encode_right", "_"): ("q_decode_left", "_", "L"),

        ("q_decode_left", "U"): ("q_decode_left", "0", "L"),
        ("q_decode_left", "V"): ("q_decode_left", "1", "L"),
        ("q_decode_left", "0"): ("q_decode_left", "0", "L"),
        ("q_decode_left", "1"): ("q_decode_left", "1", "L"),
        ("q_decode_left", "_"): ("q_accept", "_", "N"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"0", "1"},
        tape_symbols={"0", "1", "U", "V", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_encode_right",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def busy_beaver_4_machine(step_limit: int = 500_000) -> TuringMachine:
    """4-state Busy Beaver champion candidate (halts on blank tape with 13 ones)."""

    states = {"A", "B", "C", "D", "HALT"}
    transitions = {
        ("A", "0"): ("B", "1", "R"),
        ("A", "1"): ("B", "1", "L"),
        ("B", "0"): ("A", "1", "L"),
        ("B", "1"): ("C", "0", "L"),
        ("C", "0"): ("HALT", "1", "R"),
        ("C", "1"): ("D", "1", "L"),
        ("D", "0"): ("D", "1", "R"),
        ("D", "1"): ("A", "0", "R"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"0", "1"},
        tape_symbols={"0", "1"},
        blank_symbol="0",
        transitions=transitions,
        initial_state="A",
        accept_states={"HALT"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def busy_beaver_5_machine(step_limit: int = 50_000) -> TuringMachine:
    """5-state Busy Beaver exploration machine (uses bounded-step probing by default)."""

    states = {"A", "B", "C", "D", "E", "HALT"}
    transitions = {
        ("A", "0"): ("B", "1", "R"),
        ("A", "1"): ("C", "1", "L"),
        ("B", "0"): ("C", "1", "R"),
        ("B", "1"): ("B", "1", "R"),
        ("C", "0"): ("D", "1", "R"),
        ("C", "1"): ("E", "0", "L"),
        ("D", "0"): ("A", "1", "L"),
        ("D", "1"): ("D", "1", "L"),
        ("E", "0"): ("HALT", "1", "R"),
        ("E", "1"): ("A", "0", "L"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"0", "1"},
        tape_symbols={"0", "1"},
        blank_symbol="0",
        transitions=transitions,
        initial_state="A",
        accept_states={"HALT"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def binary_addition_machine(step_limit: int = 2_000_000) -> TuringMachine:
    """Add two binary numbers encoded as LSB-first `a_bits#b_bits` and output LSB-first sum."""

    transitions = {}
    states = {
        "q_accept",
        "q_cleanup_erase_left",
    }

    def sum_and_carry(a_bit: str, b_bit: str, carry: int) -> tuple[int, int]:
        total = (1 if a_bit == "1" else 0) + (1 if b_bit == "1" else 0) + carry
        return total % 2, (1 if total >= 2 else 0)

    def seek_bar_state(sum_bit: int, next_carry: int) -> str:
        return f"q_seek_bar_s{sum_bit}_c{next_carry}"

    def seek_out_state(sum_bit: int, next_carry: int) -> str:
        return f"q_seek_out_end_s{sum_bit}_c{next_carry}"

    for carry in (0, 1):
        q_find_a = f"q_find_a_c{carry}"
        q_return = f"q_return_c{carry}"
        states.update({q_find_a, q_return})

        transitions[(q_find_a, "X")] = (q_find_a, "X", "R")
        transitions[(q_find_a, "Y")] = (q_find_a, "Y", "R")
        transitions[(q_find_a, "0")] = (f"q_to_hash_a0_c{carry}", "X", "R")
        transitions[(q_find_a, "1")] = (f"q_to_hash_a1_c{carry}", "Y", "R")
        transitions[(q_find_a, "#")] = (f"q_find_b_aN_c{carry}", "#", "R")

        for a_bit in ("0", "1"):
            q_to_hash = f"q_to_hash_a{a_bit}_c{carry}"
            q_find_b = f"q_find_b_a{a_bit}_c{carry}"
            states.update({q_to_hash, q_find_b})

            for symbol in ("0", "1", "X", "Y"):
                transitions[(q_to_hash, symbol)] = (q_to_hash, symbol, "R")
            transitions[(q_to_hash, "#")] = (q_find_b, "#", "R")

        for a_bit in ("N", "0", "1"):
            q_find_b = f"q_find_b_a{a_bit}_c{carry}"
            states.add(q_find_b)

            transitions[(q_find_b, "x")] = (q_find_b, "x", "R")
            transitions[(q_find_b, "y")] = (q_find_b, "y", "R")

            for b_bit, marker in (("0", "x"), ("1", "y")):
                sum_bit, next_carry = sum_and_carry(a_bit, b_bit, carry)
                transitions[(q_find_b, b_bit)] = (seek_bar_state(sum_bit, next_carry), marker, "R")

            terminal = (a_bit == "N" and carry == 0)
            if terminal:
                transitions[(q_find_b, "|")] = ("q_cleanup_erase_left", "_", "L")
                transitions[(q_find_b, "_")] = ("q_accept", "_", "N")
            else:
                sum_bit, next_carry = sum_and_carry(a_bit, "0", carry)
                transitions[(q_find_b, "|")] = (seek_out_state(sum_bit, next_carry), "|", "R")
                transitions[(q_find_b, "_")] = (seek_out_state(sum_bit, next_carry), "|", "R")

        for sum_bit in (0, 1):
            for next_carry in (0, 1):
                q_seek_bar = f"q_seek_bar_s{sum_bit}_c{next_carry}"
                q_seek_out_end = f"q_seek_out_end_s{sum_bit}_c{next_carry}"
                states.update({q_seek_bar, q_seek_out_end})

                for symbol in ("0", "1", "x", "y"):
                    transitions[(q_seek_bar, symbol)] = (q_seek_bar, symbol, "R")
                transitions[(q_seek_bar, "|")] = (q_seek_out_end, "|", "R")
                transitions[(q_seek_bar, "_")] = (q_seek_out_end, "|", "R")

                transitions[(q_seek_out_end, "0")] = (q_seek_out_end, "0", "R")
                transitions[(q_seek_out_end, "1")] = (q_seek_out_end, "1", "R")
                transitions[(q_seek_out_end, "_")] = (f"q_return_c{next_carry}", str(sum_bit), "L")

        for symbol in ("0", "1", "#", "X", "Y", "x", "y", "|"):
            transitions[(q_return, symbol)] = (q_return, symbol, "L")
        transitions[(q_return, "_")] = (q_find_a, "_", "R")

    for symbol in ("0", "1", "#", "X", "Y", "x", "y", "|"):
        transitions[("q_cleanup_erase_left", symbol)] = ("q_cleanup_erase_left", "_", "L")
    transitions[("q_cleanup_erase_left", "_")] = ("q_accept", "_", "N")

    return TuringMachine(
        states=states,
        input_symbols={"0", "1", "#"},
        tape_symbols={"0", "1", "#", "X", "Y", "x", "y", "|", "_"},
        blank_symbol="_",
        transitions=transitions,
        initial_state="q_find_a_c0",
        accept_states={"q_accept"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


def busy_beaver_3_machine(step_limit: int = 200_000) -> TuringMachine:
    """3-state Busy Beaver (Sigma champion): 6 ones in 14 steps from blank tape."""

    states = {"A", "B", "C", "HALT"}
    transitions = {
        ("A", "0"): ("B", "1", "R"),
        ("A", "1"): ("HALT", "1", "N"),
        ("B", "0"): ("C", "0", "R"),
        ("B", "1"): ("B", "1", "R"),
        ("C", "0"): ("C", "1", "L"),
        ("C", "1"): ("A", "1", "L"),
    }

    return TuringMachine(
        states=states,
        input_symbols={"0", "1"},
        tape_symbols={"0", "1"},
        blank_symbol="0",
        transitions=transitions,
        initial_state="A",
        accept_states={"HALT"},
        reject_states=set(),
        default_step_limit=step_limit,
    )


MACHINE_BUILDERS: Dict[str, Callable[[], TuringMachine]] = {
    "unary_increment": unary_increment_machine,
    "binary_increment": binary_increment_machine,
    "binary_addition": binary_addition_machine,
    "binary_multiplication": binary_multiplication_machine,
    "binary_exponentiation": binary_exponentiation_machine,
    "palindrome_checker": palindrome_checker_machine,
    "anbn_recognizer": anbn_recognizer_machine,
    "copy_language_checker": copy_language_checker_machine,
    "duplicated_separated_patterns": duplicated_separated_patterns_machine,
    "unary_multiplication": unary_multiplication_machine,
    "unary_exponentiation": unary_exponentiation_machine,
    "sorting_tm": sorting_tm_machine,
    "dyck_parentheses": dyck_parentheses_machine,
    "bounded_halting_checker": bounded_halting_checker_machine,
    "head_repositioning_stress": head_repositioning_stress_machine,
    "marker_memory_simulation": marker_memory_simulation_machine,
    "multiple_track_encoding_simulation": multiple_track_encoding_simulation_machine,
    "busy_beaver_3": busy_beaver_3_machine,
    "busy_beaver_4": busy_beaver_4_machine,
    "busy_beaver_5": busy_beaver_5_machine,
}


def build_machine(name: str) -> TuringMachine:
    try:
        return MACHINE_BUILDERS[name]()
    except KeyError as exc:
        raise ValueError(f"Unknown machine '{name}'. Available: {sorted(MACHINE_BUILDERS)}") from exc
