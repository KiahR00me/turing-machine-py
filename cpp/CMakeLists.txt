cmake_minimum_required(VERSION 3.16)

project(turing_machine_cpp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(
    tm_cli
    src/main.cpp
    src/turing_machine.cpp
    src/machines.cpp
)

target_include_directories(tm_cli PRIVATE src)

if(MSVC)
    target_compile_options(tm_cli PRIVATE /W4)
else()
    target_compile_options(tm_cli PRIVATE -Wall -Wextra -Wpedantic)
endif()

if(WIN32 AND MINGW)
    get_filename_component(MINGW_COMPILER_DIR "${CMAKE_CXX_COMPILER}" DIRECTORY)
    set(MINGW_RUNTIME_DLLS
        libstdc++-6.dll
        libgcc_s_seh-1.dll
        libwinpthread-1.dll
        libssp-0.dll
        libgomp-1.dll
    )

    foreach(MINGW_DLL IN LISTS MINGW_RUNTIME_DLLS)
        if(EXISTS "${MINGW_COMPILER_DIR}/${MINGW_DLL}")
            add_custom_command(
                TARGET tm_cli
                POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "${MINGW_COMPILER_DIR}/${MINGW_DLL}"
                    "$<TARGET_FILE_DIR:tm_cli>/${MINGW_DLL}"
                VERBATIM
            )
        endif()
    endforeach()
endif()
