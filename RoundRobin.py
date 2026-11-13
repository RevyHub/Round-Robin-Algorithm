"""
CST1500 Coursework Two - CPU Scheduling Algorithm: Round Robin (RR)
Group members: Thomas Browne (M01094165)
Written by: Thomas Browne
References:
- GeeksforGeeks (2018)
- Nylas (2023)
- Wiechman (2025)
---------------------
HOW THE PROGRAM WORKS:
---------------------
Round Robin gives every process the CPU for a fixed slice of time (the time
quantum)
If the process still needs more time when its slice ends, it is put at the back of the ready queue and the next process gets the CPU
This repeats until every process has finished
---------------------
HOW THREADS ARE USED:
---------------------
Every process is represented by its own thread
A process thread does nothing until the scheduler (main thread) grants it the CPU
The scheduler then waits until that thread reports that its slice has finished
Because only one process thread is ever allowed to run at a time, the output is always the same and matches the textbook Round Robin result
A lock protects the shared execution log so it is thread safe
-----------------------
PROGRAM LAYOUT (BLOCKS):
-----------------------
BLOCK 1 - Imports
BLOCK 2 - Constants (coursework test data and expected results)
BLOCK 3 - Process class
BLOCK 4 - Input functions (with try/except validation blocks)
BLOCK 5 - Thread functions (one thread per process)
BLOCK 6 - Round Robin scheduling algorithm
BLOCK 7 - Statistics calculation
BLOCK 8 - Output functions (results table, timeline, expected results check)
BLOCK 9 - Menu and main
"""
# BLOCK 1 - IMPORTS, we use threading and collections
import threading
from collections import deque

# BLOCK 2 - CONSTANTS - our constant data
# Test data given in the coursework brief for Round Robin
# All arrival times are 0 and the time quantum is 2
COURSEWORK_BURST_TIMES = [5, 3, 7, 2]
COURSEWORK_ARRIVAL_TIME = 0
COURSEWORK_QUANTUM = 2
# Expected results for the coursework test data (worked out by hand)
# completion = time the process finishes
# turnaround = completion - arrival
# waiting = turnaround - burst
EXPECTED_RESULTS = {
    1: {"completion": 14, "turnaround": 14, "waiting": 9},
    2: {"completion": 11, "turnaround": 11, "waiting": 8},
    3: {"completion": 17, "turnaround": 17, "waiting": 10},
    4: {"completion": 8, "turnaround": 8, "waiting": 6},
}
EXPECTED_AVERAGE_WAITING = 8.25
EXPECTED_AVERAGE_TURNAROUND = 12.5
EXPECTED_EXECUTION_ORDER = [
    "P1", "P2", "P3", "P4", "P1", "P2", "P3", "P1", "P3", "P3"
]
# How long (in real seconds) the scheduler waits for a process thread
# before deciding something has gone wrong.
THREAD_TIMEOUT = 5
# Width of the results table, used for the separator lines.
TABLE_WIDTH = 64

# BLOCK 3 - PROCESS CLASS - stores everything we need to know about one process
class Process:
    def __init__(self, pid: int, burst_time: int, arrival_time: int = 0) -> None:
        # The details can be proivded by the user
        self.pid = pid
        self.arrival_time = arrival_time
        self.burst_time = burst_time
        # Details the algorithm works out
        self.remaining_time = burst_time
        self.completion_time = 0
        self.turnaround_time = 0
        self.waiting_time = 0
        # Thread communication (see BLOCK 5)
        # cpu_granted > scheduler sets this to tell the thread "you may run"
        # slice_finished > thread sets this to tell the scheduler "I am done"
        self.cpu_granted = threading.Event()
        self.slice_finished = threading.Event()
        self.slice_start = 0
        # clock time the current slice starts at
        self.time_slice = 0
        # how long the current slice lasts
        self.terminated = False
        # set to True so the thread can exit
        self.thread = None
        # the thread object for this process

