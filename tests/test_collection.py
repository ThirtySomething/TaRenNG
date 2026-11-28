import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tarenng.collection import Collection
from tarenng.config import Config
from tarenng.episode import Episode
from tarenng.episode_state import EpisodeState
from tarenng.movie import Movie


class RenameProcessTests(unittest.TestCase):
    def test_metadata_is_removed_after_download_is_renamed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            collection_root = Path(temp_dir)
            downloads = collection_root / "downloads"
            unseen = collection_root / "unseen"
            seen = collection_root / "seen"
            trash = collection_root / ".trash"
            for folder in (downloads, unseen, seen, trash):
                folder.mkdir()

            episode = Episode()
            episode.set_episodeid(1345)
            episode.set_title("Frei wie ein Adler")
            episode.set_commissioners("Grandjean und Ott")
            episode.set_case_number(12)
            episode.set_broadcast_station("SRF")
            episode.set_year(2026)
            source_path = downloads / "1345 wrong name.mp4"
            source_path.write_bytes(b"test video")
            canonical_path = downloads / str(episode)

            collection = Collection(object.__new__(Config))
            collection._episodelist.list_element_add(episode)
            download = Movie(source_path, EpisodeState.ES_DOWNLOADED)

            with patch.object(collection._fstool, "get_downloads", return_value=[download]):
                with patch("tarenng.collection.MP4") as mp4:
                    mp4.return_value.tags = {"\xa9nam": ["old title"]}
                    mp4.return_value.delete.side_effect = lambda: self.assertTrue(canonical_path.is_file())
                    collection.rename_process(collection_root)

            mp4.assert_called_once_with(canonical_path)
            mp4.return_value.delete.assert_called_once_with()
            self.assertTrue((unseen / str(episode)).is_file())


if __name__ == "__main__":
    unittest.main()
