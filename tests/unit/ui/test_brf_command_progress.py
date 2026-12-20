"""User proofing actions and their spoken and exported progress."""

from unittest.mock import Mock

import pytest

from quill.core import brf_proofing
from quill.core.brf_sidecar import BRFSidecar
from quill.ui.main_frame_braille_phase3 import BrailleProofingCommandsMixin


@pytest.mark.parametrize("command", ["mark_page_needs_review", "clear_proofing_mark"])
def test_removing_last_proofed_page_updates_saved_marker(command):
    sidecar = BRFSidecar()
    host = BrailleProofingCommandsMixin()
    host._current_braille_page = Mock(side_effect=[3, 8, 8, 3])
    host._load_active_sidecar = lambda: ("draft", sidecar)
    saved = []
    host._save_active_sidecar = lambda path, item: (
        saved.append(item.proofing.last_proofed_braille_page) is None
    )
    host._say = Mock()
    host.mark_page_proofed()
    host.mark_page_proofed()
    getattr(host, command)()
    getattr(host, command)()
    assert saved == [3, 8, 3, 0]


def test_only_existing_pages_contribute_to_spoken_and_exported_progress():
    sidecar = BRFSidecar()
    sidecar.proofing.proofed_pages = [1, 1, 0, 8, 9]
    summary = brf_proofing.progress_summary(sidecar, page_count=2, current_page=1)
    report = brf_proofing.export_report(sidecar, document_name="example", page_count=2)
    assert "completion 50 percent" in summary
    assert "completion: 50 percent" in report
    assert sidecar.proofing.proofed_pages == [1, 1, 0, 8, 9]
