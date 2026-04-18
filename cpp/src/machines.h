#ifndef MACHINES_H
#define MACHINES_H

#include <string>
#include <vector>

#include "turing_machine.h"

namespace tmsim {

TuringMachine make_unary_increment_machine(std::size_t step_limit = 200000);
TuringMachine make_binary_increment_machine(std::size_t step_limit = 200000);
TuringMachine make_binary_addition_machine(std::size_t step_limit = 2000000);
TuringMachine make_binary_multiplication_machine(std::size_t step_limit = 5000000);
TuringMachine make_binary_exponentiation_machine(std::size_t step_limit = 6000000);
TuringMachine make_palindrome_checker_machine(std::size_t step_limit = 800000);
TuringMachine make_anbn_recognizer_machine(std::size_t step_limit = 800000);
TuringMachine make_copy_language_checker_machine(std::size_t step_limit = 2000000);
TuringMachine make_duplicated_separated_patterns_machine(std::size_t step_limit = 2000000);
TuringMachine make_unary_multiplication_machine(std::size_t step_limit = 4000000);
TuringMachine make_unary_exponentiation_machine(std::size_t step_limit = 5000000);
TuringMachine make_sorting_tm_machine(std::size_t step_limit = 4000000);
TuringMachine make_dyck_parentheses_machine(std::size_t step_limit = 2000000);
TuringMachine make_bounded_halting_checker_machine(std::size_t step_limit = 1000000);
TuringMachine make_head_repositioning_stress_machine(std::size_t step_limit = 2000000);
TuringMachine make_marker_memory_simulation_machine(std::size_t step_limit = 500000);
TuringMachine make_multiple_track_encoding_simulation_machine(std::size_t step_limit = 500000);
TuringMachine make_busy_beaver_3_machine(std::size_t step_limit = 200000);
TuringMachine make_busy_beaver_4_machine(std::size_t step_limit = 500000);
TuringMachine make_busy_beaver_5_machine(std::size_t step_limit = 50000);

std::vector<std::string> available_machine_names();
TuringMachine build_machine(const std::string& name);

}  // namespace tmsim

#endif
