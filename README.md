# citenotes

Search your study notes from the terminal. Each result gives the file and line, so you can check it yourself. When your notes don't cover the question, citenotes says so.

```console
$ citenotes search examples/notes "why are range queries fast"
1. dbms.md:16  [Indexing]
   This makes range queries fast, because a scan can follow the links.
   lines 13-16, score 5.10, covers 100% of the query

$ citenotes search examples/notes "capital of France"
Not in your notes.
```

It runs on your computer, uses only the Python standard library and never sends your notes anywhere.

## Get started

You need Python 3.10 or newer.

```bash
git clone https://github.com/BNBEK-1/citenotes.git
cd citenotes
pip install -e .

citenotes index examples/notes
citenotes search examples/notes "conditions for deadlock"
```

To use your own notes, replace `examples/notes` with your folder. It reads `.md`, `.markdown` and `.txt` files. Run `citenotes index` again after you change your notes; only changed files are processed.

| Option | What it does |
| --- | --- |
| `"\"page fault\""` | Finds the words in that order |
| `--limit 10` | Shows up to 10 results |
| `--full` | Prints whole passages |
| `--min-coverage 0.3` | Accepts weaker matches (default 0.5) |

The exit code is 0 when something is found, 1 when it is not in your notes and 2 for an error.

## How it works

1. **Split.** Each note is split at headings and blank lines into passages of about 120 words. Each passage keeps its line numbers.
2. **Index.** An inverted index in SQLite maps each word to the passages and positions where it occurs. It is saved as `.citenotes.db` in your notes folder.
3. **Rank.** Passages are ranked with BM25 (`k1 = 1.2`, `b = 0.75`), written from scratch in [`search.py`](src/citenotes/search.py).
4. **Check the evidence.** Coverage is the share of the query that a passage contains, with rare words counting for more. Passages below the minimum are left out. If none remain, the answer is "Not in your notes."

## Limits

- It matches words, not meaning. A search for "car" won't find "automobile".
- It handles common English plurals only, so "running" and "run" are different words. Hindi words are matched exactly.
- The 0.5 minimum coverage is a starting guess that has not been measured yet.

## Next

- Measure ranking quality and the "not in your notes" decision on a labeled set of questions
- Search from a local web page

## Run the tests

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
