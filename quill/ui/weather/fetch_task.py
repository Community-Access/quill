"""Weather Center's one background-submit path, including every failure."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def submit_report_fetch(
    task_manager: Any,
    location: Any,
    settings: Any,
    data_dir: Any,
    safe_mode: bool,
    call_after: Callable[..., Any],
    landed: Callable[[object], None],
) -> None:
    """Submit one report and always land its success, failure, or shutdown."""
    from quill.core.weather import nws, report_extras

    def work(**_kwargs: Any) -> object:
        try:
            return report_extras.fetch_report(location, settings, data_dir, safe_mode=safe_mode)
        except nws.WeatherError as exc:
            return exc

    def on_success(_operation: str, result: object) -> None:
        call_after(landed, result)

    def on_failure(_operation: str, error: BaseException) -> None:
        call_after(landed, error)

    try:
        task_manager.submit(
            "weather-fetch",
            work,
            on_success=on_success,
            on_failure=on_failure,
        )
    except RuntimeError as error:
        landed(error)
