"""A fixed privacy boundary for isolated window recording."""

from __future__ import annotations

from dataclasses import dataclass

PAIR_CANVAS = (1280, 720)


@dataclass(frozen=True)
class WindowIdentity:
    hwnd: int
    pid: int
    created: float
    image_path: str

    @property
    def application(self) -> str:
        return self.image_path.casefold()


@dataclass(frozen=True)
class WindowGroup:
    """Only the reviewed application can contribute frames.

    Capture the original handles only by default. When new windows are
    allowed, an explicitly reviewed process instance may contribute new
    handles. A new process instance needs a fresh review even for the same
    executable; it might belong to a different profile or elevation context.
    """

    windows: tuple[WindowIdentity, ...]
    include_new: bool = False

    def __post_init__(self) -> None:
        if not self.windows or not self.windows[0].application:
            raise ValueError("Choose at least one identifiable application window.")
        app = self.windows[0].application
        if any(
            w.application != app or w.hwnd <= 0 or w.pid <= 0 or w.created <= 0
            for w in self.windows
        ):
            raise ValueError("Every window must belong to the same identified application.")

    def allows(self, window: WindowIdentity) -> bool:
        if window.hwnd <= 0 or window.application != self.windows[0].application:
            return False
        for approved in self.windows:
            if approved.hwnd == window.hwnd:
                return approved.pid == window.pid and approved.created == window.created
        return self.include_new and any(
            w.pid == window.pid and w.created == window.created for w in self.windows
        )


@dataclass(frozen=True)
class WindowPair:
    """Exactly two reviewed windows in fixed left-to-right order."""

    left: WindowIdentity
    right: WindowIdentity
    left_label: str
    right_label: str

    def __post_init__(self) -> None:
        if self.left.hwnd == self.right.hwnd:
            raise ValueError("Choose two different windows.")
        for window in self.windows:
            if window.hwnd <= 0 or window.pid <= 0 or window.created <= 0 or not window.application:
                raise ValueError("Choose two identifiable windows.")

    @property
    def windows(self) -> tuple[WindowIdentity, WindowIdentity]:
        return self.left, self.right
