cmake_minimum_required(VERSION 3.10)
project(headlamp_leveling LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(BIN_DIR ${CMAKE_SOURCE_DIR}/bin)

add_library(leveling_lib STATIC
    src/pid_controller.cpp
)
target_include_directories(leveling_lib PUBLIC ${CMAKE_SOURCE_DIR}/src)

add_executable(leveling_sim src/main.cpp)
target_link_libraries(leveling_sim PRIVATE leveling_lib)
set_target_properties(leveling_sim PROPERTIES RUNTIME_OUTPUT_DIRECTORY ${BIN_DIR})

add_executable(test_leveling tests/test_leveling.cpp)
target_link_libraries(test_leveling PRIVATE leveling_lib)
set_target_properties(test_leveling PROPERTIES RUNTIME_OUTPUT_DIRECTORY ${BIN_DIR})
