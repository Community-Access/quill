"""Quill GitHub standalone package wrapper."""

from __future__ import annotations


def main() -> int:
    from quill.apps.quillgithub import main as run

    return run()


__all__ = ["main"]
