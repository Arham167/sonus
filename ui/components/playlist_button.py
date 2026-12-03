from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton

from ui.components.playlist_menu import PlaylistMenu


class PlaylistButton(QPushButton):
    playlist_selected = Signal(str)
    playlist_play_requested = Signal(str)
    playlist_shuffle_requested = Signal(str)
    playlist_delete_requested = Signal(str)

    def __init__(self, playlist_id, name, parent = None):
        super().__init__(name, parent)
        self.playlist_id = playlist_id

        self.clicked.connect(lambda checked = False: self.playlist_selected.emit(self.playlist_id))
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_playlist_menu)

    def show_playlist_menu(self, position):
        menu = PlaylistMenu(self.playlist_id, self)

        menu.play_requested.connect(self.handle_play)
        menu.shuffle_requested.connect(self.handle_shuffle)
        menu.delete_requested.connect(self.handle_delete)

        menu.exec(self.mapToGlobal(position))

    def handle_play(self, playlist_id):
        self.playlist_play_requested.emit(playlist_id)

    def handle_shuffle(self, playlist_id):
        self.playlist_shuffle_requested.emit(playlist_id)

    def handle_delete(self, playlist_id):
        self.playlist_delete_requested.emit(playlist_id)

    def mouseDoubleClickEvent(self, event):
        self.playlist_play_requested.emit(self.playlist_id)
        super().mouseDoubleClickEvent(event)
