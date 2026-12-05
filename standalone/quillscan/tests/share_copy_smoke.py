"""Exercise Windows no-replace file publication without hard-link support."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from quill.io.picture_clean_copy import prepare_share_picture


@unittest.skipUnless(os.name == "nt", "requires Windows no-replace rename")
class WindowsShareCopy(unittest.TestCase):
    def test_publish_and_competing_creator(self):
        with TemporaryDirectory() as folder, patch("os.link", side_effect=OSError("unsupported")):
            source = Path(folder) / "original.png"
            target = Path(folder) / "share.png"
            Image.new("RGB", (8, 8), "blue").save(source)
            picture = prepare_share_picture(source, "PNG")
            picture.save(target)
            self.assertEqual(target.read_bytes(), picture.encoded)
            target.unlink()
            rename = os.rename

            def compete(staged, destination):
                destination.write_bytes(b"concurrent creator")
                rename(staged, destination)

            with patch("os.rename", side_effect=compete), self.assertRaises(FileExistsError):
                picture.save(target)
            self.assertEqual(target.read_bytes(), b"concurrent creator")
            self.assertEqual(set(source.parent.iterdir()), {source, target})


if __name__ == "__main__":
    unittest.main()
