# Round Robin CPU Scheduler

![Python](https://img.shields.io/badge/python-3.9+-blue) ![Status](https://img.shields.io/badge/status-complete-brightgreen)

A command-line simulation of the **Round Robin (RR)** CPU scheduling algorithm, written in Python. Each process runs in its own thread and is only allowed to use the CPU when the scheduler grants it a time slice. Built for the CST1500 Python group project (CPU scheduling algorithms).

**Author:** Thomas Browne ([RevyHub](https://github.com/RevyHub))

## Status

| Feature                               | Status    |
| ------------------------------------- | --------- |
| Round Robin algorithm                 | Completed |
| User input (arrival times + quantum)  | Completed |
| Coursework test data + expected check | Completed |
| One thread per process                | Completed |

## Features

- **Round Robin scheduling** with a user-defined time quantum
- **Arrival times** supported, including idle CPU gaps when nothing is ready
- **One thread per process** - the scheduler hands out the CPU one slice at a time, so output is identical on every run
- **Input validation** - bad input (letters, zero, negatives) is rejected and the question is asked again
- **Results table** showing Process, Arrival, Burst, Completion, Turnaround and Waiting time, with the averages as the last row
- **Execution order and timeline** (a text Gantt chart) printed under the table
- **Built-in coursework test** - menu option 1 runs the brief's data and prints an Expected vs Actual table with PASS/FAIL for every value

## Requirements

- Python 3.9+
- No external libraries (only `threading` and `collections` from the standard library)

## Usage

```
python round_robin.py
```

```
[Round Robin CPU Scheduler]
1 | Run coursework test data (P1-P4, quantum 2)
2 | Enter my own processes
3 | Exit
```

**Option 1** runs the coursework test data: four processes with burst times 5, 3, 7 and 2, all arriving at time 0, with a time quantum of 2.

**Option 2** asks for the number of processes, then the arrival time and burst time for each one, then the time quantum.

## Example Output

Option 1 (coursework data):

```
ROUND ROBIN RESULTS
----------------------------------------------------------------
Process   Arrival   Burst     Completion  Turnaround  Waiting
----------------------------------------------------------------
P1        0         5         14          14          9
P2        0         3         11          11          8
P3        0         7         17          17          10
P4        0         2         8           8           6
----------------------------------------------------------------
Average                                   12.5        8.25
----------------------------------------------------------------

Execution Order:
P1 -> P2 -> P3 -> P4 -> P1 -> P2 -> P3 -> P1 -> P3 -> P3

Timeline:
0 [P1] 2 [P2] 4 [P3] 6 [P4] 8 [P1] 10 [P2] 11 [P3] 13 [P1] 14 [P3] 16 [P3] 17
```

Expected results for the coursework data:

| Process | Burst | Completion | Turnaround | Waiting |
| ------- | ----- | ---------- | ---------- | ------- |
| P1      | 5     | 14         | 14         | 9       |
| P2      | 3     | 11         | 11         | 8       |
| P3      | 7     | 17         | 17         | 10      |
| P4      | 2     | 8          | 8          | 6       |

Average Waiting Time = **8.25** | Average Turnaround Time = **12.5**

## How It Works

Round Robin gives every process the CPU for a fixed slice of time (the time quantum). If a process still needs more time when its slice ends, it goes to the back of the ready queue and the next process runs. This repeats until every process has finished.

```
Turnaround Time = Completion Time - Arrival Time
Waiting Time    = Turnaround Time - Burst Time
```

If a new process arrives while another is running, it joins the queue **before** the pre-empted process goes back in (the standard Round Robin rule).

### Threads

Every process is represented by its own thread, which waits on an event until the scheduler (main thread) grants it the CPU:

1. The scheduler takes the process at the front of the queue and tells its thread how long its slice is.
2. The thread "runs" for that slice, records it in a shared execution log (protected by a lock), and signals that it is done.
3. The scheduler waits for that signal before moving on, so only one process thread runs at a time.
4. When the simulation ends, all threads are told to exit and are joined.

## Project Structure

```
round_robin/
  round_robin.py    # the whole program, split into 9 commented blocks
  README.md
```

Blocks inside `round_robin.py`:

| Block | Contents                                                |
| ----- | ------------------------------------------------------- |
| 1     | Imports                                                 |
| 2     | Constants (coursework data and expected results)        |
| 3     | `Process` class                                         |
| 4     | Input functions with `try/except` validation            |
| 5     | Thread functions (one thread per process)               |
| 6     | Round Robin algorithm                                   |
| 7     | Statistics (turnaround, waiting, averages)              |
| 8     | Output (results table, timeline, expected-results check)|
| 9     | Menu and `main()`                                       |

## Notes

This project was written as part of university coursework (CST1500). If you are on the same module, please write your own version - copying it may be treated as academic misconduct.
