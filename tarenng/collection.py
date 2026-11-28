import logging
import re
from logging import Logger
from pathlib import Path

import bs4
from mutagen import MutagenError
from mutagen.mp4 import MP4

from .config import Config
from .defines import Defines
from .episode import Episode
from .episode_list import EpisodeList
from .episode_state import EpisodeState
from .fstool import FSTool
from .movie import Movie
from .movie_list import MovieList
from .parser import Parser
from .trash import Trash


class Collection:
    ############################################################################
    def __init__(self, config: Config) -> None:
        self._config: Config = config
        self._logger: Logger = logging.getLogger(f"{__package__}.{self.__class__.__name__}")
        self._episodelist: EpisodeList = EpisodeList(config)
        self._movielist: MovieList = MovieList(config)
        self._fstool: FSTool = FSTool(config)
        self._parser: Parser = Parser(config)
        self._trash: Trash = Trash(config)

    ############################################################################
    def ensure_folders(self, collection_root: Path) -> bool:
        # Check for existence of root folder
        if not collection_root.exists():
            return False
        # Ensure all required folders exists
        for folder in Defines.FOLDER_LIST_ALL:
            folder_path: Path = collection_root / folder
            if not self._fstool.ensure_folder(folder_path):
                self._logger.error(f"Collection-folder [{folder_path}] does not exist and cannot be created!")
                return False
        # Mark some folders with .ignore file to exclude from e. g. Jellyfin
        for ignore_folder in Defines.FOLDER_LIST_IGNORE:
            ignore_folder_file: Path = collection_root / ignore_folder / Defines.FILE_IGNORE
            ignore_folder_file.touch(exist_ok=True)
            if not ignore_folder_file.exists():
                self._logger.error(f"Collection-ignore-file [{ignore_folder_file}] does not exist and could not be created!")
                return False
        return True

    ############################################################################
    def build_episode_list_from_html(self, htmldata: str) -> bool:
        result: bool = False
        try:
            # Ensure empty episode list
            self._episodelist.list_initialize()
            # Get list of table rows of html page
            episodes_raw: list[bs4.element.Tag] = self._parser.get_episode_table_rows(htmldata)
            for episode_raw in episodes_raw:
                # Parse html table row to Episode
                episode: Episode | None = self._parser.get_episode_from_table_row(episode_raw)
                if episode is not None:
                    # Add episode
                    self._episodelist.list_element_add(episode)
            result = True
        except Exception as ex:
            self._logger.exception(f"Exception: [{ex}]")
        return result

    ############################################################################
    def build_movie_list_from_folders(self, collection_root: Path) -> bool:
        result: bool = False
        try:
            for episode_state, folder_path in Defines.FOLDER_LIST_MOVIE.items():
                self._logger.debug(f"Working on folder [{folder_path}]")
                movielist: list[Movie] = self._fstool.get_movies((collection_root / folder_path), episode_state)
                self._movielist.append(movielist)
            result = True
        except Exception as ex:
            self._logger.exception(f"Exception: [{ex}]")
        return result

    ############################################################################
    def write_missing_list(self, collection_root: Path, output_file: Path) -> bool:
        result: bool = False
        try:
            # Read the current state of seen/unseen from disk, downloads are already processed at this point
            existing_ids: set[int] = set()
            for episode_state, folder_path in Defines.FOLDER_LIST_MOVIE.items():
                for movie in self._fstool.get_movies((collection_root / folder_path), episode_state):
                    id_match: re.Match[str] | None = re.match(Defines.RE_EPISODE_ID_FROM_FILENAME, movie.get_filename())
                    if id_match is not None:
                        existing_ids.add(int(id_match.group("episodeid")))
            missing: list[Episode] = [episode for episode in self._episodelist.get_episode_list() if episode.get_episodeid() not in existing_ids]
            output_file.write_text("".join(f"{episode}\n" for episode in missing), encoding="utf-8")
            self._logger.info(f"Missing [{len(missing)}] episodes written to [{output_file}]")
            result = True
        except Exception as ex:
            self._logger.exception(f"Exception: [{ex}]")
        return result

    ############################################################################
    def get_number_of_episodes(self) -> int:
        return self._episodelist.get_number_of_episodes()

    ############################################################################
    def fix_collection_naming(self, collection_root: Path) -> bool:
        result: bool = False
        try:
            for movie in self._movielist.get_movie_list():
                if movie.get_episodestate() == EpisodeState.ES_TRASHED:
                    continue
                episode_from_movie: Episode = self._parser.get_episode_from_movie(movie)
                episodeid: int | None = episode_from_movie.get_episodeid()
                if episodeid is None:
                    self._logger.warning(f"Invalid episode number [{movie}]")
                    continue
                episode: Episode | None = self._episodelist.get_episode_by_id(episodeid)
                if episode is None:
                    self._logger.warning(f"Episode with number [{episode_from_movie._episodeid}] not found")
                    continue
                if not episode == episode_from_movie:
                    folder: Path = Defines.FOLDER_LIST_MOVIE[movie.get_episodestate()]
                    path_src: Path = collection_root / folder / movie.get_filename()
                    path_dst: Path = collection_root / folder / str(episode)
                    self._logger.info(f"rename [{path_src}] to [{path_dst}]")
                    path_src.rename(path_dst)
            result = True
        except Exception as ex:
            self._logger.exception(f"Exception: [{ex}]")
        return result

    ############################################################################
    def has_downloads(self, collection_root: Path) -> bool:
        folder2check: Path = collection_root / Defines.FOLDER_NAME_DOWNLOADS
        excludelist: list[str] = [Defines.FILE_IGNORE.name]
        result: bool = self._fstool.has_files_in_folder(folder2check, excludelist)
        return result

    ############################################################################
    def initialize_list_episodes(self) -> None:
        self._episodelist.list_initialize()

    ############################################################################
    def initialize_list_movies(self) -> None:
        self._movielist.list_initialize()

    ############################################################################
    def rename_process(self, collection_root: Path) -> None:
        downloads: list[Movie] = self._fstool.get_downloads(collection_root)
        for download in downloads:
            moviename: str = download.get_filename()
            path_src: Path = collection_root / Defines.FOLDER_NAME_DOWNLOADS / moviename
            if not path_src.is_file():
                self._logger.debug(f"Download [{path_src}] was already processed, skipping")
                continue
            episode: Episode | None = self._episodelist.get_episode_by_filename(moviename)
            if episode is None:
                self._logger.warning(f"No episode found for [{download}], ignoring")
                continue
            self._logger.debug(f"Found [{episode}] for [{download}]")
            # Rename downloaded file to new scheme
            path_dst: Path = collection_root / Defines.FOLDER_NAME_DOWNLOADS / str(episode)
            if path_src != path_dst and path_dst.exists():
                movie_dst: Movie = Movie(path_dst, EpisodeState.ES_DOWNLOADED)
                if download.get_filesize() > movie_dst.get_filesize():
                    self._trash.trash(collection_root, movie_dst)
                else:
                    self._trash.trash(collection_root, download)
                    continue
            if path_src != path_dst:
                path_src.rename(path_dst)
            if not path_dst.exists():
                self._logger.error(f"Failure during rename of [{path_src}]")
                continue
            try:
                mp4_file: MP4 = MP4(path_dst)
                if mp4_file.tags is not None:
                    mp4_file.delete()
                    self._logger.info(f"Removed metadata from [{path_dst}]")
            except (MutagenError, OSError):
                self._logger.exception(f"Failed to remove metadata from [{path_dst}]")
                raise
            movie: Movie | None = None
            for episode_state, folder in Defines.FOLDER_LIST_MOVIE.items():
                existing_movie: Path = collection_root / folder / str(episode)
                if existing_movie.is_file():
                    movie = Movie(existing_movie, episode_state)
                    break
            path_src = collection_root / Defines.FOLDER_NAME_DOWNLOADS / str(episode)
            if movie is None:
                # Movie not in collection, move to unseen
                path_dst = collection_root / Defines.FOLDER_NAME_UNSEEN / str(episode)
                self._logger.info(f"Move download to [{path_dst}]")
                path_src.rename(path_dst)
                if not path_dst.exists():
                    self._logger.error(f"Failure during rename of [{path_src}]")
            else:
                if download.get_filesize() > movie.get_filesize():
                    path_dst: Path = collection_root / Defines.FOLDER_LIST_MOVIE[movie.get_episodestate()] / str(episode)
                    self._trash.trash(collection_root, movie)
                    self._logger.info(f"Move download to [{path_dst}]")
                    path_src.rename(path_dst)
                    if not path_dst.exists():
                        self._logger.error(f"Failure during rename of [{path_src}]")
                else:
                    trashfile: Movie = Movie(path_src, EpisodeState.ES_DOWNLOADED)
                    self._trash.trash(collection_root, trashfile)
