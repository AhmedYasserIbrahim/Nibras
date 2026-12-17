"""Word completion from an eight-letter sequence with a local language model.

Usage:
    python scripts/complete_word.py NITE STORI ASSISTAN
    python scripts/complete_word.py            # interactive mode
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nibras.speller import LETTERS, WordCompleter  # noqa: E402


def main():
    completer = WordCompleter()
    inputs = sys.argv[1:]
    if inputs:
        for letters in inputs:
            print(f"{letters:<12} -> {completer.complete(letters)}")
        return

    print(f"Type a sequence using {', '.join(LETTERS)}. Empty line to quit.")
    while letters := input("> ").strip():
        print(completer.complete(letters))


if __name__ == "__main__":
    main()
