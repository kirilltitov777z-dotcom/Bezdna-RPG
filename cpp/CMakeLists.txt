cmake_minimum_required(VERSION 3.16)
project(ParkourRunnerRPG LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(MSVC)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()

include(FetchContent)
set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(BUILD_GAMES OFF CACHE BOOL "" FORCE)
set(RAYLIB_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)

FetchContent_Declare(raylib
    GIT_REPOSITORY https://github.com/raysan5/raylib.git
    GIT_TAG 5.0
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(raylib)

add_executable(ParkourRunner main.cpp)
target_link_libraries(ParkourRunner PRIVATE raylib)

if(MSVC)
    target_compile_options(ParkourRunner PRIVATE /W3 /EHsc)
else()
    target_compile_options(ParkourRunner PRIVATE -Wall)
endif()
