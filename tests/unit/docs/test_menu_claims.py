from tests.unit.docs.menu_claims import path_claims


def test_wrapped_command_keeps_its_internal_comma_but_not_following_prose() -> None:
    text = (
        "Pick an episode.\n"
        "Choose **AI > Preview Speakers, Sections and\n"
        "Summary...**, then wait.\n"
        "Open Edit > Lines, then choose a line."
    )
    assert path_claims(text, ["AI", "Edit"]) == [
        (2, ("ai", "preview speakers, sections and summary")),
        (4, ("edit", "lines")),
    ]
