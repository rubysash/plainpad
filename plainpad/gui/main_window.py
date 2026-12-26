"""The main window: layout and signal wiring, no business logic.

MainWindow owns the sidebar, the tab area, the menu actions, and the
status bar, and connects widget signals to the command objects that act
on them: NoteCommands opens and saves notes, TreeCommands creates,
renames, moves and deletes, LocationCommands runs the tree's right-click
menu, ClipboardCommands pastes and copies, NormalizeCommands cleans a
selection, ExportCommands and ImportCommands export and import,
DataFolderCommands runs Settings > Data Folder, ImageCleanup trashes
unused images, FocusedEdit sends Cut, Copy and Paste to the focused box,
ThemeSwitcher applies themes, and HelpCommands opens the Help menu.
EditAvailability keeps Undo, Redo, and Normalize enabled only when they
can act.
"""

from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QMainWindow, QSplitter

from plainpad.config import (
    APP_NAME,
    CODE_COPIED_TEXT,
    FIRST_RUN_THEME,
    LINK_COPIED_TEXT,
    QUIT_UNSAVED_QUESTION,
    QUIT_UNSAVED_TITLE,
)
from plainpad.desktop_launch import DesktopLauncher
from plainpad.gui.actions import Actions, build_tree_menu, populate_menu_bar
from plainpad.gui.button_row import install_button_row
from plainpad.gui.clipboard_commands import ClipboardCommands
from plainpad.gui.dialogs import confirm
from plainpad.gui.data_folder_commands import DataFolderCommands
from plainpad.gui.edit_availability import EditAvailability
from plainpad.gui.export_commands import ExportCommands
from plainpad.gui.focused_edit import FocusedEdit
from plainpad.gui.help_commands import HelpCommands
from plainpad.gui.image_cleanup import ImageCleanup
from plainpad.gui.import_commands import ImportCommands
from plainpad.gui.location_commands import LocationCommands
from plainpad.gui.normalize_commands import NormalizeCommands
from plainpad.gui.note_commands import NoteCommands
from plainpad.gui.png_copies import png_copy
from plainpad.gui.restart import restart_application
from plainpad.gui.session import SessionMemory
from plainpad.gui.sidebar import Sidebar
from plainpad.gui.tab_area import TabArea
from plainpad.gui.theme_switcher import ThemeSwitcher
from plainpad.gui.tree_commands import TreeCommands
from plainpad.library import Library
from plainpad.render import MarkdownRenderer
from plainpad.text_normalize import TextNormalizer
from plainpad.theme_store import ThemeStore


