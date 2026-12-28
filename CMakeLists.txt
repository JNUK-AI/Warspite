cmake_minimum_required(VERSION 3.20)
project(Warspite LANGUAGES CXX)
add_executable(warspite src/compiler/main.cpp)
target_compile_features(warspite PRIVATE cxx_std_23)
set_target_properties(warspite PROPERTIES CXX_EXTENSIONS OFF)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  target_compile_options(warspite PRIVATE -Wall -Wextra -Wpedantic)
endif()

option(WARSPITE_SANITISE "Enable address and undefined behaviour checks" OFF)
if(WARSPITE_SANITISE)
  target_compile_options(warspite PRIVATE -stdlib=libc++ -fsanitize=address,undefined,unsigned-integer-overflow -fno-sanitize-recover=all -fno-omit-frame-pointer)
  target_link_options(warspite PRIVATE -stdlib=libc++ -fsanitize=address,undefined,unsigned-integer-overflow)
endif()

# SPEC sections 5, 7.2 and 8. Run the actual compiler from this build.
enable_testing()
add_test(NAME cart_module COMMAND warspite "${CMAKE_CURRENT_SOURCE_DIR}/examples/cart.ws")
set_tests_properties(cart_module PROPERTIES TIMEOUT 10 PASS_REGULAR_EXPRESSION "as shipping" LABELS "compiler")

set(WARSPITE_VANGUARD_DIR "${CMAKE_CURRENT_SOURCE_DIR}/tools/vanguard" CACHE PATH "Path to Vanguard checkout")
if(EXISTS "${WARSPITE_VANGUARD_DIR}/cmake/VanguardGates.cmake")
  find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
  include("${WARSPITE_VANGUARD_DIR}/cmake/VanguardGates.cmake")
  vanguard_register_gates(
    VANGUARD_DIR "${WARSPITE_VANGUARD_DIR}"
    CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/vanguard.toml"
    ENABLE_DAG
    ENABLE_TEST_MATRIX
    ENABLE_CODE_STANDARDS
  )
endif()

# WS-04, WS-001 sections 67 and 68. Keep the reference bootstrap independent.
set(WARSPITE_WSBC_DIR "" CACHE PATH "Path to the VictoriOS wsbc library")
if(WARSPITE_WSBC_DIR)
  if(WARSPITE_SANITISE)
    message(FATAL_ERROR "Use a separate build for WSBC integration and bootstrap instrumentation")
  endif()
  set(VICTORIOS_LIBS_BUILD_TESTS OFF)
  add_subdirectory("${WARSPITE_WSBC_DIR}" wsbc)
  target_link_libraries(warspite PRIVATE wsbc)
  target_compile_definitions(warspite PRIVATE WARSPITE_EXTERNAL_WSBC=1)
  find_program(WARSPITE_NODE node REQUIRED)
  add_test(NAME wsbc_parity COMMAND "${WARSPITE_NODE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/verification/wsbc/replay.mjs"
    "$<TARGET_FILE:warspite>" "$<TARGET_FILE:wsbc-run>")
  set_tests_properties(wsbc_parity PROPERTIES TIMEOUT 120 LABELS "integration")
endif()
