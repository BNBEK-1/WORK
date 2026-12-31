# Databases

## Primary and foreign keys

A primary key identifies each row of a table and cannot be null.
A foreign key refers to the primary key of another table.

## Joins

An inner join returns only rows that match in both tables.
A left join keeps every row of the left table and fills missing values with null.

## Normal forms

First normal form requires atomic values in every column.
Second normal form removes partial dependency on a composite key.
Third normal form removes transitive dependency between non-key attributes.

## ACID

Atomicity means that all operations of a transaction happen or none do.
Isolation keeps concurrent transactions from seeing each other's unfinished work.
Durability means that committed data survives a crash.

## B+ tree index

A B+ tree keeps its records in linked leaf nodes, so range scans are fast.
An index speeds up reads but slows down inserts, because the tree must be updated too.

## Two-phase locking

In the growing phase a transaction only acquires locks. In the shrinking phase it only releases them.
This guarantees serializable schedules but can cause deadlock.