# BLOCK 4 - INPUT FUNCTIONS - Keeps asking user for inputs (whole numbers) until >= minimum
def get_integer(prompt: str, minimum: int) -> int:
    while True:
        # try / except block: int() raises ValueError if the text is not a number
        try:
            value = int(input(prompt).strip())
        except ValueError:
            print("Invalid input - please enter a whole number.")
            continue
        # Reject numbers that are too small (e.g. burst time of 0)
        if value < minimum:
            print(f"Value must be at least {minimum}.")
            continue
        return value
# Block 4 - Builds process list from the our brief
def load_coursework_data() -> tuple[list[Process], int]:
    processes = []
    for index, burst in enumerate(COURSEWORK_BURST_TIMES):
        processes.append(
            Process(index + 1, burst, COURSEWORK_ARRIVAL_TIME)
        )
    return processes, COURSEWORK_QUANTUM

# Block 4 - Asks the user for their input for processes, arrival times, and quantum
def get_processes() -> tuple[list[Process], int]:
    processes = []
    num_processes = get_integer("Enter number of processes: ", 1)
    for i in range(num_processes):
        arrival = get_integer(f"Enter arrival time for P{i + 1}: ", 0)
        burst = get_integer(f"Enter burst time for P{i + 1}: ", 1)
        processes.append(Process(i + 1, burst, arrival))
    quantum = get_integer("Enter time quantum: ", 1)
    return processes, quantum

# BLOCK 5 - THREAD FUNCTIONS (ONE THREAD PER PROCESS)
"""Body of a process thread
The thread sleeps until the scheduler gives it the CPU
It then 'executes' for its time slice (the clock is simulated, so we just reduce remaining_time), records the slice in the shared log, and tells the scheduler it has finished"""
def process_worker(process: Process, execution_log: list,
                   log_lock: threading.Lock) -> None:
    while True:
        # Stalls until the schedular says the process may use the CPU
        process.cpu_granted.wait()
        process.cpu_granted.clear()
        # The schedular sets a termination order when the whole simulation is over
        if process.terminated:
            break
        # Executes for a slice that the schedular gave us
        run_time = process.time_slice
        process.remaining_time -= run_time
        # Lock block: only a single thread can write to shared log at a time
        with log_lock:
            execution_log.append(
                (process.pid, process.slice_start,
                 process.slice_start + run_time)
            )
        # Tell the scheduler this slice is complete
        process.slice_finished.set()

# Block 5 - Creates and starts one thread for each process
def start_process_threads(processes: list[Process], execution_log: list,
                          log_lock: threading.Lock) -> None:
    for process in processes:
        process.thread = threading.Thread(
            target=process_worker,
            args=(process, execution_log, log_lock),
            daemon=True,
            # a stuck thread can never stop the program closing
        )
        process.thread.start()

# Block 5 - Tell each process thread to exit and wait for them to finsih
def stop_process_threads(processes: list[Process]) -> None:
    for process in processes:
        process.terminated = True
        process.cpu_granted.set()
        # wakes the thread so it sees 'terminated'
    for process in processes:
        process.thread.join(timeout=THREAD_TIMEOUT)

# Block 5 - Gives the CPU one process thread and wait until its slice is complete
def run_on_cpu(process: Process, start_time: int, run_time: int) -> None:
    process.slice_start = start_time
    process.time_slice = run_time
    # Wakes the process thread up
    process.cpu_granted.set()
    # Blocks until the thread reports back or gives up after the timeout
    finished = process.slice_finished.wait(timeout=THREAD_TIMEOUT)
    if not finished:
        raise RuntimeError(f"Thread for P{process.pid} did not respond")
    process.slice_finished.clear()

# BLOCK 6 - ROUND ROBIN ALGORITHM
"""Move every process that has arrived by current_time into the ready queue
Returns the updated position in the 'pending' list"""
def admit_arrivals(pending: list[Process], next_index: int,
                   current_time: int, ready_queue: deque) -> int:
    while (next_index < len(pending)
           and pending[next_index].arrival_time <= current_time):
        ready_queue.append(pending[next_index])
        next_index += 1
    return next_index

