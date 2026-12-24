"""Finds the picture an imported note's address points at and stores it."""

from pathlib import Path
from pathlib import PureWindowsPath
from urllib.parse import unquote, urlsplit

from plainpad import config
from plainpad.image_links import image_address_for
from plainpad.image_sources import ImageSourceError, ImageSourceReader
from plainpad.images import ImageFormatError, ImageStore

_DATA_SCHEME = "data"


class ImportedImages:
    """Turns image addresses found in imported notes into stored images."""

    def __init__(
        self,
        images: ImageStore,
        sources: ImageSourceReader,
        static_folder: Path | None,
        download_web: bool,
    ) -> None:
        """Remember where pictures are stored, read, and looked up."""
        self._images = images
        self._sources = sources
        self._static = static_folder
        self._download_web = download_web
        self._cache: dict[str, str | None] = {}
        self._copied: set[str] = set()

    @property
    def copied(self) -> set[str]:
        """Names of the stored images this import used."""
        return set(self._copied)

    def address_for(self, address: str, note_folder: Path) -> str | None:
        """The stored address for ``address``, or None to leave it as is."""
        try:
            key = self._key_for(address, note_folder)
        except ValueError:
            return None
        if key is None:
            return None
        if key not in self._cache:
            self._cache[key] = self._store(key)
        return self._cache[key]

    def _key_for(self, address: str, note_folder: Path) -> str | None:
        """What to read for an address: an address to fetch, or None."""
        address = address.strip()
        scheme = urlsplit(address).scheme.lower()
        if address.startswith(config.IMPORT_PROTOCOL_RELATIVE_PREFIX):
            # A bare URL in a frontmatter array is offered as its "//..."
            # tail; replacing that would leave a stray "https:" behind.
            return None
        if scheme in config.IMAGE_FETCH_SCHEMES:
            return address if self._download_web else None
        if scheme == _DATA_SCHEME:
            return address
        if len(scheme) > 1:
            return None
        path = self._local_path(address, note_folder)
        return path.as_uri() if path else None

    @staticmethod
    def _is_foreign(relative: str) -> bool:
        """Whether a path names a drive or network share.

        Reading a UNC path makes Windows contact that server, which can
        leak credentials when the folder is not trusted.
        """
        bare = relative.lstrip("/")
        return bool(
            PureWindowsPath(bare).drive or bare.startswith("\\")
            or relative.startswith("\\"))

    def _local_path(self, address: str, note_folder: Path) -> Path | None:
        """The existing file a local address names, if any."""
        relative = unquote(address.split("#")[0].split("?")[0])
        try:
            if self._is_foreign(relative):
                return None
            if relative.startswith("/"):
                places = [self._static]
                relative = relative.lstrip("/")
            else:
                places = [note_folder, self._static]
            for place in places:
                if place is not None and relative:
                    path = place / relative
                    if path.is_file():
                        return path
        except (OSError, ValueError):
            pass
        return None

    def _store(self, key: str) -> str | None:
        """Read the picture at ``key`` and keep it, or give None."""
        try:
            data = self._sources.read(key)
            suffix = Path(unquote(urlsplit(key).path)).suffix
            name = self._images.add(data, suffix)
        except (ImageSourceError, ImageFormatError, OSError, ValueError):
            return None
        self._copied.add(name)
        return image_address_for(name)
