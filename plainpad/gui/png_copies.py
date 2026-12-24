"""PNG copies of pictures the browser engine, mail or Word cannot show."""

from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QImage

from plainpad.config import DOCX_FALLBACK_IMAGE_FORMAT


def png_copy(data: bytes) -> bytes | None:
    """Return a PNG copy of a picture, or None if Qt cannot read it.

    Only the copy is converted; the stored image keeps its own bytes.
    An animated picture keeps its first frame.
    """
    image = QImage.fromData(data)
    if image.isNull():
        return None
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, DOCX_FALLBACK_IMAGE_FORMAT):
        return None
    return bytes(buffer.data())
