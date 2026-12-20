from quill.core.transforms import (
    to_lower,
    to_sentence_case,
    to_title,
    to_toggle_case,
    to_upper,
)


def test_to_upper() -> None:
    assert to_upper("Abc") == "ABC"


def test_to_lower() -> None:
    assert to_lower("AbC") == "abc"


def test_to_title() -> None:
    assert to_title("hello world") == "Hello World"


def test_to_toggle_case() -> None:
    assert to_toggle_case("AbC") == "aBc"


def test_to_sentence_case() -> None:
    assert to_sentence_case("hello world. second line!") == "Hello world. Second line!"


def test_to_title_keeps_contractions_whole() -> None:
    """#4714 row 34: str.title() wrote "Don'T" and "O’Brien'S"."""
    assert to_title("don't stop it's fine") == "Don't Stop It's Fine"
    assert to_title("o’brien’s rock-and-roll") == "O’Brien’s Rock-And-Roll"
    assert to_title("'quoted' words") == "'Quoted' Words"


def test_to_title_capitalises_names_but_not_contraction_endings() -> None:
    """Only a contraction ending (s, t, d, m, re, ve, ll) at the end of the
    word stays lower case after the apostrophe; a name keeps its capital."""
    assert to_title("don't") == "Don't"
    assert to_title("it's") == "It's"
    assert to_title("we'll") == "We'll"
    assert to_title("WE'LL THEY'RE I'M I'D YOU'VE") == "We'll They're I'm I'd You've"
    assert to_title("o'brien") == "O'Brien"
    assert to_title("d'angelo") == "D'Angelo"
    assert to_title("O'BRIEN'S") == "O'Brien's"
    assert to_title("rock 'n' roll") == "Rock 'N' Roll"
