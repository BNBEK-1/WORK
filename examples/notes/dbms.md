# DBMS

## Transactions

A transaction is a group of operations that succeeds or fails as one unit.
ACID stands for atomicity, consistency, isolation and durability.

## Normalization

Second normal form removes partial dependency on a composite key.
Third normal form removes transitive dependency between non-key attributes.

## Indexing

A B+ tree keeps all records in its leaf nodes, and the leaves are linked.
This makes range queries fast, because a scan can follow the links.
