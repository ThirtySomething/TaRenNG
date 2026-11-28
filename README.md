# TaRenNG

Based on my experiences with the origin [TaRen][url_taren] and the AI crap I'm highly motivated to do a complete rewrite. Of course with some new ideas. And with support of AI for minor parts.

## The process

- Startup the program
- Check, if the movie collection folder exists (see config option "app"/"collection_root"). If the folder does not exist, abort the program.
- Ensure required infrastructure folders exists. Try to create them if they do not exist (see `tarenng/collection.py`).
- Mark all folders except the `unseen` folder with `.ignore` file - this folders excluded from [Jellyfin's][url_jellyfin] search index.
- Remove Mutagen-supported embedded metadata tags from downloaded MP4 files after renaming them to the canonical Tatort filename. Non-standard MP4 metadata may remain.

## One-time metadata cleanup

Run `strip_metadata.py` with the collection root to scan MP4 files recursively. It defaults to a dry-run and reports which supported metadata tags would be removed:

```powershell
python strip_metadata.py "V:\Tatort"
```

After reviewing the dry-run, add `--apply` to remove the tags:

```powershell
python strip_metadata.py "V:\Tatort" --apply
```

## The config options

The configuration is stored in `tarenng.json` next to the application. The file is
created automatically on first startup.

### `APP`

| Option            | Default                                                                         | Description                                                                                          |
| ----------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `cache_age`       | `6`                                                                             | Maximum age of the web cache in days before it is refreshed.                                         |
| `cache_file`      | `<application directory>/collection/tarenng.html`                               | Path to the cached scraper response. The list of missing episodes is written to `tarenng_missing.txt` in the same folder. |
| `collection_root` | `<application directory>/collection`                                            | Root directory containing the movie collection. The program aborts if this directory does not exist. |
| `scraper_agent`   | `TaRenNG/0.0 (https://github.com/ThirtySomething/TaRenNG/) generic-library/0.0` | User-agent string sent when retrieving scraper data.                                                 |
| `scraper_source`  | `https://de.wikipedia.org/wiki/Liste_der_Tatort-Folgen`                         | URL used as the scraper source.                                                                      |
| `trash_age`       | `6`                                                                             | Maximum age of items in the trash folder before they are cleaned up.                                 |

### `LOGGING`

| Option     | Default | Description                                                                                   |
| ---------- | ------- | --------------------------------------------------------------------------------------------- |
| `loglevel` | `info`  | Logging level used by the application logger, such as `debug`, `info`, `warning`, or `error`. |

Example:

```json
{
  "APP": {
    "cache_age": 6,
    "cache_file": "V:\\Tatort\\tarenng.html",
    "collection_root": "V:\\Tatort",
    "scraper_agent": "TaRenNG/0.0 (https://github.com/ThirtySomething/TaRenNG/) generic-library/0.0",
    "scraper_source": "https://de.wikipedia.org/wiki/Liste_der_Tatort-Folgen",
    "trash_age": 6
  },
  "LOGGING": {
    "loglevel": "info"
  }
}
```

[url_jellyfin]: https://jellyfin.org/
[url_taren]: https://www.github.com/ThirtySomething/TaRen
