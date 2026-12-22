from PIL import Image

from quill.io.scanning.book_split import split_book_spread


def test_split_book_spread_makes_two_png_pages(tmp_path):
    source = tmp_path / "spread.png"
    Image.new("L", (100, 60), 255).save(source)

    first, second = split_book_spread(source, tmp_path / "parts")

    with Image.open(first) as left, Image.open(second) as right:
        assert (left.width, left.height) == (50, 60)
        assert (right.width, right.height) == (50, 60)


def test_split_book_spread_can_reverse_page_order(tmp_path):
    source = tmp_path / "spread.png"
    image = Image.new("L", (100, 60), 255)
    for x in range(50):
        image.putpixel((x, 30), 0)
    for x in range(50, 100):
        image.putpixel((x, 30), 200)
    image.save(source)

    first, second = split_book_spread(
        source,
        tmp_path / "parts",
        left_to_right=False,
    )
    with Image.open(first) as right, Image.open(second) as left:
        assert right.getpixel((49, 30)) == 200
        assert left.getpixel((49, 30)) == 0


def test_split_book_spread_auto_prefers_a_clear_gutter(tmp_path):
    source = tmp_path / "spread.png"
    image = Image.new("L", (120, 60), 255)
    for x in range(0, 45):
        image.putpixel((x, 20), 0)
    for x in range(70, 120):
        image.putpixel((x, 20), 0)
    image.save(source)

    first, second = split_book_spread(
        source,
        tmp_path / "parts",
        mode="auto",
    )
    with Image.open(first) as left, Image.open(second) as right:
        assert 45 <= left.width <= 75
        assert 45 <= right.width <= 75
