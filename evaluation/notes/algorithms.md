# Algorithms

## Binary search

Binary search finds a value in a sorted array by halving the range at every step.
It takes O(log n) comparisons.

## Merge sort

Merge sort splits the list in two, sorts each half and combines the sorted halves.
It runs in O(n log n) time in every case, but needs O(n) extra memory.

## Quicksort

Quicksort partitions the array around a pivot and then sorts both sides.
A bad pivot at every step makes it take O(n^2) time. Random pivots make that unlikely.

## Hash tables

A hash function turns a key into a bucket number. Lookup takes constant time on average.
Two keys in the same bucket collide. Chaining stores them in a linked list.

## Dynamic programming

Dynamic programming solves overlapping subproblems once and saves the answers.
Memoization works top-down with recursion. Tabulation fills a table bottom-up.

## Breadth-first search

Breadth-first search visits a graph level by level with a queue.
In an unweighted graph it finds the path with the fewest edges.

## Dijkstra's algorithm

Dijkstra's algorithm finds shortest paths from one source when edge weights are not negative.
A priority queue supplies the closest unvisited vertex.
