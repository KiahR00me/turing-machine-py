#include "turing_machine.h"

#include <chrono>
#include <stdexcept>

namespace tmsim {

Tape::Tape(char blank_symbol, const std::string& input_tape) : blank_symbol_(blank_symbol) {
    for (std::size_t i = 0; i < input_tape.size(); ++i) {
        const char symbol = input_tape[i];
        if (symbol != blank_symbol_) {
            cells_[static_cast<long long>(i)] = symbol;
        }
    }
}

char Tape::read(long long index) const {
    const auto iterator = cells_.find(index);
    if (iterator == cells_.end()) {
        return blank_symbol_;
    }
    return iterator->second;
}

void Tape::write(long long index, char symbol) {
    if (symbol == blank_symbol_) {
        cells_.erase(index);
    } else {
        cells_[index] = symbol;
    }
}

std::size_t Tape::non_blank_count() const {
    return cells_.size();
}

std::string Tape::to_string() const {
    if (cells_.empty()) {
        return "";
    }

    const long long left = cells_.begin()->first;
    const long long right = cells_.rbegin()->first;

    std::string output;
    output.reserve(static_cast<std::size_t>(right - left + 1));
    for (long long index = left; index <= right; ++index) {
        output.push_back(read(index));
    }

    return output;
}

TuringMachine::TuringMachine(
    std::set<std::string> states,
    std::set<char> input_symbols,
    std::set<char> tape_symbols,
    char blank_symbol,
    TransitionTable transitions,
    std::string initial_state,
    std::set<std::string> accept_states,
    std::set<std::string> reject_states,
    std::size_t default_step_limit)
    : states_(std::move(states)),
      input_symbols_(std::move(input_symbols)),
      tape_symbols_(std::move(tape_symbols)),
      blank_symbol_(blank_symbol),
      transitions_(std::move(transitions)),
      initial_state_(std::move(initial_state)),
      accept_states_(std::move(accept_states)),
      reject_states_(std::move(reject_states)),
      default_step_limit_(default_step_limit) {
    validate_definition();
}

void TuringMachine::validate_definition() const {
    if (states_.find(initial_state_) == states_.end()) {
        throw std::invalid_argument("initial_state is not part of states");
    }

    if (tape_symbols_.find(blank_symbol_) == tape_symbols_.end()) {
        throw std::invalid_argument("blank_symbol must be in tape_symbols");
    }

    for (const auto& state : accept_states_) {
        if (states_.find(state) == states_.end()) {
            throw std::invalid_argument("accept_state not found in states");
        }
    }

    for (const auto& state : reject_states_) {
        if (states_.find(state) == states_.end()) {
            throw std::invalid_argument("reject_state not found in states");
        }
    }

    for (const auto symbol : input_symbols_) {
        if (tape_symbols_.find(symbol) == tape_symbols_.end()) {
            throw std::invalid_argument("input symbol not found in tape_symbols");
        }
    }

    for (const auto& entry : transitions_) {
        const auto& key = entry.first;
        const auto& transition = entry.second;

        if (states_.find(key.first) == states_.end()) {
            throw std::invalid_argument("transition references unknown state");
        }

        if (tape_symbols_.find(key.second) == tape_symbols_.end()) {
            throw std::invalid_argument("transition reads unknown tape symbol");
        }

        if (states_.find(transition.next_state) == states_.end()) {
            throw std::invalid_argument("transition references unknown next_state");
        }

        if (tape_symbols_.find(transition.write_symbol) == tape_symbols_.end()) {
            throw std::invalid_argument("transition writes unknown tape symbol");
        }
    }
}

RunResult TuringMachine::run(const std::string& input_tape, std::size_t step_limit) const {
    for (const auto symbol : input_tape) {
        if (input_symbols_.find(symbol) == input_symbols_.end()) {
            throw std::invalid_argument("input tape contains symbols outside input alphabet");
        }
    }

    Tape tape(blank_symbol_, input_tape);
    std::string state = initial_state_;
    long long head = 0;
    std::size_t steps = 0;
    std::size_t writes = 0;
    long long max_head_distance = 0;

    const std::size_t active_step_limit = (step_limit == 0) ? default_step_limit_ : step_limit;
    const auto start = std::chrono::steady_clock::now();

    std::string halt_reason;

    while (true) {
        if (accept_states_.find(state) != accept_states_.end()) {
            halt_reason = "accepted";
            break;
        }

        if (reject_states_.find(state) != reject_states_.end()) {
            halt_reason = "rejected_state";
            break;
        }

        if (steps >= active_step_limit) {
            halt_reason = "step_limit_exceeded";
            break;
        }

        const char read_symbol = tape.read(head);
        const auto transition_iterator = transitions_.find({state, read_symbol});
        if (transition_iterator == transitions_.end()) {
            halt_reason = "no_transition";
            break;
        }

        const Transition& transition = transition_iterator->second;
        if (read_symbol != transition.write_symbol) {
            ++writes;
        }

        tape.write(head, transition.write_symbol);

        if (transition.move == Move::Left) {
            --head;
        } else if (transition.move == Move::Right) {
            ++head;
        }

        state = transition.next_state;
        ++steps;

        const long long distance = (head < 0) ? -head : head;
        if (distance > max_head_distance) {
            max_head_distance = distance;
        }
    }

    const auto finish = std::chrono::steady_clock::now();
    const std::chrono::duration<double, std::milli> elapsed = finish - start;

    const bool accepted = accept_states_.find(state) != accept_states_.end();
    const bool rejected =
        (reject_states_.find(state) != reject_states_.end()) || (halt_reason == "no_transition" && !accepted);

    return RunResult{
        halt_reason != "step_limit_exceeded",
        accepted,
        rejected,
        halt_reason,
        steps,
        state,
        head,
        tape.to_string(),
        tape.non_blank_count(),
        writes,
        max_head_distance,
        elapsed.count(),
    };
}

}  // namespace tmsim
