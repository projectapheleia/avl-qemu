# Copyright 2025 Apheleia
#
# Description:
# Apheleia Verification Library QEMU Memory Range

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field


@dataclass
class Range:
    """
    A memory range served by the agent.
    """

    name: str
    start: int
    size: int
    read_cb: Callable[[int, int], Awaitable[int]]
    write_cb: Callable[[int, int, int], Awaitable[None]]

    # Reads are answered from a prediction and checked against the real read in the background
    speculative: bool = False

    # Optional user model of the range - returns the predicted data, or None when it cannot predict
    predict_cb: Callable[[int, int], int | None] | None = None

    # Default model - the last byte written to, or read from, each address
    shadow: dict[int, int] = field(default_factory=dict)

__all__ = ["Range"]
