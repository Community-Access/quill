"""Exercise the native reader adapter contract off-screen; no GUI asserted."""

from quill.core.ai.answer_list import answer_rows
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.ui.agent_presenting_readers import rebuild_readers, safe_view_position
from quill.ui.agent_views_host import ViewPosition


def test_rebuild_resets_existing_hidden_and_visible_caches_before_replay():
    model = ConversationModel()
    record = model.append(
        RecordKind.ANSWER, "password=secret", speaker="AI", classic_text="password=secret"
    )
    model.append(RecordKind.NOTE, "Ordinary", classic_text="Ordinary")
    order = []

    class Classic:
        value = "password=secret"

        def ChangeValue(self, value):
            self.value = value
            order.append("classic")

    class Panel:
        def __init__(self, name):
            self.name = name
            self.cache = ["password=secret"]

        def reset(self, reader):
            self.model = reader
            self.cache = []
            order.append("reset " + self.name)

        def on_model_event(self, _event):
            self.cache = answer_rows(self.model)
            order.append("replay " + self.name)

    classic = Classic()
    visible, hidden = Panel("visible"), Panel("hidden")
    reader = rebuild_readers(model, presenting=True, classic=classic, panels=[visible, hidden])
    assert order[:4] == ["classic", "reset visible", "reset hidden", "classic"]
    assert classic.value == "AI: a key, hidden\n\nOrdinary"
    assert "secret" not in repr(visible.cache) + repr(hidden.cache)
    assert reader.record(record.id).full_text == "a key, hidden"
    assert model.record(record.id).full_text == "password=secret"
    position = safe_view_position(ViewPosition(record.id, "review", 25, (10, 25)))
    assert position == ViewPosition(record.id, "review", 0, (0, 0))
    rebuild_readers(model, presenting=False, classic=classic, panels=[visible, hidden])
    assert classic.value.startswith("password=secret")
