#ifndef TURING_MACHINE_H
#define TURING_MACHINE_H

#include <map>
#include <set>
#include <string>
#include <utility>

namespace tmsim {

enum class Move {
    Left,
    Right,
    Stay,
};

struct Transition {
    std::string next_state;
    char write_symbol;
    Move move;
};

struct RunResult {
    bool halted;
    bool accepted;
    bool rejected;
    std::string halt_reason;
    std::size_t steps;
    std::string final_state;
    long long head_position;
    std::string tape_output;
    std::size_t non_blank_cells;
    std::size_t symbols_written;
    long long max_head_distance;
    double elapsed_ms;
};

class Tape {
public:
    explicit Tape(char blank_symbol, const std::string& input_tape = "");

    char read(long long index) const;
    void write(long long index, char symbol);
    std::size_t non_blank_count() const;
    std::string to_string() const;

private:
    char blank_symbol_;
    std::map<long long, char> cells_;
};

class TuringMachine {
public:
    using TransitionKey = std::pair<std::string, char>;
    using TransitionTable = std::map<TransitionKey, Transition>;

    TuringMachine(
        std::set<std::string> states,
        std::set<char> input_symbols,
        std::set<char> tape_symbols,
        char blank_symbol,
        TransitionTable transitions,
        std::string initial_state,
        std::set<std::string> accept_states,
        std::set<std::string> reject_states,
        std::size_t default_step_limit = 1000000);

    RunResult run(const std::string& input_tape, std::size_t step_limit = 0) const;

private:
    void validate_definition() const;

    std::set<std::string> states_;
    std::set<char> input_symbols_;
    std::set<char> tape_symbols_;
    char blank_symbol_;
    TransitionTable transitions_;
    std::string initial_state_;
    std::set<std::string> accept_states_;
    std::set<std::string> reject_states_;
    std::size_t default_step_limit_;
};

}  // namespace tmsim

#endif
