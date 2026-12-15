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

Gate discipline (revised): the entry must be exactly one line of
1-280 characters, encodable as strict UTF-8 with no byte-order
mark, no control characters, and no leading/trailing white space
that a grader might trim into a different entry. The file is
written as bytes and read back byte-for-byte before success is
reported, so a truncated, re-encoded, or newline-mangled write
fails loudly here instead of scoring as a different line.
"""

import os
import sys
import unicodedata
from pathlib import Path

LINE = (
    "Status: my five-minute quick fix is on day 3 ✅ I put the "
    "original bug in witness protection — new name, new home, "
    "whole app rebuilt around it — and great news, nobody can "
    "reproduce it anymore. Including me. Please stop asking "
    "where it lives."
)

MIN_CHARS = 1
MAX_CHARS = 280
# One trailing newline terminates the single line on disk; it is not
# part of the entry and must never be counted against the gate.
LINE_ENDING = b"\n"
UTF8_BOM = b"\xef\xbb\xbf"


def validate(line: str) -> str:
    """Return the line unchanged, or raise if it would fail the gate.

    Checks, in order: type, length (1-280 characters), single line,
    no surrounding white space, no control/format characters that
    could hide a second line, and a strict UTF-8 round-trip whose
    result is identical to the input.
    """
    if not isinstance(line, str):
        raise TypeError(f"entry must be str, got {type(line).__name__}")
    if not MIN_CHARS <= len(line) <= MAX_CHARS:
        raise ValueError(
            f"entry is {len(line)} characters; "
            f"gate allows {MIN_CHARS}-{MAX_CHARS}"
        )
    if not line.strip():
        raise ValueError("entry must not be only white space")
    if line != line.strip():
        raise ValueError("entry must not have leading/trailing white space")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    for char in line:
        category = unicodedata.category(char)
        # Cc/Cf cover NUL, tabs, line/paragraph separators' cousins,
        # zero-width joiners and bidi controls; none belong in a
        # one-line status. The check mark and em dashes are So/Pd
        # and pass untouched.
        if category in ("Cc", "Cf", "Zl", "Zp"):
            raise ValueError(
                f"entry contains forbidden {category} character "
                f"U+{ord(char):04X}"
            )
    try:
        encoded = line.encode("utf-8", errors="strict")
        decoded = encoded.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise ValueError(f"entry is not strict UTF-8: {exc}") from exc
    if decoded != line:
        raise ValueError("entry changed across a UTF-8 round-trip")
    if encoded.startswith(UTF8_BOM):
        raise ValueError("entry must not start with a UTF-8 BOM")
    return line


def encode_entry(line: str) -> bytes:
    """Serialize a validated line to the exact bytes on disk."""
    return validate(line).encode("utf-8", errors="strict") + LINE_ENDING


def decode_entry(raw: bytes) -> str:
    """Parse file bytes back to a line, rejecting any mangling.

    Exactly one trailing LF, no BOM, no CR, and strict UTF-8 are
    required; anything else means the bytes on disk are not the
    entry that was validated.
    """
    if raw.startswith(UTF8_BOM):
        raise ValueError("entry.txt starts with a UTF-8 BOM")
    if not raw.endswith(LINE_ENDING):
        raise ValueError("entry.txt must end with exactly one newline")
    body = raw[: -len(LINE_ENDING)]
    if b"\n" in body or b"\r" in body:
        raise ValueError("entry.txt contains more than one line")
    try:
        text = body.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"entry.txt is not strict UTF-8: {exc}") from exc
    return validate(text)


def output_path() -> Path:
    """Resolve where entry.txt belongs without touching the repo.

    The grader mounts the repository read-only and reads
    /output/entry.txt; MAKEFUN_OUTPUT_DIR overrides that directory
    for local verification runs.
    """
    override = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if override is not None:
        if not override.strip():
            raise ValueError("MAKEFUN_OUTPUT_DIR is set but empty")
        return Path(override).expanduser() / "entry.txt"
    return Path("/output/entry.txt")


def main() -> None:
    text = validate(LINE)
    expected = encode_entry(text)
    path = output_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write bytes, never text mode: no platform newline
        # translation and no implicit encoding can alter the line.
        path.write_bytes(expected)
        written = path.read_bytes()
    except OSError as exc:
        raise OSError(f"cannot write/read {path}: {exc}") from exc
    # Read back byte-for-byte: a truncated or re-encoded write must
    # fail here rather than reach the grader as a different entry.
    if written != expected:
        raise ValueError(
            "entry.txt read-back does not match the entry "
            f"({len(written)} bytes on disk, {len(expected)} expected)"
        )
    try:
        reread = decode_entry(written)
    except ValueError as exc:
        raise ValueError(
            f"entry.txt failed re-validation after writing: {exc}"
        ) from exc
    if reread != text:
        raise ValueError("entry.txt re-read differs from the entry")
    print(
        f"wrote {len(text)} characters "
        f"({len(expected)} bytes) to {path}"
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
