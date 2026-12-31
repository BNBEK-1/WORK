# Operating systems

## Processes and threads

A process has its own address space. Threads of one process share memory,
so switching between threads is cheaper than switching between processes.

## CPU scheduling

Round robin gives each process a fixed time slice in turn.
Shortest job first has the lowest average waiting time but can starve long jobs.

## Deadlock

Deadlock needs mutual exclusion, hold and wait, no preemption and circular wait.
Breaking any one of the four conditions prevents it.

## Virtual memory

Paging maps virtual pages to physical frames through a page table.
A page fault loads a missing page from disk.

## Thrashing

Thrashing happens when the system spends more time swapping pages than running programs.
Giving each process enough frames for its working set avoids it.

## Semaphores

A semaphore is a counter with two atomic operations, wait and signal.
A binary semaphore can protect a critical section.
