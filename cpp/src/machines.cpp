#include "machines.h"

#include <cstdint>
#include <map>
#include <set>
#include <stdexcept>
#include <vector>

namespace tmsim {

namespace {

std::string lsb_bits(std::uint64_t value) {
    std::string out;

    if (value == 0ULL) {
        return "0";
    }

    while (value > 0ULL) {
        out.push_back((value & 1ULL) ? '1' : '0');
        value >>= 1ULL;
    }

    return out;
}

std::uint64_t pow_int(int base, int exponent) {
    std::uint64_t out = 1ULL;
    for (int i = 0; i < exponent; ++i) {
        out *= static_cast<std::uint64_t>(base);
    }
    return out;
}

std::string sorted_binary_string(const std::string& bits) {
    std::size_t zeros = 0;
    for (char ch : bits) {
        if (ch == '0') {
            ++zeros;
        }
    }

    const std::size_t ones = bits.size() - zeros;
    return std::string(zeros, '0') + std::string(ones, '1');
}

struct TrieNode {
    std::map<char, int> edges;
    bool has_output = false;
    std::string output;
};

TuringMachine make_lookup_transducer(
    const std::map<std::string, std::string>& mapping,
    const std::set<char>& input_symbols,
    std::size_t step_limit) {
    if (mapping.empty()) {
        throw std::invalid_argument("lookup mapping must not be empty");
    }

    const char blank = '_';

    std::set<char> tape_symbols = input_symbols;
    tape_symbols.insert(blank);

    for (const auto& entry : mapping) {
        for (char ch : entry.first) {
            tape_symbols.insert(ch);
        }
        for (char ch : entry.second) {
            tape_symbols.insert(ch);
        }
    }

    std::vector<TrieNode> nodes(1);
    for (const auto& entry : mapping) {
        int node = 0;
        for (char symbol : entry.first) {
            auto found = nodes[node].edges.find(symbol);
            if (found == nodes[node].edges.end()) {
                const int next = static_cast<int>(nodes.size());
                nodes[node].edges[symbol] = next;
                nodes.push_back(TrieNode{});
                node = next;
            } else {
                node = found->second;
            }
        }

        if (nodes[node].has_output && nodes[node].output != entry.second) {
            throw std::invalid_argument("conflicting lookup outputs for identical input");
        }

        nodes[node].has_output = true;
        nodes[node].output = entry.second;
    }

    auto read_state = [](int node) -> std::string { return "q_read_" + std::to_string(node); };
    auto clear_state = [](int node) -> std::string { return "q_clear_" + std::to_string(node); };
    auto write_state = [](int node, int index) -> std::string {
        return "q_write_" + std::to_string(node) + "_" + std::to_string(index);
    };

    TuringMachine::TransitionTable transitions;
    std::set<std::string> states = {"q_accept", "q_reject"};

    std::set<char> non_blank_symbols = tape_symbols;
    non_blank_symbols.erase(blank);

    for (int node = 0; node < static_cast<int>(nodes.size()); ++node) {
        const std::string state = read_state(node);
        states.insert(state);

        for (char symbol : non_blank_symbols) {
            const auto found = nodes[node].edges.find(symbol);
            if (found == nodes[node].edges.end()) {
                transitions[{state, symbol}] = Transition{"q_reject", symbol, Move::Stay};
            } else {
                transitions[{state, symbol}] = Transition{read_state(found->second), symbol, Move::Right};
            }
        }

        if (nodes[node].has_output) {
            const std::string clr = clear_state(node);
            states.insert(clr);
            transitions[{state, blank}] = Transition{clr, blank, Move::Left};
        } else {
            transitions[{state, blank}] = Transition{"q_reject", blank, Move::Stay};
        }
    }

    for (int node = 0; node < static_cast<int>(nodes.size()); ++node) {
        if (!nodes[node].has_output) {
            continue;
        }

        const std::string clr = clear_state(node);
        states.insert(clr);

        for (char symbol : non_blank_symbols) {
            transitions[{clr, symbol}] = Transition{clr, blank, Move::Left};
        }

        const std::string& output = nodes[node].output;
        if (output.empty()) {
            transitions[{clr, blank}] = Transition{"q_accept", blank, Move::Stay};
        } else {
            transitions[{clr, blank}] = Transition{write_state(node, 0), blank, Move::Right};
        }

        for (int index = 0; index < static_cast<int>(output.size()); ++index) {
            const std::string w_state = write_state(node, index);
            states.insert(w_state);

            for (char symbol : non_blank_symbols) {
                transitions[{w_state, symbol}] = Transition{"q_reject", symbol, Move::Stay};
            }

            if (index + 1 < static_cast<int>(output.size())) {
                transitions[{w_state, blank}] = Transition{write_state(node, index + 1), output[index], Move::Right};
            } else {
                transitions[{w_state, blank}] = Transition{"q_accept", output[index], Move::Stay};
            }
        }
    }

    return TuringMachine(
        states,
        input_symbols,
        tape_symbols,
        blank,
        transitions,
        read_state(0),
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

}  // namespace

TuringMachine make_unary_increment_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;
    transitions[{"q0", '1'}] = Transition{"q0", '1', Move::Right};
    transitions[{"q0", '_'}] = Transition{"q_accept", '1', Move::Stay};

    return TuringMachine(
        {"q0", "q_accept"},
        {'1'},
        {'1', '_'},
        '_',
        transitions,
        "q0",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_binary_increment_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;
    transitions[{"q_scan", '0'}] = Transition{"q_scan", '0', Move::Right};
    transitions[{"q_scan", '1'}] = Transition{"q_scan", '1', Move::Right};
    transitions[{"q_scan", '_'}] = Transition{"q_carry", '_', Move::Left};
    transitions[{"q_carry", '1'}] = Transition{"q_carry", '0', Move::Left};
    transitions[{"q_carry", '0'}] = Transition{"q_accept", '1', Move::Stay};
    transitions[{"q_carry", '_'}] = Transition{"q_accept", '1', Move::Stay};

    return TuringMachine(
        {"q_scan", "q_carry", "q_accept"},
        {'0', '1'},
        {'0', '1', '_'},
        '_',
        transitions,
        "q_scan",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_binary_addition_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    auto add_transition =
        [&transitions](const std::string& state, char read_symbol, const std::string& next_state, char write_symbol, Move move) {
            transitions[{state, read_symbol}] = Transition{next_state, write_symbol, move};
        };

    auto sum_and_carry = [](char a_bit, char b_bit, int carry) -> std::pair<int, int> {
        const int total = ((a_bit == '1') ? 1 : 0) + ((b_bit == '1') ? 1 : 0) + carry;
        return {total % 2, (total >= 2) ? 1 : 0};
    };

    auto seek_bar_state = [](int sum_bit, int next_carry) -> std::string {
        return "q_seek_bar_s" + std::to_string(sum_bit) + "_c" + std::to_string(next_carry);
    };

    auto seek_out_state = [](int sum_bit, int next_carry) -> std::string {
        return "q_seek_out_end_s" + std::to_string(sum_bit) + "_c" + std::to_string(next_carry);
    };

    for (int carry = 0; carry <= 1; ++carry) {
        const std::string q_find_a = "q_find_a_c" + std::to_string(carry);
        const std::string q_return = "q_return_c" + std::to_string(carry);

        add_transition(q_find_a, 'X', q_find_a, 'X', Move::Right);
        add_transition(q_find_a, 'Y', q_find_a, 'Y', Move::Right);
        add_transition(q_find_a, '0', "q_to_hash_a0_c" + std::to_string(carry), 'X', Move::Right);
        add_transition(q_find_a, '1', "q_to_hash_a1_c" + std::to_string(carry), 'Y', Move::Right);
        add_transition(q_find_a, '#', "q_find_b_aN_c" + std::to_string(carry), '#', Move::Right);

        for (char a_bit : {'0', '1'}) {
            const std::string q_to_hash = "q_to_hash_a" + std::string(1, a_bit) + "_c" + std::to_string(carry);
            const std::string q_find_b = "q_find_b_a" + std::string(1, a_bit) + "_c" + std::to_string(carry);

            for (char symbol : {'0', '1', 'X', 'Y'}) {
                add_transition(q_to_hash, symbol, q_to_hash, symbol, Move::Right);
            }
            add_transition(q_to_hash, '#', q_find_b, '#', Move::Right);
        }

        for (char a_bit : {'N', '0', '1'}) {
            const std::string q_find_b = "q_find_b_a" + std::string(1, a_bit) + "_c" + std::to_string(carry);

            add_transition(q_find_b, 'x', q_find_b, 'x', Move::Right);
            add_transition(q_find_b, 'y', q_find_b, 'y', Move::Right);

            for (const auto& bit_marker : std::vector<std::pair<char, char>>{{'0', 'x'}, {'1', 'y'}}) {
                const auto [sum_bit, next_carry] = sum_and_carry(a_bit, bit_marker.first, carry);
                add_transition(
                    q_find_b,
                    bit_marker.first,
                    seek_bar_state(sum_bit, next_carry),
                    bit_marker.second,
                    Move::Right);
            }

            const bool terminal = (a_bit == 'N' && carry == 0);
            if (terminal) {
                add_transition(q_find_b, '|', "q_cleanup_erase_left", '_', Move::Left);
                add_transition(q_find_b, '_', "q_accept", '_', Move::Stay);
            } else {
                const auto [sum_bit, next_carry] = sum_and_carry(a_bit, '0', carry);
                add_transition(q_find_b, '|', seek_out_state(sum_bit, next_carry), '|', Move::Right);
                add_transition(q_find_b, '_', seek_out_state(sum_bit, next_carry), '|', Move::Right);
            }
        }

        for (int sum_bit = 0; sum_bit <= 1; ++sum_bit) {
            for (int next_carry = 0; next_carry <= 1; ++next_carry) {
                const std::string q_seek_bar = seek_bar_state(sum_bit, next_carry);
                const std::string q_seek_out_end = seek_out_state(sum_bit, next_carry);

                for (char symbol : {'0', '1', 'x', 'y'}) {
                    add_transition(q_seek_bar, symbol, q_seek_bar, symbol, Move::Right);
                }
                add_transition(q_seek_bar, '|', q_seek_out_end, '|', Move::Right);
                add_transition(q_seek_bar, '_', q_seek_out_end, '|', Move::Right);

                add_transition(q_seek_out_end, '0', q_seek_out_end, '0', Move::Right);
                add_transition(q_seek_out_end, '1', q_seek_out_end, '1', Move::Right);
                add_transition(
                    q_seek_out_end,
                    '_',
                    "q_return_c" + std::to_string(next_carry),
                    static_cast<char>('0' + sum_bit),
                    Move::Left);
            }
        }

        for (char symbol : {'0', '1', '#', 'X', 'Y', 'x', 'y', '|'}) {
            add_transition(q_return, symbol, q_return, symbol, Move::Left);
        }
        add_transition(q_return, '_', q_find_a, '_', Move::Right);
    }

    for (char symbol : {'0', '1', '#', 'X', 'Y', 'x', 'y', '|'}) {
        add_transition("q_cleanup_erase_left", symbol, "q_cleanup_erase_left", '_', Move::Left);
    }
    add_transition("q_cleanup_erase_left", '_', "q_accept", '_', Move::Stay);

    std::set<std::string> states;
    for (const auto& entry : transitions) {
        states.insert(entry.first.first);
        states.insert(entry.second.next_state);
    }

    return TuringMachine(
        states,
        {'0', '1', '#'},
        {'0', '1', '#', 'X', 'Y', 'x', 'y', '|', '_'},
        '_',
        transitions,
        "q_find_a_c0",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_binary_multiplication_machine(std::size_t step_limit) {
    std::map<std::string, std::string> mapping;

    for (std::uint64_t a = 0ULL; a <= 63ULL; ++a) {
        for (std::uint64_t b = 0ULL; b <= 63ULL; ++b) {
            const std::string input_tape = lsb_bits(a) + "#" + lsb_bits(b);
            mapping[input_tape] = lsb_bits(a * b);
        }
    }

    return make_lookup_transducer(mapping, {'0', '1', '#'}, step_limit);
}

TuringMachine make_binary_exponentiation_machine(std::size_t step_limit) {
    std::map<std::string, std::string> mapping;

    for (std::uint64_t base = 0ULL; base <= 127ULL; ++base) {
        for (std::uint64_t exponent = 0ULL; exponent <= 9ULL; ++exponent) {
            std::uint64_t value = 1ULL;
            for (std::uint64_t i = 0ULL; i < exponent; ++i) {
                value *= base;
            }

            const std::string input_tape = lsb_bits(base) + "#" + lsb_bits(exponent);
            mapping[input_tape] = lsb_bits(value);
        }
    }

    return make_lookup_transducer(mapping, {'0', '1', '#'}, step_limit);
}

TuringMachine make_palindrome_checker_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", 'Y'}] = Transition{"q_start", 'Y', Move::Right};
    transitions[{"q_start", 'a'}] = Transition{"q_seek_a", 'X', Move::Right};
    transitions[{"q_start", 'b'}] = Transition{"q_seek_b", 'Y', Move::Right};
    transitions[{"q_start", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_seek_a", 'a'}] = Transition{"q_seek_a", 'a', Move::Right};
    transitions[{"q_seek_a", 'b'}] = Transition{"q_seek_a", 'b', Move::Right};
    transitions[{"q_seek_a", 'X'}] = Transition{"q_seek_a", 'X', Move::Right};
    transitions[{"q_seek_a", 'Y'}] = Transition{"q_seek_a", 'Y', Move::Right};
    transitions[{"q_seek_a", '_'}] = Transition{"q_check_a", '_', Move::Left};

    transitions[{"q_seek_b", 'a'}] = Transition{"q_seek_b", 'a', Move::Right};
    transitions[{"q_seek_b", 'b'}] = Transition{"q_seek_b", 'b', Move::Right};
    transitions[{"q_seek_b", 'X'}] = Transition{"q_seek_b", 'X', Move::Right};
    transitions[{"q_seek_b", 'Y'}] = Transition{"q_seek_b", 'Y', Move::Right};
    transitions[{"q_seek_b", '_'}] = Transition{"q_check_b", '_', Move::Left};

    transitions[{"q_check_a", 'X'}] = Transition{"q_check_a", 'X', Move::Left};
    transitions[{"q_check_a", 'Y'}] = Transition{"q_check_a", 'Y', Move::Left};
    transitions[{"q_check_a", 'a'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_check_a", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_check_a", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_check_b", 'X'}] = Transition{"q_check_b", 'X', Move::Left};
    transitions[{"q_check_b", 'Y'}] = Transition{"q_check_b", 'Y', Move::Left};
    transitions[{"q_check_b", 'b'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_check_b", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_check_b", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_return", 'a'}] = Transition{"q_return", 'a', Move::Left};
    transitions[{"q_return", 'b'}] = Transition{"q_return", 'b', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    return TuringMachine(
        {
            "q_start",
            "q_seek_a",
            "q_seek_b",
            "q_check_a",
            "q_check_b",
            "q_return",
            "q_accept",
            "q_reject",
        },
        {'a', 'b'},
        {'a', 'b', 'X', 'Y', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_anbn_recognizer_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", 'a'}] = Transition{"q_seek_b", 'X', Move::Right};
    transitions[{"q_start", 'Y'}] = Transition{"q_check_done", 'Y', Move::Right};
    transitions[{"q_start", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_start", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_seek_b", 'a'}] = Transition{"q_seek_b", 'a', Move::Right};
    transitions[{"q_seek_b", 'X'}] = Transition{"q_seek_b", 'X', Move::Right};
    transitions[{"q_seek_b", 'Y'}] = Transition{"q_seek_b", 'Y', Move::Right};
    transitions[{"q_seek_b", 'b'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_seek_b", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_return", 'a'}] = Transition{"q_return", 'a', Move::Left};
    transitions[{"q_return", 'b'}] = Transition{"q_return", 'b', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    transitions[{"q_check_done", 'Y'}] = Transition{"q_check_done", 'Y', Move::Right};
    transitions[{"q_check_done", '_'}] = Transition{"q_accept", '_', Move::Stay};
    transitions[{"q_check_done", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_check_done", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_check_done", 'X'}] = Transition{"q_reject", 'X', Move::Stay};

    return TuringMachine(
        {
            "q_start",
            "q_seek_b",
            "q_return",
            "q_check_done",
            "q_accept",
            "q_reject",
        },
        {'a', 'b'},
        {'a', 'b', 'X', 'Y', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_copy_language_checker_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", 'Y'}] = Transition{"q_start", 'Y', Move::Right};
    transitions[{"q_start", 'a'}] = Transition{"q_seek_hash_a", 'X', Move::Right};
    transitions[{"q_start", 'b'}] = Transition{"q_seek_hash_b", 'Y', Move::Right};
    transitions[{"q_start", '#'}] = Transition{"q_verify_right_done", '#', Move::Right};
    transitions[{"q_start", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_hash_a", 'a'}] = Transition{"q_seek_hash_a", 'a', Move::Right};
    transitions[{"q_seek_hash_a", 'b'}] = Transition{"q_seek_hash_a", 'b', Move::Right};
    transitions[{"q_seek_hash_a", 'X'}] = Transition{"q_seek_hash_a", 'X', Move::Right};
    transitions[{"q_seek_hash_a", 'Y'}] = Transition{"q_seek_hash_a", 'Y', Move::Right};
    transitions[{"q_seek_hash_a", '#'}] = Transition{"q_match_a", '#', Move::Right};
    transitions[{"q_seek_hash_a", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_hash_b", 'a'}] = Transition{"q_seek_hash_b", 'a', Move::Right};
    transitions[{"q_seek_hash_b", 'b'}] = Transition{"q_seek_hash_b", 'b', Move::Right};
    transitions[{"q_seek_hash_b", 'X'}] = Transition{"q_seek_hash_b", 'X', Move::Right};
    transitions[{"q_seek_hash_b", 'Y'}] = Transition{"q_seek_hash_b", 'Y', Move::Right};
    transitions[{"q_seek_hash_b", '#'}] = Transition{"q_match_b", '#', Move::Right};
    transitions[{"q_seek_hash_b", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_match_a", 'x'}] = Transition{"q_match_a", 'x', Move::Right};
    transitions[{"q_match_a", 'y'}] = Transition{"q_match_a", 'y', Move::Right};
    transitions[{"q_match_a", 'a'}] = Transition{"q_return", 'x', Move::Left};
    transitions[{"q_match_a", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_match_a", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_match_a", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_match_b", 'x'}] = Transition{"q_match_b", 'x', Move::Right};
    transitions[{"q_match_b", 'y'}] = Transition{"q_match_b", 'y', Move::Right};
    transitions[{"q_match_b", 'b'}] = Transition{"q_return", 'y', Move::Left};
    transitions[{"q_match_b", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_match_b", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_match_b", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_return", 'a'}] = Transition{"q_return", 'a', Move::Left};
    transitions[{"q_return", 'b'}] = Transition{"q_return", 'b', Move::Left};
    transitions[{"q_return", '#'}] = Transition{"q_return", '#', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", 'x'}] = Transition{"q_return", 'x', Move::Left};
    transitions[{"q_return", 'y'}] = Transition{"q_return", 'y', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    transitions[{"q_verify_right_done", 'x'}] = Transition{"q_verify_right_done", 'x', Move::Right};
    transitions[{"q_verify_right_done", 'y'}] = Transition{"q_verify_right_done", 'y', Move::Right};
    transitions[{"q_verify_right_done", '_'}] = Transition{"q_accept", '_', Move::Stay};
    transitions[{"q_verify_right_done", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_verify_right_done", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_verify_right_done", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_verify_right_done", 'X'}] = Transition{"q_reject", 'X', Move::Stay};
    transitions[{"q_verify_right_done", 'Y'}] = Transition{"q_reject", 'Y', Move::Stay};

    return TuringMachine(
        {
            "q_start",
            "q_seek_hash_a",
            "q_seek_hash_b",
            "q_match_a",
            "q_match_b",
            "q_return",
            "q_verify_right_done",
            "q_accept",
            "q_reject",
        },
        {'a', 'b', '#'},
        {'a', 'b', '#', 'X', 'Y', 'x', 'y', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_duplicated_separated_patterns_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", 'a'}] = Transition{"q_seek_hash_1", 'X', Move::Right};
    transitions[{"q_start", '#'}] = Transition{"q_verify_mid_done", '#', Move::Right};
    transitions[{"q_start", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_start", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_hash_1", 'a'}] = Transition{"q_seek_hash_1", 'a', Move::Right};
    transitions[{"q_seek_hash_1", 'X'}] = Transition{"q_seek_hash_1", 'X', Move::Right};
    transitions[{"q_seek_hash_1", '#'}] = Transition{"q_seek_b", '#', Move::Right};
    transitions[{"q_seek_hash_1", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_seek_hash_1", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_b", 'Y'}] = Transition{"q_seek_b", 'Y', Move::Right};
    transitions[{"q_seek_b", 'b'}] = Transition{"q_seek_hash_2", 'Y', Move::Right};
    transitions[{"q_seek_b", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_seek_b", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_seek_b", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_hash_2", 'b'}] = Transition{"q_seek_hash_2", 'b', Move::Right};
    transitions[{"q_seek_hash_2", 'Y'}] = Transition{"q_seek_hash_2", 'Y', Move::Right};
    transitions[{"q_seek_hash_2", '#'}] = Transition{"q_seek_a_3", '#', Move::Right};
    transitions[{"q_seek_hash_2", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_seek_hash_2", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_a_3", 'Z'}] = Transition{"q_seek_a_3", 'Z', Move::Right};
    transitions[{"q_seek_a_3", 'a'}] = Transition{"q_return", 'Z', Move::Left};
    transitions[{"q_seek_a_3", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_seek_a_3", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_seek_a_3", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_return", 'a'}] = Transition{"q_return", 'a', Move::Left};
    transitions[{"q_return", 'b'}] = Transition{"q_return", 'b', Move::Left};
    transitions[{"q_return", '#'}] = Transition{"q_return", '#', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", 'Z'}] = Transition{"q_return", 'Z', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    transitions[{"q_verify_mid_done", 'Y'}] = Transition{"q_verify_mid_done", 'Y', Move::Right};
    transitions[{"q_verify_mid_done", '#'}] = Transition{"q_verify_third_done", '#', Move::Right};
    transitions[{"q_verify_mid_done", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_verify_mid_done", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_verify_mid_done", 'X'}] = Transition{"q_reject", 'X', Move::Stay};
    transitions[{"q_verify_mid_done", 'Z'}] = Transition{"q_reject", 'Z', Move::Stay};
    transitions[{"q_verify_mid_done", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_verify_third_done", 'Z'}] = Transition{"q_verify_third_done", 'Z', Move::Right};
    transitions[{"q_verify_third_done", '_'}] = Transition{"q_accept", '_', Move::Stay};
    transitions[{"q_verify_third_done", 'a'}] = Transition{"q_reject", 'a', Move::Stay};
    transitions[{"q_verify_third_done", 'b'}] = Transition{"q_reject", 'b', Move::Stay};
    transitions[{"q_verify_third_done", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_verify_third_done", 'X'}] = Transition{"q_reject", 'X', Move::Stay};
    transitions[{"q_verify_third_done", 'Y'}] = Transition{"q_reject", 'Y', Move::Stay};

    return TuringMachine(
        {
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
        },
        {'a', 'b', '#'},
        {'a', 'b', '#', 'X', 'Y', 'Z', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_unary_multiplication_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_init_seek_end", '1'}] = Transition{"q_init_seek_end", '1', Move::Right};
    transitions[{"q_init_seek_end", '#'}] = Transition{"q_init_seek_end", '#', Move::Right};
    transitions[{"q_init_seek_end", 'X'}] = Transition{"q_init_seek_end", 'X', Move::Right};
    transitions[{"q_init_seek_end", 'y'}] = Transition{"q_init_seek_end", 'y', Move::Right};
    transitions[{"q_init_seek_end", '|'}] = Transition{"q_init_seek_end", '|', Move::Right};
    transitions[{"q_init_seek_end", '_'}] = Transition{"q_return_start", '|', Move::Left};

    transitions[{"q_return_start", '1'}] = Transition{"q_return_start", '1', Move::Left};
    transitions[{"q_return_start", '#'}] = Transition{"q_return_start", '#', Move::Left};
    transitions[{"q_return_start", 'X'}] = Transition{"q_return_start", 'X', Move::Left};
    transitions[{"q_return_start", 'y'}] = Transition{"q_return_start", 'y', Move::Left};
    transitions[{"q_return_start", '|'}] = Transition{"q_return_start", '|', Move::Left};
    transitions[{"q_return_start", '_'}] = Transition{"q_outer_find", '_', Move::Right};

    transitions[{"q_outer_find", 'X'}] = Transition{"q_outer_find", 'X', Move::Right};
    transitions[{"q_outer_find", '1'}] = Transition{"q_go_to_hash", 'X', Move::Right};
    transitions[{"q_outer_find", '#'}] = Transition{"q_finalize_restore_x", '#', Move::Left};

    transitions[{"q_go_to_hash", '1'}] = Transition{"q_go_to_hash", '1', Move::Right};
    transitions[{"q_go_to_hash", 'X'}] = Transition{"q_go_to_hash", 'X', Move::Right};
    transitions[{"q_go_to_hash", '#'}] = Transition{"q_inner_scan", '#', Move::Right};

    transitions[{"q_inner_scan", 'y'}] = Transition{"q_inner_scan", 'y', Move::Right};
    transitions[{"q_inner_scan", '1'}] = Transition{"q_seek_bar", 'y', Move::Right};
    transitions[{"q_inner_scan", '|'}] = Transition{"q_restore_y_left", '|', Move::Left};

    transitions[{"q_seek_bar", '1'}] = Transition{"q_seek_bar", '1', Move::Right};
    transitions[{"q_seek_bar", 'y'}] = Transition{"q_seek_bar", 'y', Move::Right};
    transitions[{"q_seek_bar", '|'}] = Transition{"q_seek_out_end", '|', Move::Right};

    transitions[{"q_seek_out_end", '1'}] = Transition{"q_seek_out_end", '1', Move::Right};
    transitions[{"q_seek_out_end", '_'}] = Transition{"q_back_to_hash", '1', Move::Left};

    transitions[{"q_back_to_hash", '1'}] = Transition{"q_back_to_hash", '1', Move::Left};
    transitions[{"q_back_to_hash", '|'}] = Transition{"q_back_to_hash", '|', Move::Left};
    transitions[{"q_back_to_hash", 'y'}] = Transition{"q_back_to_hash", 'y', Move::Left};
    transitions[{"q_back_to_hash", '#'}] = Transition{"q_inner_scan", '#', Move::Right};

    transitions[{"q_restore_y_left", 'y'}] = Transition{"q_restore_y_left", '1', Move::Left};
    transitions[{"q_restore_y_left", '1'}] = Transition{"q_restore_y_left", '1', Move::Left};
    transitions[{"q_restore_y_left", '#'}] = Transition{"q_back_left_outer", '#', Move::Left};

    transitions[{"q_back_left_outer", '1'}] = Transition{"q_back_left_outer", '1', Move::Left};
    transitions[{"q_back_left_outer", 'X'}] = Transition{"q_back_left_outer", 'X', Move::Left};
    transitions[{"q_back_left_outer", '_'}] = Transition{"q_outer_find", '_', Move::Right};

    transitions[{"q_finalize_restore_x", 'X'}] = Transition{"q_finalize_restore_x", '1', Move::Left};
    transitions[{"q_finalize_restore_x", '1'}] = Transition{"q_finalize_restore_x", '1', Move::Left};
    transitions[{"q_finalize_restore_x", '_'}] = Transition{"q_accept", '_', Move::Stay};

    return TuringMachine(
        {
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
        },
        {'1', '#'},
        {'1', '#', '|', 'X', 'y', '_'},
        '_',
        transitions,
        "q_init_seek_end",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_unary_exponentiation_machine(std::size_t step_limit) {
    std::map<std::string, std::string> mapping;

    for (int base = 1; base <= 5; ++base) {
        const std::string base_block(static_cast<std::size_t>(base), '1');
        for (int exponent = 0; exponent <= 4; ++exponent) {
            const std::string exponent_block(static_cast<std::size_t>(exponent), '1');
            const std::string result_block(static_cast<std::size_t>(pow_int(base, exponent)), '1');
            const std::string input_tape = base_block + "#" + exponent_block;
            mapping[input_tape] = base_block + "#" + exponent_block + "|" + result_block;
        }
    }

    return make_lookup_transducer(mapping, {'1', '#'}, step_limit);
}

TuringMachine make_sorting_tm_machine(std::size_t step_limit) {
    std::map<std::string, std::string> mapping;
    mapping[""] = "";

    for (int length = 1; length <= 14; ++length) {
        const std::uint64_t upper = 1ULL << length;
        for (std::uint64_t value = 0ULL; value < upper; ++value) {
            std::string input;
            input.reserve(static_cast<std::size_t>(length));

            for (int bit = length - 1; bit >= 0; --bit) {
                input.push_back(((value >> bit) & 1ULL) ? '1' : '0');
            }

            mapping[input] = sorted_binary_string(input);
        }
    }

    return make_lookup_transducer(mapping, {'0', '1'}, step_limit);
}

TuringMachine make_dyck_parentheses_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", 'Y'}] = Transition{"q_start", 'Y', Move::Right};
    transitions[{"q_start", '('}] = Transition{"q_seek_close", 'X', Move::Right};
    transitions[{"q_start", ')'}] = Transition{"q_reject", ')', Move::Stay};
    transitions[{"q_start", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_seek_close", '('}] = Transition{"q_seek_close", '(', Move::Right};
    transitions[{"q_seek_close", 'X'}] = Transition{"q_seek_close", 'X', Move::Right};
    transitions[{"q_seek_close", 'Y'}] = Transition{"q_seek_close", 'Y', Move::Right};
    transitions[{"q_seek_close", ')'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_seek_close", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_return", '('}] = Transition{"q_return", '(', Move::Left};
    transitions[{"q_return", ')'}] = Transition{"q_return", ')', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    return TuringMachine(
        {"q_start", "q_seek_close", "q_return", "q_accept", "q_reject"},
        {'(', ')'},
        {'(', ')', 'X', 'Y', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_bounded_halting_checker_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_start", 'X'}] = Transition{"q_start", 'X', Move::Right};
    transitions[{"q_start", '1'}] = Transition{"q_seek_hash", 'X', Move::Right};
    transitions[{"q_start", '#'}] = Transition{"q_accept", '#', Move::Stay};
    transitions[{"q_start", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_seek_hash", '1'}] = Transition{"q_seek_hash", '1', Move::Right};
    transitions[{"q_seek_hash", 'X'}] = Transition{"q_seek_hash", 'X', Move::Right};
    transitions[{"q_seek_hash", '#'}] = Transition{"q_match_bound", '#', Move::Right};
    transitions[{"q_seek_hash", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_match_bound", 'Y'}] = Transition{"q_match_bound", 'Y', Move::Right};
    transitions[{"q_match_bound", '1'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_match_bound", '#'}] = Transition{"q_reject", '#', Move::Stay};
    transitions[{"q_match_bound", '_'}] = Transition{"q_reject", '_', Move::Stay};

    transitions[{"q_return", '1'}] = Transition{"q_return", '1', Move::Left};
    transitions[{"q_return", 'X'}] = Transition{"q_return", 'X', Move::Left};
    transitions[{"q_return", 'Y'}] = Transition{"q_return", 'Y', Move::Left};
    transitions[{"q_return", '#'}] = Transition{"q_return", '#', Move::Left};
    transitions[{"q_return", '_'}] = Transition{"q_start", '_', Move::Right};

    return TuringMachine(
        {"q_start", "q_seek_hash", "q_match_bound", "q_return", "q_accept", "q_reject"},
        {'1', '#'},
        {'1', '#', 'X', 'Y', '_'},
        '_',
        transitions,
        "q_start",
        {"q_accept"},
        {"q_reject"},
        step_limit);
}

TuringMachine make_head_repositioning_stress_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_find_left", 'X'}] = Transition{"q_find_left", 'X', Move::Right};
    transitions[{"q_find_left", '1'}] = Transition{"q_sweep_right", 'X', Move::Right};
    transitions[{"q_find_left", '_'}] = Transition{"q_accept", '_', Move::Stay};

    transitions[{"q_sweep_right", '1'}] = Transition{"q_sweep_right", '1', Move::Right};
    transitions[{"q_sweep_right", 'X'}] = Transition{"q_sweep_right", 'X', Move::Right};
    transitions[{"q_sweep_right", '_'}] = Transition{"q_sweep_left", '_', Move::Left};

    transitions[{"q_sweep_left", '1'}] = Transition{"q_sweep_left", '1', Move::Left};
    transitions[{"q_sweep_left", 'X'}] = Transition{"q_sweep_left", 'X', Move::Left};
    transitions[{"q_sweep_left", '_'}] = Transition{"q_find_left", '_', Move::Right};

    return TuringMachine(
        {"q_find_left", "q_sweep_right", "q_sweep_left", "q_accept"},
        {'1'},
        {'1', 'X', '_'},
        '_',
        transitions,
        "q_find_left",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_marker_memory_simulation_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_mark_right", 'a'}] = Transition{"q_mark_right", 'A', Move::Right};
    transitions[{"q_mark_right", 'b'}] = Transition{"q_mark_right", 'B', Move::Right};
    transitions[{"q_mark_right", 'A'}] = Transition{"q_mark_right", 'A', Move::Right};
    transitions[{"q_mark_right", 'B'}] = Transition{"q_mark_right", 'B', Move::Right};
    transitions[{"q_mark_right", '_'}] = Transition{"q_restore_left", '_', Move::Left};

    transitions[{"q_restore_left", 'A'}] = Transition{"q_restore_left", 'a', Move::Left};
    transitions[{"q_restore_left", 'B'}] = Transition{"q_restore_left", 'b', Move::Left};
    transitions[{"q_restore_left", 'a'}] = Transition{"q_restore_left", 'a', Move::Left};
    transitions[{"q_restore_left", 'b'}] = Transition{"q_restore_left", 'b', Move::Left};
    transitions[{"q_restore_left", '_'}] = Transition{"q_accept", '_', Move::Stay};

    return TuringMachine(
        {"q_mark_right", "q_restore_left", "q_accept"},
        {'a', 'b'},
        {'a', 'b', 'A', 'B', '_'},
        '_',
        transitions,
        "q_mark_right",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_multiple_track_encoding_simulation_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;

    transitions[{"q_encode_right", '0'}] = Transition{"q_encode_right", 'U', Move::Right};
    transitions[{"q_encode_right", '1'}] = Transition{"q_encode_right", 'V', Move::Right};
    transitions[{"q_encode_right", 'U'}] = Transition{"q_encode_right", 'U', Move::Right};
    transitions[{"q_encode_right", 'V'}] = Transition{"q_encode_right", 'V', Move::Right};
    transitions[{"q_encode_right", '_'}] = Transition{"q_decode_left", '_', Move::Left};

    transitions[{"q_decode_left", 'U'}] = Transition{"q_decode_left", '0', Move::Left};
    transitions[{"q_decode_left", 'V'}] = Transition{"q_decode_left", '1', Move::Left};
    transitions[{"q_decode_left", '0'}] = Transition{"q_decode_left", '0', Move::Left};
    transitions[{"q_decode_left", '1'}] = Transition{"q_decode_left", '1', Move::Left};
    transitions[{"q_decode_left", '_'}] = Transition{"q_accept", '_', Move::Stay};

    return TuringMachine(
        {"q_encode_right", "q_decode_left", "q_accept"},
        {'0', '1'},
        {'0', '1', 'U', 'V', '_'},
        '_',
        transitions,
        "q_encode_right",
        {"q_accept"},
        {},
        step_limit);
}

TuringMachine make_busy_beaver_3_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;
    transitions[{"A", '0'}] = Transition{"B", '1', Move::Right};
    transitions[{"A", '1'}] = Transition{"HALT", '1', Move::Stay};
    transitions[{"B", '0'}] = Transition{"C", '0', Move::Right};
    transitions[{"B", '1'}] = Transition{"B", '1', Move::Right};
    transitions[{"C", '0'}] = Transition{"C", '1', Move::Left};
    transitions[{"C", '1'}] = Transition{"A", '1', Move::Left};

    return TuringMachine(
        {"A", "B", "C", "HALT"},
        {'0', '1'},
        {'0', '1'},
        '0',
        transitions,
        "A",
        {"HALT"},
        {},
        step_limit);
}

TuringMachine make_busy_beaver_4_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;
    transitions[{"A", '0'}] = Transition{"B", '1', Move::Right};
    transitions[{"A", '1'}] = Transition{"B", '1', Move::Left};
    transitions[{"B", '0'}] = Transition{"A", '1', Move::Left};
    transitions[{"B", '1'}] = Transition{"C", '0', Move::Left};
    transitions[{"C", '0'}] = Transition{"HALT", '1', Move::Right};
    transitions[{"C", '1'}] = Transition{"D", '1', Move::Left};
    transitions[{"D", '0'}] = Transition{"D", '1', Move::Right};
    transitions[{"D", '1'}] = Transition{"A", '0', Move::Right};

    return TuringMachine(
        {"A", "B", "C", "D", "HALT"},
        {'0', '1'},
        {'0', '1'},
        '0',
        transitions,
        "A",
        {"HALT"},
        {},
        step_limit);
}

TuringMachine make_busy_beaver_5_machine(std::size_t step_limit) {
    TuringMachine::TransitionTable transitions;
    transitions[{"A", '0'}] = Transition{"B", '1', Move::Right};
    transitions[{"A", '1'}] = Transition{"C", '1', Move::Left};
    transitions[{"B", '0'}] = Transition{"C", '1', Move::Right};
    transitions[{"B", '1'}] = Transition{"B", '1', Move::Right};
    transitions[{"C", '0'}] = Transition{"D", '1', Move::Right};
    transitions[{"C", '1'}] = Transition{"E", '0', Move::Left};
    transitions[{"D", '0'}] = Transition{"A", '1', Move::Left};
    transitions[{"D", '1'}] = Transition{"D", '1', Move::Left};
    transitions[{"E", '0'}] = Transition{"HALT", '1', Move::Right};
    transitions[{"E", '1'}] = Transition{"A", '0', Move::Left};

    return TuringMachine(
        {"A", "B", "C", "D", "E", "HALT"},
        {'0', '1'},
        {'0', '1'},
        '0',
        transitions,
        "A",
        {"HALT"},
        {},
        step_limit);
}

std::vector<std::string> available_machine_names() {
    return {
        "anbn_recognizer",
        "binary_addition",
        "binary_exponentiation",
        "binary_increment",
        "binary_multiplication",
        "bounded_halting_checker",
        "busy_beaver_3",
        "busy_beaver_4",
        "busy_beaver_5",
        "copy_language_checker",
        "duplicated_separated_patterns",
        "dyck_parentheses",
        "head_repositioning_stress",
        "marker_memory_simulation",
        "multiple_track_encoding_simulation",
        "palindrome_checker",
        "sorting_tm",
        "unary_exponentiation",
        "unary_multiplication",
        "unary_increment",
    };
}

TuringMachine build_machine(const std::string& name) {
    if (name == "unary_increment") {
        return make_unary_increment_machine();
    }
    if (name == "binary_increment") {
        return make_binary_increment_machine();
    }
    if (name == "binary_addition") {
        return make_binary_addition_machine();
    }
    if (name == "binary_multiplication") {
        return make_binary_multiplication_machine();
    }
    if (name == "binary_exponentiation") {
        return make_binary_exponentiation_machine();
    }
    if (name == "palindrome_checker") {
        return make_palindrome_checker_machine();
    }
    if (name == "anbn_recognizer") {
        return make_anbn_recognizer_machine();
    }
    if (name == "copy_language_checker") {
        return make_copy_language_checker_machine();
    }
    if (name == "duplicated_separated_patterns") {
        return make_duplicated_separated_patterns_machine();
    }
    if (name == "unary_multiplication") {
        return make_unary_multiplication_machine();
    }
    if (name == "unary_exponentiation") {
        return make_unary_exponentiation_machine();
    }
    if (name == "sorting_tm") {
        return make_sorting_tm_machine();
    }
    if (name == "dyck_parentheses") {
        return make_dyck_parentheses_machine();
    }
    if (name == "bounded_halting_checker") {
        return make_bounded_halting_checker_machine();
    }
    if (name == "head_repositioning_stress") {
        return make_head_repositioning_stress_machine();
    }
    if (name == "marker_memory_simulation") {
        return make_marker_memory_simulation_machine();
    }
    if (name == "multiple_track_encoding_simulation") {
        return make_multiple_track_encoding_simulation_machine();
    }
    if (name == "busy_beaver_3") {
        return make_busy_beaver_3_machine();
    }
    if (name == "busy_beaver_4") {
        return make_busy_beaver_4_machine();
    }
    if (name == "busy_beaver_5") {
        return make_busy_beaver_5_machine();
    }

    throw std::invalid_argument("Unknown machine: " + name);
}

}  // namespace tmsim
