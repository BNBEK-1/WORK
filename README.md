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

To search in your browser instead:

```bash
citenotes serve examples/notes
```

Then open <http://127.0.0.1:8000>. The page is only reachable from your own computer.

![Start page with a search box, topics and a shelf of notebooks](docs/start-page.png)

- **Your notes on a shelf.** Each note is a notebook with its topics. Open one to read all of it, with line numbers.
- **Answers with their place.** A result shows the passage, how much of your question it covers and which words it lacks. "Open in note" jumps to the line.
- **Honest misses.** If nothing covers the question, the page says so. Close passages may follow, marked as not an answer.

![Search results with line numbers in the margin and highlighted words](docs/search-page.png)

The page is plain HTML and CSS without scripts. It shows only notes that are in the index and never opens a file from an address.

To use your own notes, replace `examples/notes` with your folder. It reads `.md`, `.markdown` and `.txt` files. Run `citenotes index` again after you change your notes, or restart `citenotes serve`. Only changed files are processed.

| Search option | What it does |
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

## How well it works

I measured it on 80 questions about seven short files of computer science notes: 50 that the notes answer and 30 that they don't. Half the questions were for tuning. These are the results on the other half.

| Finding the right passage (25 questions) | |
| --- | --- |
| Right passage is first (recall@1) | 0.96 |
| Right passage is in the top 3 (recall@3) | 1.00 |
| Mean reciprocal rank | 0.98 |

The table above has no minimum coverage. The minimum decides when to say "Not in your notes", and it is a trade-off:

| Minimum coverage | Right passage shown first | Correctly says "Not in your notes" | Balanced accuracy |
| --- | --- | --- | --- |
| None | 0.96 | 0.40 | 0.70 |
| 0.40, best on the tuning half | 0.88 | 0.87 | 0.87 |
| 0.50, the default | 0.80 | 1.00 | 0.90 |

Balanced accuracy is the average of two shares: answerable questions that get any result, and unanswerable ones that get none. I kept 0.50, which I had set before measuring. Compared with 0.40 on the test half, it wrongly declines two more questions and correctly declines two more, so the two are close. Use `--min-coverage 0.4` if you would rather see more results.

The notes and questions were written for this project, and the set is small: one question moves a score by 0.04 to 0.07. Expect lower scores on longer, messier notes. Run it yourself with `python evaluation/evaluate.py`, which also lists the questions it gets wrong.

## Limits

- It matches words, not meaning. "When does quicksort become slow?" finds nothing at the default setting, because the notes say "takes O(n^2) time".
- It handles common English plurals only, so "running" and "run" are different words. Hindi words are matched exactly.

## Run the tests

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE). The page's font is Atkinson Hyperlegible Next, under the SIL Open Font License ([license](src/citenotes/static/FONT-LICENSE.txt)).
