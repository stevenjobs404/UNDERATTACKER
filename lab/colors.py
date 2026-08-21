"""Tiny ANSI color helpers. Colors are disabled when stdout is not a TTY
or when the NO_COLOR environment variable is set."""

import os
import sys


def _enabled() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def paint(text: str, code: str) -> str:
    if not _enabled():
        return text
    return f"\033[{code}m{text}\033[0m"


def bold(text): return paint(text, "1")
def dim(text): return paint(text, "2")
def red(text): return paint(text, "31")
def green(text): return paint(text, "32")
def yellow(text): return paint(text, "33")
def blue(text): return paint(text, "34")
def magenta(text): return paint(text, "35")
def cyan(text): return paint(text, "36")
