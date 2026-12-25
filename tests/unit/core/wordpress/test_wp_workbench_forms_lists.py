"""Form responses: newest first across forms, a cap that is said, and valid checkbox ids.

#4689 rows 49, 50 and 51. Gravity Forms read one page and stopped, whatever
View > Load More asked for. QUILL Accessible Forms cut the list in form order
before sorting it, so the last form's newest responses were the ones dropped,
and neither list said it was not the whole of it. A field converted to
checkboxes got the input id ``n.10``, which Gravity Forms reads as ``n.1``.
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress.site import SiteInfo
from quill.core.wordpress.workbench_forms import load_forms, plan_gravity_field_type_change
from quill.core.wordpress.workbench_listing import page_limit
from quill.core.wordpress.workbench_load import SiteContext


def _ctx(api: Any, *namespaces: str) -> SiteContext:
    info = SiteInfo("Radio", "", "https://radio.example", "7.1", namespaces, "")
    return SiteContext("Radio", api, url="https://radio.example", info=info)


# -- row 50: checkbox input identities ------------------------------------------------


def _choices(count: int) -> list[dict[str, Any]]:
    return [{"text": f"Option {n}", "value": f"o{n}", "isSelected": False} for n in range(count)]


def test_checkbox_inputs_skip_the_ids_gravity_forms_cannot_tell_apart() -> None:
    form = {"fields": [{"id": 4, "type": "radio", "label": "Pick", "choices": _choices(21)}]}
    inputs = plan_gravity_field_type_change(form, "4", "checkbox").form["fields"][0]["inputs"]
    ids = [i["id"] for i in inputs]
    assert len(ids) == 21 and len(set(ids)) == 21
    assert not {"4.10", "4.20"} & set(ids)
    assert ids[8:12] == ["4.9", "4.11", "4.12", "4.13"]
    # No two are the same number to Gravity Forms, which reads an id as a float.
    assert len({float(i) for i in ids}) == 21
    assert [i["label"] for i in inputs[:2]] == ["Option 0", "Option 1"]


def test_an_input_the_field_already_had_keeps_its_id_and_settings() -> None:
    field = {
        "id": 4,
        "type": "radio",
        "label": "Pick",
        "choices": _choices(4),
        # Left from when this field was checkboxes: responses are filed under these.
        "inputs": [
            {"id": "4.3", "label": "old", "name": "third"},
            {"id": "4.10", "label": "bad"},
            {"id": "4.3", "label": "twice"},
        ],
    }
    inputs = plan_gravity_field_type_change({"fields": [field]}, "4", "checkbox").form["fields"][0][
        "inputs"
    ]
    assert [i["id"] for i in inputs] == ["4.3", "4.1", "4.2", "4.4"]
    assert inputs[0] == {"id": "4.3", "label": "Option 0", "name": "third"}


# -- row 51: QAF responses across forms ----------------------------------------------


class QafApi:
    """Two forms; *counts* responses each, the second form's all newer than the first's."""

    def __init__(self, counts: dict[int, int]) -> None:
        self.counts = counts
        self.max_pages: list[int] = []

    def iter_collection(self, route: str, params: Any = None, *, max_pages: int = 1000, **_kw: Any):
        if route.endswith("/forms"):
            yield from (
                {"id": i, "title": f"Form {i}", "entry_count": n} for i, n in self.counts.items()
            )
            return
        form = int(params["form_id"])
        self.max_pages.append(max_pages)
        for n in range(min(self.counts[form], max_pages * 100)):
            yield {
                "id": form * 10000 + n,
                "form_id": form,
                "status": params["status"],
                # Form 2 was all written in December, form 1 in November; newest first.
                "created_at": f"2026-{10 + form}-{28 - n // 100:02d} 10:{59 - n % 60:02d}:00",
                "fields": {"name": "Ann"},
            }

    def get(self, route: str, **_params: Any) -> Any:
        return {}


def test_qaf_keeps_the_newest_responses_of_every_form_and_says_it_cut() -> None:
    rows = load_forms(_ctx(QafApi({1: 250, 2: 250}), "qaf/v1"), "entries")
    note, entries = rows[0], rows[1:]
    assert note.kind == "unread" and len(entries) == 300
    assert note.detail.startswith(
        "Showing the newest 300 QUILL Accessible Forms responses on Radio."
    )
    assert "View > Load More reads more" in note.detail
    # Every one of the newer form's responses is there; it was none of them.
    assert sum(1 for r in entries if r.cell("form") == "Form 2") == 250
    assert [r.modified_gmt for r in entries] == sorted(
        (r.modified_gmt for r in entries), reverse=True
    )


def test_qaf_names_the_form_whose_read_stopped_at_the_page_limit() -> None:
    api = QafApi({1: 20, 2: 900})
    rows = load_forms(_ctx(api, "qaf/v1"), "spam")
    assert rows[0].kind == "unread"
    assert "responses held as spam" in rows[0].detail
    assert "Not every response was read for Form 2." in rows[0].detail
    assert api.max_pages == [3, 3]
    with page_limit(100):  # View > Load All
        everything = load_forms(_ctx(api, "qaf/v1"), "spam")
    assert all(r.kind != "unread" for r in everything) and len(everything) == 920


def test_a_short_qaf_list_has_no_note() -> None:
    rows = load_forms(_ctx(QafApi({1: 3, 2: 4}), "qaf/v1"), "entries")
    assert len(rows) == 7 and all(r.kind == "form_entry" for r in rows)


# -- row 49: Gravity Forms pages -----------------------------------------------------


class GravityApi:
    def __init__(self, total: int, *, says_total: bool = True) -> None:
        self.total = total
        self.says_total = says_total
        self.pages: list[int] = []

    def get(self, route: str, **params: Any) -> Any:
        if route == "gf/v2/forms":
            return {"1": {"id": "1", "title": "Signup", "entries": str(self.total)}}
        page = int(params["paging[current_page]"])
        self.pages.append(page)
        first = (page - 1) * 100
        entries = [
            {
                "id": str(n),
                "form_id": "1",
                "status": "active",
                "date_created": f"2026-11-09 {n:06d}",
            }
            for n in range(first, min(self.total, first + 100))
        ]
        answer: dict[str, Any] = {"entries": entries}
        if self.says_total:
            answer["total_count"] = self.total
        return answer


def test_gravity_reads_the_pages_asked_for_and_says_how_many_are_left() -> None:
    api = GravityApi(750)
    rows = load_forms(_ctx(api, "gf/v2"), "entries")
    assert api.pages == [1, 2, 3]  # it was [1]
    assert rows[0].kind == "unread" and len(rows) == 301
    assert rows[0].detail.startswith(
        "Showing the newest 300 of 750 Gravity Forms responses on Radio."
    )
    with page_limit(100):
        everything = load_forms(_ctx(api, "gf/v2"), "entries")
    assert len(everything) == 750 and all(r.kind == "form_entry" for r in everything)


def test_gravity_without_a_total_labels_a_full_read_as_partial() -> None:
    rows = load_forms(_ctx(GravityApi(300, says_total=False), "gf/v2"), "spam")
    assert rows[0].kind == "unread"
    assert rows[0].detail.startswith("Showing the newest 300 Gravity Forms responses held as spam")


def test_a_gravity_list_that_fits_has_no_note() -> None:
    rows = load_forms(_ctx(GravityApi(42), "gf/v2"), "entries")
    assert len(rows) == 42 and all(r.kind == "form_entry" for r in rows)