# Block 6
"""Run the Round Robin algorithm
Returns the execution log: a list of (pid, start_time, end_time) tuples, one for every time slice that was executed, in order"""
def round_robin(processes: list[Process], quantum: int) -> list:
    execution_log = []
    log_lock = threading.Lock()
    # Processes sorted by arrival time (pid breaks ties) so we can admit them to the ready queue in the order they arrive
    pending = sorted(processes, key=lambda p: (p.arrival_time, p.pid))
    ready_queue = deque()
    next_index = 0
    current_time = 0
    completed = 0
    start_process_threads(processes, execution_log, log_lock)
    # try / finally block: the threads are always stopped, even if an error occurs
    try:
        while completed < len(processes):
            # Adds any processes that have arrived by now
            next_index = admit_arrivals(
                pending, next_index, current_time, ready_queue
            )
            # Nothing is ready, so the CPU is idle - jump to the next arrival
            if not ready_queue:
                current_time = pending[next_index].arrival_time
                continue
            # Take the process at the front of the queue and run it for either the full quantum or whatever time it has left
            process = ready_queue.popleft()
            run_time = min(quantum, process.remaining_time)
            run_on_cpu(process, current_time, run_time)
            current_time += run_time
            # Processes that arrived during this slice join the queue BEFORE the pre-empted process goes back (standard Round Robin rules)
            next_index = admit_arrivals(
                pending, next_index, current_time, ready_queue
            )
            if process.remaining_time > 0:
                # Not finished - back of the queue
                ready_queue.append(process)
            else:
                # Finished - record when it completed
                process.completion_time = current_time
                completed += 1
    finally:
        stop_process_threads(processes)
    return execution_log

# BLOCK 7 - STATISTICS - Work out turnaround and waiting time for every process
def calculate_statistics(processes: list[Process]) -> None:
    for process in processes:
        # Turnaround time = completion time - arrival time
        process.turnaround_time = (
            process.completion_time - process.arrival_time
        )
        # Waiting time = turnaround time - burst time
        process.waiting_time = (
            process.turnaround_time - process.burst_time
        )

# Block 7 - Return average waiting time and average turnaround time
def calculate_averages(processes: list[Process]) -> tuple[float, float]:
    average_waiting = (
        sum(p.waiting_time for p in processes)
        / len(processes)
    )
    average_turnaround = (
        sum(p.turnaround_time for p in processes)
        / len(processes)
    )
    return average_waiting, average_turnaround

# BLOCK 8 - OUTPUT - Print the results table (the execution order and the timeline)
def display_results(processes: list[Process], execution_log: list) -> None:
    average_waiting, average_turnaround = calculate_averages(processes)
    # Results table
    print("\nROUND ROBIN RESULTS")
    print("-" * TABLE_WIDTH)
    print(
        f"{'Process':<10}"
        f"{'Arrival':<10}"
        f"{'Burst':<10}"
        f"{'Completion':<12}"
        f"{'Turnaround':<12}"
        f"{'Waiting':<10}"
    )
    print("-" * TABLE_WIDTH)
    for process in processes:
        print(
            f"P{process.pid:<9}"
            f"{process.arrival_time:<10}"
            f"{process.burst_time:<10}"
            f"{process.completion_time:<12}"
            f"{process.turnaround_time:<12}"
            f"{process.waiting_time:<10}"
        )
    print("-" * TABLE_WIDTH)
    # The averages are the last row of the same table
    print(
        f"{'Average':<10}"
        f"{'':<10}"
        f"{'':<10}"
        f"{'':<12}"
        f"{round(average_turnaround, 2):<12}"
        f"{round(average_waiting, 2):<10}"
    )
    print("-" * TABLE_WIDTH)
    print("\nAverage Waiting Time:", round(average_waiting, 2))
    print("Average Turnaround Time:", round(average_turnaround, 2))

    # Execution order
    execution_order = [f"P{pid}" for pid, _, _ in execution_log]
    print("\nExecution Order:")
    print(" -> ".join(execution_order))

    # Timeline (a text Gantt chart)
    timeline = "0"
    previous_end = 0
    for pid, start, end in execution_log:
        # If there was a gap before this slice the CPU was idle
        if start > previous_end:
            timeline += f" [IDLE] {start}"
        timeline += f" [P{pid}] {end}"
        previous_end = end
    print("\nTimeline:")
    print(timeline)

