"""Left on Read, One Sentence: Your Funniest Excuse.

Writes exactly one sentence to the entry output: a barely believable
excuse for leaving someone on read, with a sharp little twist.

The sentence itself is only half the job. The other half is proving,
before anything touches disk, that the text obeys every rule of the
brief and of the scoring gate:

* 1 to 240 characters, and not only white space;
* exactly one sentence, closed by a single terminal mark;
* no links, no account handles, no hashtags, no file references;
* no control characters or invisible formatting tricks.

Each rule is checked by its own small function and failures raise an
``EntryValidationError`` carrying a stable machine-readable code plus
a human-readable explanation, so a rejected line says precisely which
rule it broke instead of failing silently downstream. The validated
text is written atomically (temporary file in the destination
directory, then ``os.replace``) and read back for verification, so
the grader can never observe a half-written entry.
"""

import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

# The entry sentence. Wording is final; the validation below guards it
# rather than editing it.
SENTENCE = (
    "I read it in the dentist's chair with my mouth full of cotton, "
    "answered brilliantly in blinks, and my brain has treated that "
    "as a sent message ever since."
)

MIN_CHARS = 1
MAX_CHARS = 240
TERMINAL_MARKS = (".", "!", "?")

# Anything that would turn the line into a link, a handle, a hashtag or
# a file reference. Checked case-insensitively on the normalised text.
FORBIDDEN_SUBSTRINGS = (
    "http://",
    "https://",
    "ftp://",
    "www.",
    "@",   # account handles and e-mail addresses
    "#",   # hashtags
    "/",   # URL paths and Unix file references
    "\\",  # Windows file references
)

# A bare domain such as "example.com" is a link even without a scheme.
DOMAIN_PATTERN = re.compile(
    r"\b[a-z0-9][a-z0-9-]*\.(?:com|net|org|io|fun|co|me|gg|xyz)\b",
    re.IGNORECASE,
)

# Sentence-ending punctuation anywhere in the text.
TERMINAL_PATTERN = re.compile(r"[.!?]")


class EntryValidationError(ValueError):
    """A validation failure with a stable code for the broken rule."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def normalize(text: str) -> str:
    """Return the canonical form of ``text`` or reject invisible tricks.

    Unicode is folded to NFC so visually identical text always measures
    the same length, and runs of white space collapse to single spaces.
    Control characters and zero-width / bidi formatting characters are
    rejected outright: they have no place in a one-sentence entry and
    could otherwise smuggle hidden content past a length check.
    """
    if not isinstance(text, str):
        raise EntryValidationError(
            "not_text", f"entry must be text, got {type(text).__name__}"
        )
    for char in text:
        category = unicodedata.category(char)
        if category == "Cc" and char not in "\t\n\r":
            raise EntryValidationError(
                "control_character",
                f"entry contains control character U+{ord(char):04X}",
            )
        if category == "Cf":
            raise EntryValidationError(
                "invisible_character",
                f"entry contains invisible formatting character "
                f"U+{ord(char):04X}",
            )
    return " ".join(unicodedata.normalize("NFC", text).split())


def check_length(cleaned: str) -> None:
    """Enforce the gate's 1-240 character window on normalised text."""
    if len(cleaned) < MIN_CHARS:
        raise EntryValidationError(
            "empty",
            "entry is empty or only white space; "
            f"it must be {MIN_CHARS}-{MAX_CHARS} characters",
        )
    if len(cleaned) > MAX_CHARS:
        raise EntryValidationError(
            "too_long",
            f"entry is {len(cleaned)} characters; "
            f"the limit is {MAX_CHARS} "
            f"(over by {len(cleaned) - MAX_CHARS})",
        )


def check_single_sentence(cleaned: str) -> None:
    """Require exactly one sentence, closed by one terminal mark.

    Ellipses and repeated marks ("...", "?!") are rejected because
    they make the sentence count ambiguous, and any terminal mark
    before the final character means a second sentence snuck in.
    """
    if not cleaned.endswith(TERMINAL_MARKS):
        raise EntryValidationError(
            "no_terminal_mark",
            "entry must end with '.', '!' or '?' to close the sentence",
        )
    marks = TERMINAL_PATTERN.findall(cleaned)
    if len(marks) != 1:
        raise EntryValidationError(
            "not_one_sentence",
            f"entry must be a single sentence with exactly one "
            f"terminal mark, found {len(marks)}",
        )
    if len(cleaned) < 2 or not cleaned[:-1].strip():
        raise EntryValidationError(
            "no_sentence_body",
            "entry is only punctuation; it needs an actual sentence",
        )


def check_forbidden_content(cleaned: str) -> None:
    """Reject links, handles, hashtags and file references."""
    lowered = cleaned.lower()
    for forbidden in FORBIDDEN_SUBSTRINGS:
        if forbidden in lowered:
            raise EntryValidationError(
                "forbidden_token",
                f"entry must not contain {forbidden!r} "
                "(no links, handles, hashtags or file references)",
            )
    domain = DOMAIN_PATTERN.search(cleaned)
    if domain:
        raise EntryValidationError(
            "bare_domain",
            f"entry must not contain the link-like domain "
            f"{domain.group(0)!r}",
        )


def validate(text: str) -> str:
    """Run every gate and brief rule; return the cleaned entry text."""
    cleaned = normalize(text)
    check_length(cleaned)
    # Forbidden content first: a link contains dots, and reporting it
    # as "not one sentence" would hide the actual broken rule.
    check_forbidden_content(cleaned)
    check_single_sentence(cleaned)
    return cleaned


def output_path() -> Path:
    """Resolve where the grader expects the entry text.

    MAKEFUN_OUTPUT_DIR wins when the harness sets it; otherwise the
    program writes to the fixed /output/entry.txt path from the rules.
    It never writes inside the repository, which the grader mounts
    read-only, and it never depends on the current working directory.
    """
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    if output_dir:
        return Path(output_dir) / "entry.txt"
    return Path("/output/entry.txt")


def write_entry(entry: str, destination: Path) -> None:
    """Write ``entry`` atomically and verify what landed on disk.

    The text goes to a temporary file in the destination directory and
    is moved into place with ``os.replace``, so a crash mid-write can
    never leave a truncated entry behind. Afterwards the file is read
    back and compared byte for byte with the intended content.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = entry + "\n"
    handle, temp_name = tempfile.mkstemp(
        dir=destination.parent, prefix=".entry-", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as tmp:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        # mkstemp creates the file mode 0600; the grader may read the
        # entry as a different user, so make it world-readable first.
        os.chmod(temp_name, 0o644)
        os.replace(temp_name, destination)
    except BaseException:
        # Never leave the temporary file behind on failure.
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    written = destination.read_text(encoding="utf-8")
    if written != payload:
        raise EntryValidationError(
            "write_mismatch",
            f"written entry does not match the validated sentence: "
            f"{written!r} != {payload!r}",
        )


def main() -> int:
    try:
        entry = validate(SENTENCE)
        write_entry(entry, output_path())
    except EntryValidationError as error:
        print(f"error [{error.code}]: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error [io]: could not write entry: {error}", file=sys.stderr)
        return 1
    print(entry)
    return 0


if __name__ == "__main__":
    sys.exit(main())
