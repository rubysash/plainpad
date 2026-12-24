"""The summary shown after importing a folder of markdown."""

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from plainpad.config import (
    IMPORT_SUMMARY_CANCELLED,
    IMPORT_SUMMARY_CATEGORY,
    IMPORT_SUMMARY_CONVERTED,
    IMPORT_SUMMARY_FAILED,
    IMPORT_SUMMARY_FAILED_ITEM,
    IMPORT_SUMMARY_IMAGES,
    IMPORT_SUMMARY_IMPORTED,
    IMPORT_SUMMARY_LEFT,
    IMPORT_SUMMARY_LEFT_ITEM,
    IMPORT_SUMMARY_NO_FRONTMATTER,
    IMPORT_SUMMARY_PATH_ITEM,
    IMPORT_SUMMARY_SIZE,
    IMPORT_SUMMARY_SKIPPED,
    IMPORT_SUMMARY_TITLE,
)
from plainpad.models import ImportReport


def summary_text(report: ImportReport) -> str:
    """Return the report as lines, leaving out each empty section."""
    count = sum(len(names) for names in report.imported.values())
    lines = [IMPORT_SUMMARY_IMPORTED.format(n=count)]
    for category, names in report.imported.items():
        lines.append(
            IMPORT_SUMMARY_CATEGORY.format(
                category=category, names=", ".join(names)
            )
        )
    if report.images_copied:
        lines.append(IMPORT_SUMMARY_IMAGES.format(n=report.images_copied))
    if report.images_left:
        lines.append(IMPORT_SUMMARY_LEFT.format(n=len(report.images_left)))
        lines += [
            IMPORT_SUMMARY_LEFT_ITEM.format(note=note, address=address)
            for note, address in report.images_left
        ]
    for template, paths in (
        (IMPORT_SUMMARY_SKIPPED, report.already_imported),
        (IMPORT_SUMMARY_CONVERTED, report.converted),
        (IMPORT_SUMMARY_NO_FRONTMATTER, report.without_frontmatter),
    ):
        if paths:
            lines.append(template.format(n=len(paths)))
            lines += [
                IMPORT_SUMMARY_PATH_ITEM.format(path=path) for path in paths
            ]
    if report.failed:
        lines.append(IMPORT_SUMMARY_FAILED.format(n=len(report.failed)))
        lines += [
            IMPORT_SUMMARY_FAILED_ITEM.format(path=path, reason=reason)
            for path, reason in report.failed
        ]
    if report.cancelled:
        lines.append(IMPORT_SUMMARY_CANCELLED)
    return "\n".join(lines)


class ImportSummaryDialog(QDialog):
    """A read-only box showing what an import did."""

    def __init__(self, parent: QWidget, report: ImportReport) -> None:
        """Show ``summary_text(report)`` with a Close button."""
        super().__init__(parent)
        self.setWindowTitle(IMPORT_SUMMARY_TITLE)
        self.resize(*IMPORT_SUMMARY_SIZE)
        self._box = QPlainTextEdit(summary_text(report), self)
        self._box.setReadOnly(True)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self._box)
        layout.addWidget(buttons)

    def text(self) -> str:
        """Return the text being shown."""
        return self._box.toPlainText()
