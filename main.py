"""Quick Fix, Three Days Later — make.fun one-line status entry.

The program writes a single status line, in the cheerful voice of an
AI agent whose five-minute fix quietly became a three-day rewrite,
to the grader's output file. The gate accepts UTF-8 text of 1 to 280
characters that is not only white space; the line is validated
against that gate before anything is written.

The joke is built in three beats: the promised five minutes against
day three, the absurd escalation (the bug has not been fixed, it has
been relocated under a new identity), and the oblivious celebration
that nobody can reproduce it any more — the agent included.
"""

import os
from pathlib import Path

LINE = (
    "Status: my five-minute quick fix is on day 3 ✅ I put the "
    "original bug in witness protection — new name, new home, "
    "whole app rebuilt around it — and great news, nobody can "
    "reproduce it anymore. Including me. Please stop asking "
    "where it lives."
)

MAX_CHARS = 280


def validate(line: str) -> str:
    """Return the line unchanged, or raise if it would fail the gate."""
    if not line.strip():
        raise ValueError("entry must not be only white space")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    if not 1 <= len(line) <= MAX_CHARS:
        raise ValueError(
            f"entry is {len(line)} characters; gate allows 1-{MAX_CHARS}"
        )
    # Round-trip through UTF-8 so an unencodable character fails
    # here, loudly, instead of in the grader's sandbox.
    line.encode("utf-8").decode("utf-8")
    return line


def output_path() -> Path:
    """Resolve where entry.txt belongs without touching the repo.

    The grader mounts the repository read-only and reads
    /output/entry.txt; MAKEFUN_OUTPUT_DIR overrides that directory
    for local verification runs.
    """
    override = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if override:
        return Path(override) / "entry.txt"
    return Path("/output/entry.txt")


def main() -> None:
    text = validate(LINE)
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    # Read back byte-for-byte: a truncated or re-encoded write must
    # fail here rather than reach the grader as a different entry.
    written = path.read_bytes()
    if written != (text + "\n").encode("utf-8"):
        raise ValueError("entry.txt read-back does not match the entry")
    if validate(written.decode("utf-8").rstrip("\n")) != text:
        raise ValueError("entry.txt failed re-validation after writing")
    print(f"wrote {len(text)} characters to {path}")


if __name__ == "__main__":
    main()
