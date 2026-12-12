import os

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QPushButton, QScrollArea, QVBoxLayout, QWidget

from ui.components.artist_button import ArtistButton
from ui.components.playlist_button import PlaylistButton

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
assets_path = os.path.join(base_dir, "assets")
icons_path = os.path.join(assets_path, "icons")

class LeftSideBar(QScrollArea):
    artist_selected = Signal(str)
    artist_play_requested = Signal(str)
    artist_shuffle_requested = Signal(str)
    artist_add_to_playlist_requested = Signal(str, str)
    artist_new_playlist_requested = Signal(str)
    playlist_selected = Signal(str)
    playlist_play_requested = Signal(str)
    playlist_shuffle_requested = Signal(str)
    new_playlist_requested = Signal()
    playlist_delete_requested = Signal(str)


    def __init__(self, parent = None):
        super().__init__(parent)

        self.setWidgetResizable(True)

        self.sidebar_widget = QWidget()
        self.sidebar_widget.setObjectName("leftSideBarContent")
        self.outer_layout = QVBoxLayout(self.sidebar_widget)

        self.artist_button = QPushButton("Artists")
        self.artist_button.setObjectName("leftSideBarButton")
        self.artist_button.setIconSize(QSize(14, 14))
        self._set_dropdown_icon(self.artist_button, False)
        self.artist_button.clicked.connect(self.toggle_artists)

        self.artist_content = QWidget()
        self.artist_layout = QVBoxLayout(self.artist_content)

        self.artist_content.setVisible(False)

        self.outer_layout.addWidget(self.artist_button)
        self.outer_layout.addWidget(self.artist_content)

        self.playlist_button = QPushButton("Playlists")
        self.playlist_button.setObjectName("leftSideBarButton")
        self.playlist_button.setIconSize(QSize(14, 14))
        self._set_dropdown_icon(self.playlist_button, False)
        self.playlist_button.clicked.connect(self.toggle_playlists)

        self.playlist_content = QWidget()
        self.playlist_layout = QVBoxLayout(self.playlist_content)

        self.playlist_content.setVisible(False)

        self.outer_layout.addWidget(self.playlist_button)
        self.outer_layout.addWidget(self.playlist_content)

        self.outer_layout.addStretch()

        self.setWidget(self.sidebar_widget)

    def _set_dropdown_icon(self, button, is_open):
        icon_name = "dropdown_open_icon.svg" if is_open else "dropdown_closed_icon.svg"
        button.setIcon(QIcon(os.path.join(icons_path, icon_name)))

    def toggle_artists(self):
        self.artist_content.setVisible(not self.artist_content.isVisible())
        self._set_dropdown_icon(self.artist_button, self.artist_content.isVisible())

    def toggle_playlists(self):
        self.playlist_content.setVisible(not self.playlist_content.isVisible())
        self._set_dropdown_icon(self.playlist_button, self.playlist_content.isVisible())

    def populate_artists(self, artists, playlists):
        for i in reversed(range(self.artist_layout.count())):
            widget = self.artist_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()

        all_artists_button = ArtistButton(playlists = playlists, name = "All Artists", artist_id = "all")
        all_artists_button.setObjectName("leftSideBarButton")
        all_artists_button.artist_selected.connect(lambda artist_id = "all": self.artist_selected.emit(artist_id))
        all_artists_button.artist_play_requested.connect(lambda artist_id = "all": self.artist_play_requested.emit(artist_id))
        all_artists_button.artist_shuffle_requested.connect(lambda artist_id = "all": self.artist_shuffle_requested.emit(artist_id))

        self.artist_layout.addWidget(all_artists_button, alignment = Qt.AlignLeft)

        for artist in artists:
            button = ArtistButton(playlists = playlists, name = artist[1], artist_id = artist[0])
            button.setObjectName("leftSideBarButton")
            button.artist_selected.connect(lambda artist_id = artist[0]: self.artist_selected.emit(artist_id))
            button.artist_play_requested.connect(lambda artist_id = artist[0]: self.artist_play_requested.emit(artist_id))
            button.artist_shuffle_requested.connect(lambda artist_id = artist[0]: self.artist_shuffle_requested.emit(artist_id))
            button.add_to_playlist_requested.connect(lambda playlist_name, artist_id = artist[0]: self.artist_add_to_playlist_requested.emit(artist_id, playlist_name))
            button.new_playlist_requested.connect(lambda artist_id = artist[0]: self.artist_new_playlist_requested.emit(artist_id))

            self.artist_layout.addWidget(button, alignment = Qt.AlignLeft)

        self.artist_layout.addStretch()

    def populate_playlists(self, playlists):
        while self.playlist_layout.count():
            item = self.playlist_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        for playlist in playlists:
            button = PlaylistButton(playlist[0], playlist[1])
            button.setObjectName("leftSideBarButton")
            button.playlist_selected.connect(lambda playlist_id = playlist[0]: self.playlist_selected.emit(playlist_id))
            button.playlist_play_requested.connect(lambda playlist_id = playlist[0]: self.playlist_play_requested.emit(playlist_id))
            button.playlist_shuffle_requested.connect(lambda playlist_id = playlist[0]: self.playlist_shuffle_requested.emit(playlist_id))
            button.playlist_delete_requested.connect(lambda playlist_id = playlist[0]: self.playlist_delete_requested.emit(playlist_id))

            self.playlist_layout.addWidget(button, alignment = Qt.AlignLeft)

        new_playlist_button = QPushButton("<New Playlist>")
        new_playlist_button.setObjectName("leftSideBarButton")
        self.playlist_layout.addWidget(new_playlist_button, alignment = Qt.AlignLeft)
        new_playlist_button.clicked.connect(lambda checked = False: self.new_playlist_requested.emit())

        self.playlist_layout.addStretch()

