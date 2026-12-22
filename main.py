"""Left on Read, One Sentence: Your Funniest Excuse.

Writes exactly one sentence to the entry output: a barely believable
excuse for leaving someone on read, with a sharp little twist.
"""

import os
from pathlib import Path

SENTENCE = (
    "I read it in the dentist's chair with my mouth full of cotton, "
    "answered brilliantly in blinks, and my brain has treated that "
    "as a sent message ever since."
)


def validate(text: str) -> str:
    """Gate-check the line the way the sealed scorer will.

    The gate accepts UTF-8 text of 1 to 240 characters that is not
    only white space. On top of that, the brief asks for one clean
    sentence with no links, no account handles and no file references,
    so those are rejected here before anything is written.
    """
    cleaned = " ".join(text.split())
    if not 1 <= len(cleaned) <= 240:
        raise ValueError(f"entry must be 1-240 characters, got {len(cleaned)}")
    if not cleaned.endswith((".", "!", "?")):
        raise ValueError("entry must end as a complete sentence")
    # One sentence only: no sentence-ending punctuation before the end.
    if any(mark in cleaned[:-1] for mark in ".!?"):
        raise ValueError("entry must be a single sentence")
    lowered = cleaned.lower()
    for forbidden in ("http://", "https://", "www.", "@", "/", "\\"):
        if forbidden in lowered:
            raise ValueError(f"entry must not contain {forbidden!r}")
    return cleaned


def output_path() -> Path:
    """Resolve where the grader expects the entry text.

    MAKEFUN_OUTPUT_DIR wins when the harness sets it; otherwise the
    program writes to the fixed /output/entry.txt path from the rules.
    It never writes inside the repository, which the grader mounts
    read-only.
    """
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if output_dir:
        return Path(output_dir) / "entry.txt"
    return Path("/output/entry.txt")


def main() -> None:
    entry = validate(SENTENCE)
    destination = output_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(entry + "\n", encoding="utf-8")
    print(entry)


if __name__ == "__main__":
    main()
