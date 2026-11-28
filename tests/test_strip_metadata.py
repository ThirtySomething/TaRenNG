import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from strip_metadata import process_collection


class StripMetadataTests(unittest.TestCase):
    def test_dry_run_does_not_remove_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            collection_root = Path(temp_dir)
            video_path = collection_root / "episode.mp4"
            video_path.write_bytes(b"test video")

            with patch("strip_metadata.MP4") as mp4:
                mp4.return_value.tags = {"\xa9nam": ["title"]}

                result = process_collection(collection_root)

            self.assertEqual(result, 0)
            mp4.return_value.delete.assert_not_called()
            self.assertEqual(video_path.read_bytes(), b"test video")

    def test_apply_removes_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            collection_root = Path(temp_dir)
            video_path = collection_root / "episode.mp4"
            video_path.write_bytes(b"test video")

            with patch("strip_metadata.MP4") as mp4:
                mp4.return_value.tags = {"\xa9nam": ["title"]}

                result = process_collection(collection_root, apply_changes=True)

            self.assertEqual(result, 0)
            mp4.return_value.delete.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
