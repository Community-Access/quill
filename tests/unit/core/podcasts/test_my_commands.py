from types import SimpleNamespace

from quill.core.commands import CommandRegistry
from quill.core.podcasts import my_commands as model


def test_saved_order_and_pins_use_live_registry_not_saved_handlers():
    library = SimpleNamespace(extra_settings={})
    registry = CommandRegistry()
    ran = []
    registry.register("one", "One", lambda: ran.append("one"))
    registry.register("two", "Two", lambda: ran.append("two"))
    model.save(library, ["two", "missing", "one", "two"])
    assert [cmd.id for cmd in model.visible_commands(registry, None, model.selected(library))] == [
        "two",
        "one",
    ]
    model.pin(library, "list:episode", "one")
    model.pin(library, "list:episode", "two")
    assert model.pins(library, "list:episode") == ("two", "one")
    assert model.pins(library, "tree:show") == ()
    registry.run(model.pins(library, "list:episode")[0])
    assert ran == ["two"]
    model.clear(library, "list:episode")
    assert not model.pins(library, "list:episode")


def test_layout_preserves_my_commands_without_executing_any():
    from quill.core.podcasts import arrange_layouts
    from quill.core.podcasts.subscriptions import PodcastLibrary

    library = PodcastLibrary()
    model.save(library, ["one", "two"])
    model.pin(library, "list:episode", "one")
    snapshot = arrange_layouts.snapshot(library, "simple")
    model.save(library, [])
    model.clear(library, "list:episode")
    arrange_layouts.apply(library, snapshot)
    assert model.selected(library) == ("one", "two")
    assert model.pins(library, "list:episode") == ("one",)
