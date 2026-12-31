"""Marking and actual Player command dispatch without media or filesystem I/O."""

from quill.apps.player_mark_tracks import PlayerMarkTracksMixin
from quill.core.media.player_marks import TrackMarks, move_group
from quill.core.media.player_playlist import follow_order
from quill.core.radio.play_queue import PlayQueue


def sample():
    a = ("Same", ("load", "first"))
    b = ("Other", ("load", "second"))
    return [a, b, a, ("Final", ("load", "last"))]


def marks_for(items):
    return TrackMarks(items, [item[0] for item in items], [1000, 0, 1000, 2000])


def test_noncontiguous_checked_occurrences_and_filtered_summary():
    items = sample()
    marks = marks_for(items)
    marks.set_checked([0, 3], True)
    assert marks.visible("same") == [0, 2]
    assert marks.rows() == [0, 3]
    assert marks.totals() == (2, 3000, 0)
    marks.invert()
    assert marks.rows() == [1, 2]
    assert marks.totals() == (2, 1000, 1)
    marks.set_checked(range(4), True)
    assert marks.rows() == [0, 1, 2, 3]
    marks.set_checked(range(4), False)
    assert not marks.rows()


def test_stale_snapshot_rejects_reorder_and_new_equal_occurrence():
    items = sample()
    marks = marks_for(items)
    assert marks.matches(list(items))
    assert not marks.matches([items[1], items[0], *items[2:]])
    assert not marks.matches([tuple(list(items[0])), *items[1:]])


def test_group_order_is_occurrence_specific():
    assert move_group(5, [0, 3], 1) == ([1, 0, 3, 2, 4], [1, 2])


class Host(PlayerMarkTracksMixin):
    def __init__(self):
        self._playlist = sample()
        self._playlist_index = 1
        self._continue_row = -1
        self.queue = PlayQueue(order=list(range(4)))
        self.messages = []
        self.plays = []
        self.edits = []
        self.selected = []
        self.saved = []

    def _play_queue(self):
        return self.queue

    def _announce(self, message):
        self.messages.append(message)

    def _edit_playlist(self, items, current, action):
        self.edits.append((self._playlist, self._playlist_index, action))
        self._playlist = items
        self._playlist_index = current
        self.queue.order = list(range(len(items)))

    def _play_row(self, row):
        self.plays.append(row)
        self._playlist_index = row

    def _select_playlist_rows(self, rows):
        self.selected = rows

    def _save_marked_tracks(self, items):
        self.saved = items

    def _undo_key(self):
        return "Ctrl+Z"


def dispatch(host, action, chosen):
    marks = marks_for(host._playlist)
    marks.set_checked(chosen, True)
    host._apply_marked_tracks(marks, action)


def test_checked_queue_adds_copies_next_with_shuffled_order():
    host = Host()
    host.queue.shuffle = True
    host.queue.order = [3, 1, 2, 0]
    before = list(host._playlist)
    dispatch(host, "queue", [0, 3])
    assert host._playlist == [*before[:2], before[0], before[3], *before[2:]]
    assert host._playlist[2] is not before[0]
    assert host.queue.order == [5, 1, 2, 3, 4, 0]
    assert host._playlist_index == 1
    assert host.plays == []


def test_checked_play_and_save_are_exact_order_and_remove_is_reference_only():
    host = Host()
    before = list(host._playlist)
    dispatch(host, "save", [1, 3])
    assert host.saved == [before[1], before[3]]
    assert host.edits == []
    dispatch(host, "remove", [0, 2])
    assert host._playlist == [before[1], before[3]]
    assert host._playlist_index == 0
    assert not host.plays
    dispatch(host, "play", [1])
    assert host._playlist == [before[3]]
    assert host.plays == [0]


def test_stale_action_never_applies():
    host = Host()
    marks = marks_for(host._playlist)
    marks.set_checked([2], True)
    host._playlist.reverse()
    host._apply_marked_tracks(marks, "remove")
    assert not host.edits
    assert "changed" in host.messages[-1]


def test_repeated_object_occurrences_cannot_corrupt_shuffle_permutation():
    items = sample()
    assert follow_order(items, items, [2, 3, 0, 1]) == [2, 3, 0, 1]
