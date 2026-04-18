#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <optional>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include "machines.h"

namespace {

struct StudyCase {
    std::string input_tape;
    int input_size;
    bool expected_accept;
    std::optional<std::string> expected_output;
    std::string case_tag;
};

struct StudyRow {
    std::string experiment;
    int trial;
    std::string case_tag;
    int input_size;
    std::string input_tape;
    bool accepted;
    bool rejected;
    std::string halt_reason;
    std::size_t steps;
    std::size_t symbols_written;
    std::size_t non_blank_cells;
    long long max_head_distance;
    double elapsed_ms;
    std::string final_state;
    long long head_position;
    std::string final_tape;
    bool expected_match;
};

std::string json_escape(const std::string& text) {
    std::string out;
    out.reserve(text.size());

    for (const char ch : text) {
        switch (ch) {
            case '\\':
                out += "\\\\";
                break;
            case '"':
                out += "\\\"";
                break;
            case '\n':
                out += "\\n";
                break;
            case '\r':
                out += "\\r";
                break;
            case '\t':
                out += "\\t";
                break;
            default:
                out.push_back(ch);
                break;
        }
    }

    return out;
}

std::string csv_escape(const std::string& text) {
    bool must_quote = false;
    std::string escaped;
    escaped.reserve(text.size());

    for (const char ch : text) {
        if (ch == '"') {
            escaped += "\"\"";
            must_quote = true;
        } else {
            escaped.push_back(ch);
            if (ch == ',' || ch == '\n' || ch == '\r') {
                must_quote = true;
            }
        }
    }

    if (must_quote) {
        return '"' + escaped + '"';
    }

    return escaped;
}

std::string to_binary(std::uint64_t value, int min_width = 0) {
    std::string out;

    if (value == 0) {
        out = "0";
    } else {
        while (value > 0) {
            out.push_back((value & 1ULL) ? '1' : '0');
            value >>= 1ULL;
        }
        std::reverse(out.begin(), out.end());
    }

    const int pad = min_width - static_cast<int>(out.size());
    if (pad > 0) {
        out = std::string(static_cast<std::size_t>(pad), '0') + out;
    }

    return out;
}

std::string to_lsb_bits(std::uint64_t value) {
    std::string bits = to_binary(value, 0);
    std::reverse(bits.begin(), bits.end());
    return bits;
}

int pow_int(int base, int exponent) {
    int out = 1;
    for (int i = 0; i < exponent; ++i) {
        out *= base;
    }
    return out;
}

std::uint64_t pow_u64(std::uint64_t base, std::uint64_t exponent) {
    std::uint64_t out = 1ULL;
    for (std::uint64_t i = 0ULL; i < exponent; ++i) {
        out *= base;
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

std::string make_palindrome(int length, std::mt19937& rng) {
    std::uniform_int_distribution<int> bit(0, 1);

    std::string left;
    left.reserve(static_cast<std::size_t>(length / 2));
    for (int i = 0; i < length / 2; ++i) {
        left.push_back(bit(rng) == 0 ? 'a' : 'b');
    }

    const std::string middle = (length % 2 == 0) ? "" : std::string(1, bit(rng) == 0 ? 'a' : 'b');
    std::string reversed_left = left;
    std::reverse(reversed_left.begin(), reversed_left.end());

    return left + middle + reversed_left;
}

std::string perturb_non_palindrome(const std::string& text) {
    if (text.empty()) {
        return "a";
    }

    if (text.size() == 1) {
        return (text[0] == 'a') ? "b" : "a";
    }

    std::string out = text;
    out.back() = (out.back() == 'a') ? 'b' : 'a';
    return out;
}

std::vector<StudyCase> unary_cases() {
    std::vector<StudyCase> out;
    out.reserve(120);

    for (int size = 1; size <= 120; ++size) {
        const std::string input(size, '1');
        const std::string expected(size + 1, '1');
        out.push_back(StudyCase{input, size, true, expected, "n=" + std::to_string(size)});
    }

    return out;
}

std::vector<StudyCase> binary_cases() {
    std::vector<StudyCase> out;
    out.reserve(320);

    std::mt19937 rng(2026);

    for (int bits = 4; bits <= 32; bits += 2) {
        const std::uint64_t max_value = (1ULL << bits) - 1ULL;
        std::uniform_int_distribution<std::uint64_t> dist(0ULL, max_value);

        for (int sample = 0; sample < 20; ++sample) {
            const std::uint64_t value = dist(rng);
            const std::string input = to_binary(value, bits);

            std::string expected = to_binary(value + 1ULL, 0);
            if (static_cast<int>(expected.size()) < bits) {
                expected = std::string(static_cast<std::size_t>(bits - expected.size()), '0') + expected;
            }

            out.push_back(StudyCase{
                input,
                bits,
                true,
                expected,
                "bits=" + std::to_string(bits) + ";sample=" + std::to_string(sample),
            });
        }
    }

    return out;
}

std::vector<StudyCase> binary_addition_cases() {
    std::vector<StudyCase> out;
    out.reserve(163);

    out.push_back(StudyCase{"0#0", 1, true, std::string("0"), "edge:0+0"});
    out.push_back(StudyCase{"1#0", 1, true, std::string("1"), "edge:1+0"});
    out.push_back(StudyCase{"1#1", 1, true, std::string("01"), "edge:1+1"});

    std::mt19937 rng(2126);

    for (int bits = 2; bits <= 20; bits += 2) {
        const std::uint64_t max_value = (1ULL << bits) - 1ULL;
        std::uniform_int_distribution<std::uint64_t> dist(0ULL, max_value);

        for (int sample = 0; sample < 16; ++sample) {
            const std::uint64_t a = dist(rng);
            const std::uint64_t b = dist(rng);

            const std::string a_bits = to_lsb_bits(a);
            const std::string b_bits = to_lsb_bits(b);
            const std::string expected = to_lsb_bits(a + b);

            const std::string input = a_bits + "#" + b_bits;
            const int input_size = static_cast<int>(std::max(a_bits.size(), b_bits.size()));
            const std::string case_tag = "bits=" + std::to_string(bits) + ";sample=" + std::to_string(sample) +
                                         ";a=" + std::to_string(a) + ";b=" + std::to_string(b);

            out.push_back(StudyCase{input, input_size, true, expected, case_tag});
        }
    }

    return out;
}

std::vector<StudyCase> binary_multiplication_cases() {
    std::vector<StudyCase> out;
    out.reserve(93);

    out.push_back(StudyCase{"0#0", 1, true, std::string("0"), "edge:0*0"});
    out.push_back(StudyCase{"1#0", 1, true, std::string("0"), "edge:1*0"});
    out.push_back(StudyCase{"1#1", 1, true, std::string("1"), "edge:1*1"});

    std::mt19937 rng(6126);
    for (int bits = 2; bits <= 6; ++bits) {
        const std::uint64_t max_value = (1ULL << bits) - 1ULL;
        std::uniform_int_distribution<std::uint64_t> dist(0ULL, max_value);

        for (int sample = 0; sample < 18; ++sample) {
            const std::uint64_t a = dist(rng);
            const std::uint64_t b = dist(rng);

            const std::string a_bits = to_lsb_bits(a);
            const std::string b_bits = to_lsb_bits(b);
            const std::string expected = to_lsb_bits(a * b);

            const std::string input = a_bits + "#" + b_bits;
            const int input_size = static_cast<int>(std::max(a_bits.size(), b_bits.size()));
            const std::string tag = "bits=" + std::to_string(bits) + ";sample=" + std::to_string(sample) +
                                    ";a=" + std::to_string(a) + ";b=" + std::to_string(b);

            out.push_back(StudyCase{input, input_size, true, expected, tag});
        }
    }

    return out;
}

std::vector<StudyCase> binary_exponentiation_cases() {
    std::vector<StudyCase> out;
    out.reserve(700);

    out.push_back(StudyCase{"0#0", 1, true, std::string("1"), "edge:0^0"});
    out.push_back(StudyCase{"0#1", 1, true, std::string("0"), "edge:0^1"});
    out.push_back(StudyCase{"1#0", 1, true, std::string("1"), "edge:1^0"});
    out.push_back(StudyCase{"1111111#1001", 7, true, to_lsb_bits(pow_u64(127ULL, 9ULL)), "edge:127^9"});

    // Stratified benchmark sampling: full exponent sweep on even bases plus targeted odd-base probes.
    for (std::uint64_t base = 0ULL; base <= 127ULL; base += 2ULL) {
        for (std::uint64_t exponent = 0ULL; exponent <= 9ULL; ++exponent) {
            const std::uint64_t value = pow_u64(base, exponent);

            const std::string a_bits = to_lsb_bits(base);
            const std::string b_bits = to_lsb_bits(exponent);
            const std::string input = a_bits + "#" + b_bits;
            const std::string expected = to_lsb_bits(value);
            const int input_size = static_cast<int>(std::max(a_bits.size(), b_bits.size()));
            const std::string tag = "base=" + std::to_string(base) + ";exp=" + std::to_string(exponent) +
                                    ";class=in_range";

            out.push_back(StudyCase{input, input_size, true, expected, tag});
        }
    }

    for (std::uint64_t base : {1ULL, 31ULL, 63ULL, 95ULL, 127ULL}) {
        for (std::uint64_t exponent : {1ULL, 3ULL, 5ULL, 7ULL, 9ULL}) {
            const std::uint64_t value = pow_u64(base, exponent);

            const std::string a_bits = to_lsb_bits(base);
            const std::string b_bits = to_lsb_bits(exponent);
            const std::string input = a_bits + "#" + b_bits;
            const std::string expected = to_lsb_bits(value);
            const int input_size = static_cast<int>(std::max(a_bits.size(), b_bits.size()));
            const std::string tag = "base=" + std::to_string(base) + ";exp=" + std::to_string(exponent) +
                                    ";class=odd_probe";

            out.push_back(StudyCase{input, input_size, true, expected, tag});
        }
    }

    out.push_back(StudyCase{"00000001#1", 8, false, std::nullopt, "base=128;exp=1;class=out_of_range"});
    out.push_back(StudyCase{"1#0101", 4, false, std::nullopt, "base=1;exp=10;class=out_of_range"});
    return out;
}

std::vector<StudyCase> palindrome_cases() {
    std::vector<StudyCase> out;
    out.reserve(80);

    std::mt19937 rng(2026);

    for (int length = 1; length <= 40; ++length) {
        const std::string palindrome = make_palindrome(length, rng);
        const std::string non_palindrome = perturb_non_palindrome(palindrome);

        out.push_back(
            StudyCase{palindrome, length, true, std::nullopt, "len=" + std::to_string(length) + ";class=pal"});
        out.push_back(StudyCase{non_palindrome,
                                length,
                                false,
                                std::nullopt,
                                "len=" + std::to_string(length) + ";class=nonpal"});
    }

    return out;
}

std::vector<StudyCase> anbn_cases() {
    std::vector<StudyCase> out;
    out.reserve(161);

    out.push_back(StudyCase{"", 0, true, std::nullopt, "n=0;class=valid"});

    for (int n = 1; n <= 40; ++n) {
        const std::string valid = std::string(static_cast<std::size_t>(n), 'a') +
                                  std::string(static_cast<std::size_t>(n), 'b');
        const std::string count_mismatch = std::string(static_cast<std::size_t>(n), 'a') +
                                           std::string(static_cast<std::size_t>(n + 1), 'b');
        const std::string wrong_order = std::string(static_cast<std::size_t>(n), 'b') +
                                        std::string(static_cast<std::size_t>(n), 'a');
        const std::string trailing_a = valid + "a";

        out.push_back(StudyCase{valid, static_cast<int>(valid.size()), true, std::nullopt,
                                "n=" + std::to_string(n) + ";class=valid"});
        out.push_back(StudyCase{count_mismatch,
                                static_cast<int>(count_mismatch.size()),
                                false,
                                std::nullopt,
                                "n=" + std::to_string(n) + ";class=count_mismatch"});
        out.push_back(StudyCase{wrong_order,
                                static_cast<int>(wrong_order.size()),
                                false,
                                std::nullopt,
                                "n=" + std::to_string(n) + ";class=wrong_order"});
        out.push_back(StudyCase{trailing_a,
                                static_cast<int>(trailing_a.size()),
                                false,
                                std::nullopt,
                                "n=" + std::to_string(n) + ";class=trailing_a"});
    }

    return out;
}

std::vector<StudyCase> copy_language_cases() {
    std::vector<StudyCase> out;
    out.reserve(150);

    out.push_back(StudyCase{"#", 0, true, std::nullopt, "n=0;class=valid"});
    out.push_back(StudyCase{"", 0, false, std::nullopt, "n=0;class=missing_delimiter"});

    std::mt19937 rng(3026);
    std::uniform_int_distribution<int> bit(0, 1);

    for (int length = 1; length <= 24; ++length) {
        for (int sample = 0; sample < 2; ++sample) {
            std::string left;
            left.reserve(static_cast<std::size_t>(length));
            for (int i = 0; i < length; ++i) {
                left.push_back(bit(rng) == 0 ? 'a' : 'b');
            }

            std::string mismatch = left;
            mismatch.back() = (mismatch.back() == 'a') ? 'b' : 'a';

            out.push_back(
                StudyCase{left + "#" + left,
                          length,
                          true,
                          std::nullopt,
                          "n=" + std::to_string(length) + ";sample=" + std::to_string(sample) + ";class=valid"});
            out.push_back(
                StudyCase{left + "#" + mismatch,
                          length,
                          false,
                          std::nullopt,
                          "n=" + std::to_string(length) + ";sample=" + std::to_string(sample) + ";class=mismatch"});
            out.push_back(StudyCase{
                left + "#" + left + "a",
                length + 1,
                false,
                std::nullopt,
                "n=" + std::to_string(length) + ";sample=" + std::to_string(sample) + ";class=extra_suffix",
            });
        }
    }

    return out;
}

std::vector<StudyCase> duplicated_separated_patterns_cases() {
    std::vector<StudyCase> out;
    out.reserve(120);

    for (int n = 0; n <= 24; ++n) {
        const std::string valid = std::string(static_cast<std::size_t>(n), 'a') + "#" +
                                  std::string(static_cast<std::size_t>(n), 'b') + "#" +
                                  std::string(static_cast<std::size_t>(n), 'a');
        const std::string mid_mismatch = std::string(static_cast<std::size_t>(n), 'a') + "#" +
                                         std::string(static_cast<std::size_t>(n + 1), 'b') + "#" +
                                         std::string(static_cast<std::size_t>(n), 'a');
        const std::string tail_mismatch = std::string(static_cast<std::size_t>(n), 'a') + "#" +
                                          std::string(static_cast<std::size_t>(n), 'b') + "#" +
                                          std::string(static_cast<std::size_t>(n + 1), 'a');

        out.push_back(StudyCase{valid, static_cast<int>(valid.size()), true, std::nullopt,
                                "n=" + std::to_string(n) + ";class=valid"});
        out.push_back(StudyCase{mid_mismatch,
                                static_cast<int>(mid_mismatch.size()),
                                false,
                                std::nullopt,
                                "n=" + std::to_string(n) + ";class=mid_mismatch"});
        out.push_back(StudyCase{tail_mismatch,
                                static_cast<int>(tail_mismatch.size()),
                                false,
                                std::nullopt,
                                "n=" + std::to_string(n) + ";class=tail_mismatch"});

        if (n > 0) {
            const std::string wrong_order = std::string(static_cast<std::size_t>(n), 'b') + "#" +
                                            std::string(static_cast<std::size_t>(n), 'a') + "#" +
                                            std::string(static_cast<std::size_t>(n), 'b');
            out.push_back(StudyCase{wrong_order,
                                    static_cast<int>(wrong_order.size()),
                                    false,
                                    std::nullopt,
                                    "n=" + std::to_string(n) + ";class=wrong_order"});
        }
    }

    return out;
}

std::vector<StudyCase> unary_multiplication_cases() {
    std::vector<StudyCase> out;
    out.reserve(81);

    for (int left = 0; left <= 8; ++left) {
        for (int right = 0; right <= 8; ++right) {
            const std::string left_block(static_cast<std::size_t>(left), '1');
            const std::string right_block(static_cast<std::size_t>(right), '1');
            const std::string product(static_cast<std::size_t>(left * right), '1');
            const std::string input = left_block + "#" + right_block;
            const std::string expected = left_block + "#" + right_block + "|" + product;
            const std::string tag = "left=" + std::to_string(left) + ";right=" + std::to_string(right);

            out.push_back(StudyCase{input, std::max(left, right), true, expected, tag});
        }
    }

    return out;
}

std::vector<StudyCase> unary_exponentiation_cases() {
    std::vector<StudyCase> out;
    out.reserve(30);

    for (int base = 1; base <= 5; ++base) {
        for (int exponent = 0; exponent <= 4; ++exponent) {
            const std::string base_block(static_cast<std::size_t>(base), '1');
            const std::string exponent_block(static_cast<std::size_t>(exponent), '1');
            const std::string result_block(static_cast<std::size_t>(pow_int(base, exponent)), '1');
            const std::string input = base_block + "#" + exponent_block;
            const std::string expected = base_block + "#" + exponent_block + "|" + result_block;
            const std::string tag = "base=" + std::to_string(base) + ";exp=" + std::to_string(exponent) +
                                    ";class=in_range";

            out.push_back(StudyCase{input, std::max(base, exponent), true, expected, tag});
        }
    }

    out.push_back(StudyCase{"111111#1", 6, false, std::nullopt, "base=6;exp=1;class=out_of_range"});
    out.push_back(StudyCase{"11#11111", 5, false, std::nullopt, "base=2;exp=5;class=out_of_range"});

    return out;
}

std::vector<StudyCase> sorting_tm_cases() {
    std::vector<StudyCase> out;
    out.reserve(160);

    out.push_back(StudyCase{"", 0, true, std::string(""), "len=0;class=in_range"});
    out.push_back(StudyCase{"10", 2, true, std::string("01"), "len=2;class=in_range"});
    out.push_back(StudyCase{"1010", 4, true, std::string("0011"), "len=4;class=in_range"});
    out.push_back(StudyCase{"11001011100101", 14, true, std::string("00000011111111"), "len=14;class=boundary"});

    std::mt19937 rng(7026);
    std::uniform_int_distribution<int> bit(0, 1);

    for (int length = 1; length <= 14; ++length) {
        for (int sample = 0; sample < 10; ++sample) {
            std::string bits;
            bits.reserve(static_cast<std::size_t>(length));
            for (int i = 0; i < length; ++i) {
                bits.push_back(bit(rng) == 0 ? '0' : '1');
            }

            const std::string expected = sorted_binary_string(bits);
            out.push_back(StudyCase{
                bits,
                length,
                true,
                expected,
                "len=" + std::to_string(length) + ";sample=" + std::to_string(sample) + ";class=in_range",
            });
        }
    }

    out.push_back(StudyCase{"101001011010101", 15, false, std::nullopt, "len=15;class=out_of_range"});
    return out;
}

std::vector<StudyCase> dyck_parentheses_cases() {
    std::vector<StudyCase> out;
    out.reserve(100);

    out.push_back(StudyCase{"", 0, true, std::nullopt, "pairs=0;class=valid"});
    out.push_back(StudyCase{")(", 2, false, std::nullopt, "pairs=1;class=prefix_invalid"});

    for (int pairs = 1; pairs <= 24; ++pairs) {
        const std::string nested = std::string(static_cast<std::size_t>(pairs), '(') +
                                   std::string(static_cast<std::size_t>(pairs), ')');
        const std::string missing_close = std::string(static_cast<std::size_t>(pairs), '(') +
                                          std::string(static_cast<std::size_t>(pairs - 1), ')');
        const std::string early_close = ")" + std::string(static_cast<std::size_t>(pairs), '(') +
                                        std::string(static_cast<std::size_t>(pairs - 1), ')');

        std::string alternating_expanded;
        alternating_expanded.reserve(static_cast<std::size_t>(pairs * 2));
        for (int i = 0; i < pairs; ++i) {
            alternating_expanded += "()";
        }

        out.push_back(
            StudyCase{nested, static_cast<int>(nested.size()), true, std::nullopt,
                      "pairs=" + std::to_string(pairs) + ";class=nested_valid"});
        out.push_back(StudyCase{alternating_expanded,
                                static_cast<int>(alternating_expanded.size()),
                                true,
                                std::nullopt,
                                "pairs=" + std::to_string(pairs) + ";class=alternating_valid"});
        out.push_back(StudyCase{missing_close,
                                static_cast<int>(missing_close.size()),
                                false,
                                std::nullopt,
                                "pairs=" + std::to_string(pairs) + ";class=missing_close"});
        out.push_back(StudyCase{early_close,
                                static_cast<int>(early_close.size()),
                                false,
                                std::nullopt,
                                "pairs=" + std::to_string(pairs) + ";class=early_close"});
    }

    return out;
}

std::vector<StudyCase> bounded_halting_cases() {
    std::vector<StudyCase> out;
    out.reserve(130);

    for (int steps_needed = 0; steps_needed <= 40; ++steps_needed) {
        for (int bound : {steps_needed, std::max(0, steps_needed - 1), steps_needed + 3}) {
            const std::string input = std::string(static_cast<std::size_t>(steps_needed), '1') + "#" +
                                      std::string(static_cast<std::size_t>(bound), '1');
            const bool accepted = steps_needed <= bound;
            const std::string tag = "t=" + std::to_string(steps_needed) + ";k=" + std::to_string(bound);

            out.push_back(StudyCase{input, std::max(steps_needed, bound), accepted, std::nullopt, tag});
        }
    }

    return out;
}

std::vector<StudyCase> head_repositioning_stress_cases() {
    std::vector<StudyCase> out;
    out.reserve(25);

    for (int size = 4; size <= 100; size += 4) {
        const std::string input(static_cast<std::size_t>(size), '1');
        const std::string expected(static_cast<std::size_t>(size), 'X');
        out.push_back(StudyCase{input, size, true, expected, "n=" + std::to_string(size)});
    }

    return out;
}

std::vector<StudyCase> marker_memory_simulation_cases() {
    std::vector<StudyCase> out;
    out.reserve(40);

    std::mt19937 rng(4026);
    std::uniform_int_distribution<int> bit(0, 1);

    for (int length = 1; length <= 40; ++length) {
        std::string sample;
        sample.reserve(static_cast<std::size_t>(length));
        for (int i = 0; i < length; ++i) {
            sample.push_back(bit(rng) == 0 ? 'a' : 'b');
        }
        out.push_back(StudyCase{sample, length, true, sample, "len=" + std::to_string(length)});
    }

    return out;
}

std::vector<StudyCase> multiple_track_encoding_simulation_cases() {
    std::vector<StudyCase> out;
    out.reserve(40);

    std::mt19937 rng(5026);
    std::uniform_int_distribution<int> bit(0, 1);

    for (int length = 4; length <= 82; length += 2) {
        std::string sample;
        sample.reserve(static_cast<std::size_t>(length));
        for (int i = 0; i < length; ++i) {
            sample.push_back(bit(rng) == 0 ? '0' : '1');
        }
        out.push_back(StudyCase{sample, length, true, sample, "len=" + std::to_string(length)});
    }

    return out;
}

std::vector<StudyCase> busy_beaver_cases() {
    return {StudyCase{"", 0, true, std::string("111111"), "blank"}};
}

std::vector<StudyCase> busy_beaver_4_cases() {
    return {StudyCase{"", 0, true, std::nullopt, "blank"}};
}

std::vector<StudyCase> busy_beaver_5_cases() {
    return {StudyCase{"", 0, false, std::nullopt, "blank;bounded_probe"}};
}

void append_experiment_rows(
    const std::string& experiment,
    const std::vector<StudyCase>& cases,
    std::vector<StudyRow>* rows) {
    tmsim::TuringMachine machine = tmsim::build_machine(experiment);
    int trial = 1;

    for (const StudyCase& c : cases) {
        const tmsim::RunResult result = machine.run(c.input_tape);

        bool expected_match = (result.accepted == c.expected_accept);
        if (c.expected_output.has_value() && result.tape_output != c.expected_output.value()) {
            expected_match = false;
        }

        rows->push_back(StudyRow{
            experiment,
            trial,
            c.case_tag,
            c.input_size,
            c.input_tape,
            result.accepted,
            result.rejected,
            result.halt_reason,
            result.steps,
            result.symbols_written,
            result.non_blank_cells,
            result.max_head_distance,
            result.elapsed_ms,
            result.final_state,
            result.head_position,
            result.tape_output,
            expected_match,
        });

        ++trial;
    }
}

void write_study_csv(const std::filesystem::path& output_path, const std::vector<StudyRow>& rows) {
    const std::filesystem::path parent = output_path.parent_path();
    if (!parent.empty()) {
        std::filesystem::create_directories(parent);
    }

    std::ofstream file(output_path);
    if (!file) {
        throw std::runtime_error("Unable to open output CSV: " + output_path.string());
    }

    file << "experiment,trial,case_tag,input_size,input_tape,accepted,rejected,halt_reason,steps,symbols_written,"
            "non_blank_cells,max_head_distance,elapsed_ms,final_state,head_position,final_tape,expected_match\n";

    file << std::fixed << std::setprecision(6);

    for (const StudyRow& row : rows) {
        file << csv_escape(row.experiment) << ',' << row.trial << ',' << csv_escape(row.case_tag) << ','
             << row.input_size << ',' << csv_escape(row.input_tape) << ',' << (row.accepted ? "true" : "false") << ','
             << (row.rejected ? "true" : "false") << ',' << csv_escape(row.halt_reason) << ',' << row.steps << ','
             << row.symbols_written << ',' << row.non_blank_cells << ',' << row.max_head_distance << ',' << row.elapsed_ms
             << ',' << csv_escape(row.final_state) << ',' << row.head_position << ',' << csv_escape(row.final_tape) << ','
             << (row.expected_match ? "true" : "false") << '\n';
    }
}

void print_run_json(const std::string& machine_name, const std::string& input_tape, const tmsim::RunResult& result) {
    std::cout << '{';
    std::cout << "\"machine\":\"" << json_escape(machine_name) << "\",";
    std::cout << "\"input\":\"" << json_escape(input_tape) << "\",";
    std::cout << "\"accepted\":" << (result.accepted ? "true" : "false") << ',';
    std::cout << "\"rejected\":" << (result.rejected ? "true" : "false") << ',';
    std::cout << "\"halt_reason\":\"" << json_escape(result.halt_reason) << "\",";
    std::cout << "\"steps\":" << result.steps << ',';
    std::cout << "\"final_state\":\"" << json_escape(result.final_state) << "\",";
    std::cout << "\"head_position\":" << result.head_position << ',';
    std::cout << "\"final_tape\":\"" << json_escape(result.tape_output) << "\"";
    std::cout << "}\n";
}

void print_usage(const std::string& executable_name) {
    std::cerr << "Usage:\n";
    std::cerr << "  " << executable_name << " demo\n";
    std::cerr << "  " << executable_name << " run <machine> <input> [step_limit]\n";
    std::cerr << "  " << executable_name << " study [output_csv]\n";
    std::cerr << "Machines: unary_increment, binary_increment, binary_addition, binary_multiplication, "
                 "binary_exponentiation, "
                 "palindrome_checker, anbn_recognizer, copy_language_checker, duplicated_separated_patterns, "
                 "unary_multiplication, unary_exponentiation, sorting_tm, dyck_parentheses, bounded_halting_checker, "
                 "head_repositioning_stress, marker_memory_simulation, multiple_track_encoding_simulation, "
                 "busy_beaver_3, busy_beaver_4, busy_beaver_5\n";
}

int run_study(const std::filesystem::path& output_path) {
    std::vector<StudyRow> rows;
    rows.reserve(3000);

    append_experiment_rows("unary_increment", unary_cases(), &rows);
    append_experiment_rows("binary_increment", binary_cases(), &rows);
    append_experiment_rows("binary_addition", binary_addition_cases(), &rows);
    append_experiment_rows("binary_multiplication", binary_multiplication_cases(), &rows);
    append_experiment_rows("binary_exponentiation", binary_exponentiation_cases(), &rows);
    append_experiment_rows("palindrome_checker", palindrome_cases(), &rows);
    append_experiment_rows("anbn_recognizer", anbn_cases(), &rows);
    append_experiment_rows("copy_language_checker", copy_language_cases(), &rows);
    append_experiment_rows("duplicated_separated_patterns", duplicated_separated_patterns_cases(), &rows);
    append_experiment_rows("unary_multiplication", unary_multiplication_cases(), &rows);
    append_experiment_rows("unary_exponentiation", unary_exponentiation_cases(), &rows);
    append_experiment_rows("sorting_tm", sorting_tm_cases(), &rows);
    append_experiment_rows("dyck_parentheses", dyck_parentheses_cases(), &rows);
    append_experiment_rows("bounded_halting_checker", bounded_halting_cases(), &rows);
    append_experiment_rows("head_repositioning_stress", head_repositioning_stress_cases(), &rows);
    append_experiment_rows("marker_memory_simulation", marker_memory_simulation_cases(), &rows);
    append_experiment_rows("multiple_track_encoding_simulation", multiple_track_encoding_simulation_cases(), &rows);
    append_experiment_rows("busy_beaver_3", busy_beaver_cases(), &rows);
    append_experiment_rows("busy_beaver_4", busy_beaver_4_cases(), &rows);
    append_experiment_rows("busy_beaver_5", busy_beaver_5_cases(), &rows);

    write_study_csv(output_path, rows);

    std::map<std::string, std::vector<const StudyRow*>> grouped;
    for (const StudyRow& row : rows) {
        grouped[row.experiment].push_back(&row);
    }

    std::cout << "[study-cpp] Wrote CSV: " << output_path.string() << "\n";
    std::cout << "[study-cpp] Trials: " << rows.size() << "\n";

    for (const auto& entry : grouped) {
        const std::string& experiment = entry.first;
        const std::vector<const StudyRow*>& experiment_rows = entry.second;

        double mean_steps = 0.0;
        int accepted = 0;
        int matched = 0;

        for (const StudyRow* row : experiment_rows) {
            mean_steps += static_cast<double>(row->steps);
            if (row->accepted) {
                ++accepted;
            }
            if (row->expected_match) {
                ++matched;
            }
        }

        mean_steps /= static_cast<double>(experiment_rows.size());

        std::cout << "[study-cpp] " << experiment << " | runs=" << experiment_rows.size()
                  << " | accept_rate=" << std::fixed << std::setprecision(2)
                  << (100.0 * accepted / static_cast<double>(experiment_rows.size())) << "%"
                  << " | match_rate=" << (100.0 * matched / static_cast<double>(experiment_rows.size())) << "%"
                  << " | mean_steps=" << mean_steps << "\n";
    }

    return 0;
}

int run_demo() {
    const std::vector<std::pair<std::string, std::string>> demo_cases = {
        {"unary_increment", "1111"},
        {"binary_increment", "0111"},
        {"binary_addition", "101#11"},
        {"binary_multiplication", "101#11"},
        {"binary_exponentiation", "101#11"},
        {"palindrome_checker", "ababa"},
        {"palindrome_checker", "abab"},
        {"anbn_recognizer", "aaabbb"},
        {"anbn_recognizer", "aabbb"},
        {"copy_language_checker", "abba#abba"},
        {"duplicated_separated_patterns", "aa#bb#aa"},
        {"unary_multiplication", "111#11"},
        {"unary_exponentiation", "11#111"},
        {"sorting_tm", "101001"},
        {"dyck_parentheses", "(()())"},
        {"bounded_halting_checker", "1111#11111"},
        {"head_repositioning_stress", "111111"},
        {"marker_memory_simulation", "abbaab"},
        {"multiple_track_encoding_simulation", "101101"},
        {"busy_beaver_3", ""},
        {"busy_beaver_4", ""},
    };

    for (const auto& item : demo_cases) {
        const tmsim::TuringMachine machine = tmsim::build_machine(item.first);
        const tmsim::RunResult result = machine.run(item.second);

        std::cout << "[demo] machine=" << item.first << " input='" << item.second << "'"
                  << " accepted=" << (result.accepted ? "true" : "false")
                  << " steps=" << result.steps << " final_tape='" << result.tape_output << "'\n";
    }

    return 0;
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        const std::string executable_name = (argc > 0) ? argv[0] : "tm_cli";

        if (argc == 1) {
            return run_demo();
        }

        const std::string command = argv[1];

        if (command == "demo") {
            return run_demo();
        }

        if (command == "run") {
            if (argc < 4) {
                print_usage(executable_name);
                return 1;
            }

            const std::string machine_name = argv[2];
            const std::string input_tape = argv[3];
            const std::size_t step_limit = (argc >= 5) ? static_cast<std::size_t>(std::stoull(argv[4])) : 0U;

            const tmsim::TuringMachine machine = tmsim::build_machine(machine_name);
            const tmsim::RunResult result = machine.run(input_tape, step_limit);
            print_run_json(machine_name, input_tape, result);
            return 0;
        }

        if (command == "study") {
            const std::filesystem::path output_path =
                (argc >= 3) ? std::filesystem::path(argv[2]) : std::filesystem::path("study_results_cpp.csv");
            return run_study(output_path);
        }

        print_usage(executable_name);
        return 1;
    } catch (const std::exception& ex) {
        std::cerr << "[error] " << ex.what() << "\n";
        return 2;
    }
}
