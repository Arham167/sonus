from PySide6.QtCore import Signal
from PySide6.QtWidgets import QMenu


class PlaylistMenu(QMenu):
    play_requested = Signal(str)
    shuffle_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, playlist_id, parent = None):
        super().__init__(parent)

        self.playlist_id = playlist_id

        play_action = self.addAction("Play All Songs")
        play_action.triggered.connect(lambda checked = False: self.play_requested.emit(self.playlist_id))

        shuffle_action = self.addAction("Play All Shuffled")
        shuffle_action.triggered.connect(lambda checked = False: self.shuffle_requested.emit(self.playlist_id))

        delete_action = self.addAction("Delete Playlist")
        delete_action.triggered.connect(lambda checked = False: self.delete_requested.emit(self.playlist_id))
