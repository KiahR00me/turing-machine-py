from __future__ import annotations

from dataclasses import dataclass, asdict
from time import perf_counter
from typing import Dict, Iterable, Mapping, MutableMapping, Optional, Tuple, Literal

Move = Literal["L", "R", "N"]
Transition = Tuple[str, str, Move]


class Tape:
    """Sparse tape representation with unbounded integer indexes."""

    def __init__(self, input_tape: str = "", blank_symbol: str = "_") -> None:
        if len(blank_symbol) != 1:
            raise ValueError("blank_symbol must be a single character")

        self.blank_symbol = blank_symbol
        self.cells: MutableMapping[int, str] = {}

        for index, symbol in enumerate(input_tape):
            if symbol != self.blank_symbol:
                self.cells[index] = symbol

    def read(self, index: int) -> str:
        return self.cells.get(index, self.blank_symbol)

    def write(self, index: int, symbol: str) -> None:
        if len(symbol) != 1:
            raise ValueError("Tape symbols must be single characters")

        if symbol == self.blank_symbol:
            self.cells.pop(index, None)
        else:
            self.cells[index] = symbol

    def non_blank_count(self) -> int:
        return len(self.cells)

    def to_string(self) -> str:
        if not self.cells:
            return ""

        left = min(self.cells)
        right = max(self.cells)
        return "".join(self.read(index) for index in range(left, right + 1))


@dataclass
class RunResult:
    halted: bool
    accepted: bool
    rejected: bool
    halt_reason: str
    steps: int
    final_state: str
    head_position: int
    tape_output: str
    non_blank_cells: int
    symbols_written: int
    max_head_distance: int
    elapsed_ms: float

    def as_dict(self) -> Dict[str, object]:
        return asdict(self)


class TuringMachine:
    """Deterministic single-tape Turing machine simulator."""

    def __init__(
        self,
        states: Iterable[str],
        input_symbols: Iterable[str],
        tape_symbols: Iterable[str],
        blank_symbol: str,
        transitions: Mapping[Tuple[str, str], Transition],
        initial_state: str,
        accept_states: Iterable[str],
        reject_states: Iterable[str],
        default_step_limit: int = 1_000_000,
    ) -> None:
        if len(blank_symbol) != 1:
            raise ValueError("blank_symbol must be a single character")

        self.states = set(states)
        self.input_symbols = set(input_symbols)
        self.tape_symbols = set(tape_symbols)
        self.blank_symbol = blank_symbol
        self.transitions = dict(transitions)
        self.initial_state = initial_state
        self.accept_states = set(accept_states)
        self.reject_states = set(reject_states)
        self.default_step_limit = default_step_limit

        self._validate_definition()

    def _validate_definition(self) -> None:
        if self.initial_state not in self.states:
            raise ValueError(f"initial_state '{self.initial_state}' is not in states")

        if self.blank_symbol not in self.tape_symbols:
            raise ValueError("blank_symbol must be part of tape_symbols")

        unknown_accept = self.accept_states - self.states
        unknown_reject = self.reject_states - self.states
        if unknown_accept:
            raise ValueError(f"accept_states not in states: {sorted(unknown_accept)}")
        if unknown_reject:
            raise ValueError(f"reject_states not in states: {sorted(unknown_reject)}")

        for symbol in self.input_symbols:
            if len(symbol) != 1:
                raise ValueError("input symbols must be single characters")
            if symbol not in self.tape_symbols:
                raise ValueError(f"input symbol '{symbol}' not present in tape_symbols")

        for symbol in self.tape_symbols:
            if len(symbol) != 1:
                raise ValueError("tape symbols must be single characters")

        for (state, read_symbol), (next_state, write_symbol, move) in self.transitions.items():
            if state not in self.states:
                raise ValueError(f"transition references unknown state '{state}'")
            if next_state not in self.states:
                raise ValueError(f"transition references unknown next_state '{next_state}'")
            if read_symbol not in self.tape_symbols:
                raise ValueError(f"read symbol '{read_symbol}' is not in tape_symbols")
            if write_symbol not in self.tape_symbols:
                raise ValueError(f"write symbol '{write_symbol}' is not in tape_symbols")
            if move not in {"L", "R", "N"}:
                raise ValueError(f"invalid move '{move}', expected one of L/R/N")

    def run(self, input_tape: str, step_limit: Optional[int] = None) -> RunResult:
        for symbol in input_tape:
            if symbol not in self.input_symbols:
                raise ValueError(
                    f"Input symbol '{symbol}' is not part of input alphabet {sorted(self.input_symbols)}"
                )

        tape = Tape(input_tape=input_tape, blank_symbol=self.blank_symbol)
        state = self.initial_state
        head = 0
        steps = 0
        writes = 0
        max_head_distance = 0

        active_step_limit = self.default_step_limit if step_limit is None else step_limit
        start = perf_counter()

        while True:
            if state in self.accept_states:
                halt_reason = "accepted"
                break

            if state in self.reject_states:
                halt_reason = "rejected_state"
                break

            if steps >= active_step_limit:
                halt_reason = "step_limit_exceeded"
                break

            read_symbol = tape.read(head)
            transition = self.transitions.get((state, read_symbol))
            if transition is None:
                halt_reason = "no_transition"
                break

            next_state, write_symbol, move = transition
            if read_symbol != write_symbol:
                writes += 1

            tape.write(head, write_symbol)

            if move == "L":
                head -= 1
            elif move == "R":
                head += 1

            state = next_state
            steps += 1
            max_head_distance = max(max_head_distance, abs(head))

        elapsed_ms = (perf_counter() - start) * 1000.0

        accepted = state in self.accept_states
        rejected = state in self.reject_states or (halt_reason == "no_transition" and not accepted)

        return RunResult(
            halted=halt_reason != "step_limit_exceeded",
            accepted=accepted,
            rejected=rejected,
            halt_reason=halt_reason,
            steps=steps,
            final_state=state,
            head_position=head,
            tape_output=tape.to_string(),
            non_blank_cells=tape.non_blank_count(),
            symbols_written=writes,
            max_head_distance=max_head_distance,
            elapsed_ms=elapsed_ms,
        )