class MainWindow(QMainWindow):
    """Top-level window that connects every widget to the Library."""

    def __init__(
        self,
        library: Library,
        themes: ThemeStore,
        launcher: DesktopLauncher,
    ) -> None:
        """Build the widgets, connect them, and restore the last session."""
        super().__init__()
        self._library = library
        self._session = SessionMemory()
        self._theme = ThemeSwitcher(themes, self._session, self)
        self.build_layout()
        self._actions = Actions(
            self, themes.themes(), launcher.file_browser_label()
        )
        populate_menu_bar(self.menuBar(), self._actions)
        install_button_row(
            self, self._actions, self.menuBar().isNativeMenuBar()
        )
        tree, editor = self._sidebar.tree, self._tabs.editor
        self._notes = NoteCommands(library, self._tabs, self)
        self._commands = TreeCommands(library, tree, editor, self)
        self._clipboard = ClipboardCommands(library, editor, self)
        self._exports = ExportCommands(library, tree, self._tabs, self)
        self._imports = ImportCommands(library, editor, self)
        self._data_folder = DataFolderCommands(
            library, self._tabs, self._session, launcher, self,
            lambda: restart_application(self),
        )
        self._normalize = NormalizeCommands(editor, TextNormalizer(), self)
        self._help = HelpCommands(self)
        self._cleanup = ImageCleanup(library, self._tabs, self)
        self._focused = FocusedEdit(self._tabs.preview)
        self._availability = EditAvailability(editor, self._actions)
        self._locations = LocationCommands(
            library, tree, build_tree_menu(self, self._actions, launcher),
            launcher,
        )
        self.connect_actions()
        self.connect_widgets()
        self._theme.switch(self._session.theme() or FIRST_RUN_THEME)
        self.refresh_tree()
        self.restore_session()

    # --- Construction ----------------------------------------------------

    def build_layout(self) -> None:
        """Create the splitter with the sidebar left and the tabs right."""
        self._sidebar = Sidebar(self)
        self._tabs = TabArea(
            MarkdownRenderer(),
            self._theme.preview_css,
            self._library.notes_folder(),
            lambda page: self._library.view_page(page, png_copy),
            self,
        )
        self._splitter = QSplitter(self)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.addWidget(self._sidebar)
        self._splitter.addWidget(self._tabs)
        self.setCentralWidget(self._splitter)
        self.statusBar()

    def connect_actions(self) -> None:
        """Connect each menu action to the slot that carries it out."""
        actions, tabs, places = self._actions, self._tabs, self._locations
        # Undo and Redo always act on the note; the search box handles
        # its own Ctrl+Z while it has focus.
        slots = {
            actions.new_note: self._commands.create_note,
            actions.new_category: self._commands.create_category,
            actions.rename: self._commands.rename_selected,
            actions.delete: self._commands.delete_selected,
            actions.save_now: tabs.flush_pending_saves,
            actions.export_pdf: self._exports.export_pdf,
            actions.export_docx: self._exports.export_docx,
            actions.import_folder: self._imports.run,
            actions.data_folder: self._data_folder.open_dialog,
            actions.clean_up_images: self._cleanup.run,
            actions.exit: self.close,
            actions.undo: tabs.editor.undo,
            actions.redo: tabs.editor.redo,
            actions.copy_note_rich: self._clipboard.copy_note_as_rich_text,
            actions.paste_formatted: self._clipboard.paste_formatted,
            actions.normalize: self._normalize.normalize_selection,
            actions.find: self._sidebar.focus_search,
            actions.show_edit_tab: tabs.show_edit_tab,
            actions.show_view_tab: tabs.show_view_tab,
            actions.toggle_edit_and_view: tabs.toggle_edit_and_view,
            actions.shortcuts: self._help.show_shortcuts,
            actions.images_help: self._help.show_images_help,
            actions.about: self._help.show_about,
            actions.show_in_file_browser: places.show_in_file_browser,
            actions.open_terminal_here: places.open_terminal,
            actions.open_command_prompt_here: places.open_command_prompt,
            actions.open_powershell_here: places.open_powershell,
        }
        for action, slot in slots.items():
            action.triggered.connect(slot)
        # Del only applies while the tree has focus; see Actions.
        self._sidebar.tree.addAction(actions.delete)
        edit_methods = {
            actions.cut: "cut",
            actions.copy: "copy",
            actions.paste: "paste",
            actions.select_all: "selectAll",
        }
        for action, method in edit_methods.items():
            action.triggered.connect(
                lambda _checked=False, name=method: self._focused.run(name)
            )
        for name, action in actions.themes.items():
            action.triggered.connect(
                lambda _checked=False, theme=name: self._theme.switch(theme)
            )

    def connect_widgets(self) -> None:
        """Connect widget and command signals to the slots they drive."""
        tree, preview, show = (
            self._sidebar.tree, self._tabs.preview,
            self.statusBar().showMessage,
        )
        tree.note_selected.connect(self._notes.open_note)
        tree.note_browsed.connect(self._notes.browse_note)
        tree.note_moved.connect(self._commands.move_note)
        tree.note_renamed.connect(self._commands.apply_note_rename)
        tree.category_renamed.connect(self._commands.apply_category_rename)
        tree.customContextMenuRequested.connect(self._locations.show_menu)
        self._sidebar.search_requested.connect(self.run_search)
        self._tabs.editor.save_due.connect(self._notes.save_note)
        self._tabs.editor.images_offered.connect(
            self._clipboard.insert_images
        )
        self._tabs.currentChanged.connect(self._availability.refresh)
        preview.code_copied.connect(lambda: show(CODE_COPIED_TEXT))
        preview.link_copied.connect(lambda: show(LINK_COPIED_TEXT))
        preview.selection_copied.connect(
            self._clipboard.replace_selection_copy
        )
        preview.image_copy_requested.connect(self._clipboard.copy_image)
        self._notes.note_loaded.connect(self.update_title)
        self._commands.note_created.connect(self.open_new_note)
        self._theme.theme_changed.connect(self.show_theme)
        for changes_tree in (self._imports, self._commands):
            changes_tree.tree_changed.connect(self.refresh_tree)
        for reporter in (
            self._notes, self._clipboard, self._normalize, self._exports,
            self._imports, self._commands, self._locations, self._help,
            self._cleanup,
        ):
            reporter.status_message.connect(show)

    # --- Slots -----------------------------------------------------------

    def open_new_note(self, name: str) -> None:
        """Show a just-created note, clearing any search that hides it."""
        self._sidebar.clear_search()
        self.refresh_tree()
        self._sidebar.tree.select_note(name)
        self._notes.open_note(name)
        self._tabs.editor.move_cursor_to_end()
        self._tabs.editor.setFocus()

    def show_theme(self, name: str) -> None:
        """Tick the theme just applied and re-render the View tab in it."""
        self._actions.themes[name].setChecked(True)
        self._tabs.refresh_view()

    def run_search(self, query: str) -> None:
        """Flush pending text, then filter the tree; empty clears it."""
        self._tabs.flush_pending_saves()
        if query:
            self._sidebar.tree.apply_filter(self._library.search(query))
        else:
            self._sidebar.tree.clear_filter()

    # --- Housekeeping ----------------------------------------------------

    def refresh_tree(self) -> None:
        """Rebuild the sidebar tree from the Library, keeping any search."""
        self._sidebar.tree.populate(self._library.listings())
        self.run_search(self._sidebar.current_query())
        self.update_title()

    def update_title(self) -> None:
        """Show the open note's name in the window title."""
        name = self._tabs.editor.current_note_name()
        self.setWindowTitle(f"{name} - {APP_NAME}" if name else APP_NAME)

    def restore_session(self) -> None:
        """Restore window size, splitter position, and the last open note."""
        self._session.restore_layout(self, self._splitter)
        name = self._session.last_note()
        if name is not None and self._library.note_exists(name):
            self._sidebar.tree.select_note(name)
            self._notes.open_note(name)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Flush pending saves and remember the session before closing.

        If something still could not be saved, ask before quitting, since
        closing would lose that text.
        """
        self._tabs.flush_pending_saves()
        if self._tabs.has_unsaved_changes() and not confirm(
            self, QUIT_UNSAVED_TITLE, QUIT_UNSAVED_QUESTION
        ):
            event.ignore()
            return
        self._session.save(
            self, self._splitter, self._tabs.editor.current_note_name()
        )
        super().closeEvent(event)
