from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMenu


class ArtistMenu(QMenu):
    play_requested = Signal(str)

    shuffle_requested = Signal(str)
    add_requested = Signal(str, str)
    new_requested = Signal(str)

    def __init__(self, artist_id, playlists, parent = None):
        super().__init__(parent)

        self.artist_id = artist_id

        play_action = self.addAction("Play All Songs")
        play_action.triggered.connect(lambda checked = False: self.play_requested.emit(self.artist_id))

        shuffle_action = self.addAction("Play All Shuffled")
        shuffle_action.triggered.connect(lambda checked = False: self.shuffle_requested.emit(self.artist_id))

        playlist_menu = self.addMenu("Add to Playlist")
        for playlist in playlists:
            playlist_button = playlist_menu.addAction(playlist[1])
            playlist_button.triggered.connect(lambda checked = False, name = playlist[1]: self.add_requested.emit(self.artist_id, name))

        new_action = playlist_menu.addAction("<New Playlist>")
        new_action.triggered.connect(lambda checked = False: self.new_requested.emit(self.artist_id))
