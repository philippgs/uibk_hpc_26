# 703309 PS High-Performance Computing

This repository contains material required to complete exercises for the
High-Performance Computing lab, including assignment sheets and any associated
materials. Note that some of this material is based on previous years.

## Topics

Generally, topics discussed here include

- distributed memory parallelization using MPI
- parallel programming concepts
- performance-oriented programming
- proper experiment orchestration and benchmarking
- parallel programming tools

## Schedule

This schedule gives you an overview of the topics we will discuss on each date.
It will be updated continuously throughout the semester. Note that exercises
associated with a given date are to be discussed on that day.

| Date       | Assignment | Topics                                                      |
| ---------- | ---------- | ----------------------------------------------------------- |
| 2026-10-07 | -          | Administrative matters, introduction to LCC3                |
| 2026-10-14 | [1](01)    | SLURM Job Submission, basic cluster setup and measurements  |
| 2026-10-21 | [2](02)    | Basic parallelization with MPI                              |
| 2026-10-28 | [3](03)    | Functional debugging                                        |
| 2026-11-04 | [4](04)    | 2D heat stencil & non-blocking communication                |
| 2026-11-11 | [5](05)    | N-body                                                      |
| 2026-11-18 | [6](06)    | N-body: Parallelization & load imbalance                    |
| 2026-12-02 | [7](07)    | N-body: One-sided communication                             |
| 2026-12-09 | [8](08)    | Energy in HPC                                               |
| 2027-01-13 | [9](09)    | Vectorization                                               |

## Handing in and Presenting Solutions

Note that no material needs to be handed in, but all the material required by the given tasks (e.g. code, figures,
etc...) must be available during your presentation. Your experiments should be reproducible and comparable to your own
measurements using the solution materials that you hand in.

**Please run any benchmarks or heavy CPU loads only on the compute nodes, not on the login node.**
If you want to do some interactive experimentation, use an *interactive job*. Make 
sure to stop any interactive jobs once you are done.

### Coding Guidelines

All programming exercises are conducted in C or C++.

Your code should always compile without warnings, when passing the flags 
`-Wall -Wextra -Werror -std=gnu11`. Error handling is your discretion, but 
wherever you do or do not include error handling you need to be able to justify 
it.

Make sure your code is properly formatted using either your IDE/Text editor of
choice, or by using a tool such as `clang-format`. You can find an example
[.clang-format](../.clang-format) file in this repository. **Failure to
consistently format code may result in lower scores.**

Try to write _self-documenting code_ by choosing descriptive variable and
function names. While you may want to add comments to certain sections of your
code, try to avoid trivial comments such as `fopen(...); // open file`. The best
source code comments are the ones you do NOT need to write. **All names and
comments should be written in English**.

Finally, all code must be easily compileable, e.g. by using `make`, `cmake`,
or at the very least a sample command line somewhere.