# Block 8 - Compares the program's output with the expected coursework results
def verify_coursework_results(processes: list[Process],
                              execution_log: list) -> None:
    print("\nEXPECTED vs ACTUAL (coursework data)")
    print("-" * 78)
    print(
        f"{'Process':<10}"
        f"{'Exp CT':<9}{'Act CT':<9}"
        f"{'Exp TAT':<9}{'Act TAT':<9}"
        f"{'Exp WT':<9}{'Act WT':<9}"
        f"{'Result':<9}"
    )
    print("-" * 78)
    all_correct = True
    for process in processes:
        expected = EXPECTED_RESULTS[process.pid]
        row_correct = (
            process.completion_time == expected["completion"]
            and process.turnaround_time == expected["turnaround"]
            and process.waiting_time == expected["waiting"]
        )
        all_correct = all_correct and row_correct
        print(
            f"P{process.pid:<9}"
            f"{expected['completion']:<9}{process.completion_time:<9}"
            f"{expected['turnaround']:<9}{process.turnaround_time:<9}"
            f"{expected['waiting']:<9}{process.waiting_time:<9}"
            f"{'PASS' if row_correct else 'FAIL':<9}"
        )
    # Check the averages and the order of execution too
    average_waiting, average_turnaround = calculate_averages(processes)
    waiting_correct = round(average_waiting, 2) == EXPECTED_AVERAGE_WAITING
    turnaround_correct = (
        round(average_turnaround, 2) == EXPECTED_AVERAGE_TURNAROUND
    )
    actual_order = [f"P{pid}" for pid, _, _ in execution_log]
    order_correct = actual_order == EXPECTED_EXECUTION_ORDER
    all_correct = (
        all_correct and waiting_correct
        and turnaround_correct and order_correct
    )
    print("-" * 78)
    print(
        f"Average Waiting Time    : expected {EXPECTED_AVERAGE_WAITING}, "
        f"actual {round(average_waiting, 2)} "
        f"-> {'PASS' if waiting_correct else 'FAIL'}"
    )
    print(
        f"Average Turnaround Time : expected {EXPECTED_AVERAGE_TURNAROUND}, "
        f"actual {round(average_turnaround, 2)} "
        f"-> {'PASS' if turnaround_correct else 'FAIL'}"
    )
    print(
        f"Execution Order         : "
        f"{'PASS' if order_correct else 'FAIL'}"
    )
    print(
        "\nOVERALL:",
        "ALL RESULTS MATCH THE EXPECTED VALUES"
        if all_correct else "SOME RESULTS DO NOT MATCH",
    )

# BLOCK 9 - MENU AND MAIN - SHows the options the user can choose from
def print_menu() -> None:
    print("\n" + "=" * TABLE_WIDTH)
    print("[Round Robin CPU Scheduler]")
    print("1 | Run coursework test data (P1-P4, quantum 2)")
    print("2 | Enter my own processes")
    print("3 | Exit")

# Block 9 - Run the algorithm, then print every output together at the bottom
def run_simulation(processes: list[Process], quantum: int,
                   is_coursework: bool) -> None:
    # 1. Run the algorithm (threads are created and stopped inside)
    execution_log = round_robin(processes, quantum)
    # 2. Work out turnaround and waiting times
    calculate_statistics(processes)
    # 3. Print everything at the bottom, after all the calculating is done
    print(f"\nTime Quantum: {quantum}")
    display_results(processes, execution_log)
    if is_coursework:
        verify_coursework_results(processes, execution_log)

def main() -> None:
    while True:
        print_menu()
        command = input("RR:~$ ").strip()
        if command == "1":
            processes, quantum = load_coursework_data()
            run_simulation(processes, quantum, is_coursework=True)
            input("\nPress Enter To Return")
            continue
        if command == "2":
            processes, quantum = get_processes()
            run_simulation(processes, quantum, is_coursework=False)
            input("\nPress Enter To Return")
            continue
        if command in ["3", "-e", "exit", "Exit"]:
            print("Exiting...")
            break
        print("Invalid option - please choose 1, 2 or 3.")

if __name__ == "__main__":
    main()