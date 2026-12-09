# AI Across the Software Lifecycle: Labs

Companion code for **AI Across the Software Lifecycle** by Md Saif Zaman and Md Arif Hossen,
Book 3 of *The Enterprise AI Engineering Series*.
The book: <https://leanpub.com/ai-across-the-software-lifecycle>

*AI Drafts Every Step. A Check Stands Behind Each One.* Every chapter of the book ends with a lab, and every lab is here with its tests.
Every lab runs offline on an ordinary laptop, and has automated tests. Code: Python and SQLite, with examples in Go, Node.js, PHP, and Terraform.

## Quick start

You need Python 3.9 or later and Git. The core labs use only the standard library, run offline, and need no GPU
and no paid API.

```bash
git clone https://github.com/kanzakalab/book03-software-lifecycle-labs
cd book03-software-lifecycle-labs
make check        # runs every lab's tests, offline
```

Without `make`: `python3 -m unittest discover -s labs -p "test_*.py" -v`

On Windows, type `python` (or `py`) where this page shows `python3`.

## Layout

| Folder | What it holds |
|---|---|
| `labs/ch00` … `labs/ch15` | One folder per chapter: the code and its tests |
| `labs/shared` | The fictional company's shared code and data that the labs build on |
| `labs/solutions` | Worked solutions to the exercises |
| `labs/real` | Optional runs with real tools; their measured results are saved as `measured_*.json` |

## Optional: real tools

Each optional lab says what it needs, and every test passes without it. See `VERSIONS.md` for the versions the labs
were last tested with.

## Safety

The labs run offline against small simulated systems in this repository. Before you use any of this
code on real systems, read the book's chapters on safety, and let a person approve every destructive action.

## Errata and feedback

Corrections are listed in `VERSIONS.md`. For reviews, feedback, and questions about the book or the
series: review@kanzaka.com

## License

- Code: MIT, see `LICENSE`.
- The fictional story material listed in `DATA-LICENSE.md`: CC BY-NC 4.0.

Ledgerline and all people, companies, documents, and numbers in this repository are fictional.
