from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton

from ui.components.artist_menu import ArtistMenu


class ArtistButton(QPushButton):
    artist_selected = Signal(str)
    artist_play_requested = Signal(str)
    artist_shuffle_requested = Signal(str)
    new_playlist_requested = Signal(str)
    add_to_playlist_requested = Signal(str, str)

    def __init__(self, playlists = "", name = "", artist_id = "", parent = None):
        super().__init__(name, parent)
        self.artist_id = artist_id
        self.playlists = playlists

        self.clicked.connect(lambda checked = False: self.artist_selected.emit(self.artist_id))
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_artist_menu)

    def show_artist_menu(self, position):
        menu = ArtistMenu(self.artist_id, self.playlists, self)

        menu.play_requested.connect(self.handle_play)
        menu.shuffle_requested.connect(self.handle_shuffle)
        menu.new_requested.connect(self.new_playlist)
        menu.add_requested.connect(self.add_to_playlist)

        menu.exec(self.mapToGlobal(position))

    def handle_play(self, artist_id):
        self.artist_play_requested.emit(artist_id)

    def handle_shuffle(self, artist_id):
        self.artist_shuffle_requested.emit(artist_id)

    def new_playlist(self, artist_id):
        self.new_playlist_requested.emit(artist_id)

    def add_to_playlist(self, artist_id, playlist_name):
        self.add_to_playlist_requested.emit(playlist_name, artist_id)

    def mouseDoubleClickEvent(self, event):
        self.artist_play_requested.emit(self.artist_id)
        super().mouseDoubleClickEvent(event)
