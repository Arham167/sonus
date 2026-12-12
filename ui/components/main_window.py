from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from ui.components.left_sidebar import LeftSideBar
from ui.components.library_view import LibraryView
from ui.components.playback_bar import PlaybackBar
from ui.components.playlist_creation_menu import PlaylistCreationMenu
from ui.components.right_sidebar import RightSideBar
from ui.components.top_bar import TopBar


class MainWindow(QMainWindow):
    artist_selected = Signal(str)
    artist_play = Signal(str)
    artist_shuffle = Signal(str)
    add_artist = Signal(str, str)
    song_selected = Signal(str)
    play_pause = Signal()
    new_playlist = Signal(PlaylistCreationMenu, str)
    new_playlist_with_song = Signal(PlaylistCreationMenu, object, str)
    new_playlist_with_artist = Signal(PlaylistCreationMenu, object, str)
    add_song = Signal(str, str)
    playlist_selected = Signal(str)
    playlist_play = Signal(str)
    playlist_shuffle = Signal(str)
    playlist_delete = Signal(str)

    def __init__(self, screen):
        super().__init__()
        self.setWindowTitle("Sonus")

        self.screen_geometry = screen.availableGeometry()
        _, _, width, height = self.screen_geometry.getRect()
        new_w = int(width * 0.9)
        new_h = int(height * 0.9)

        self.setMinimumSize(new_w, new_h)

        self.container = QWidget()

        outer_layout = QVBoxLayout(self.container)
        inner_layout = QHBoxLayout()
        inner_left_layout = QVBoxLayout()
        inner_mid_layout = QVBoxLayout()
        inner_right_layout = QVBoxLayout()

        self.top_bar = TopBar()
        outer_layout.addWidget(self.top_bar)

        self.left_sidebar = LeftSideBar()
        inner_left_layout.addWidget(self.left_sidebar)
        self.left_sidebar.artist_selected.connect(self.handle_artist_selection)
        self.left_sidebar.artist_play_requested.connect(self.handle_artist_play)
        self.left_sidebar.artist_shuffle_requested.connect(self.handle_artist_shuffle)
        self.left_sidebar.artist_add_to_playlist_requested.connect(self.add_artist_to_playlist)
        self.left_sidebar.artist_new_playlist_requested.connect(self.create_new_playlist_with_artist)
        self.left_sidebar.playlist_selected.connect(self.handle_playlist_selection)
        self.left_sidebar.playlist_play_requested.connect(self.handle_playlist_play)
        self.left_sidebar.playlist_shuffle_requested.connect(self.handle_playlist_shuffle)
        self.left_sidebar.new_playlist_requested.connect(self.create_new_playlist)
        self.left_sidebar.playlist_delete_requested.connect(self.handle_playlist_delete)

        self.library_view = LibraryView()
        inner_mid_layout.addWidget(self.library_view)
        self.library_view.song_selected.connect(self.handle_song_double_click)
        self.library_view.new_playlist.connect(self.create_new_playlist_with_song)
        self.library_view.add_playlist.connect(self.add_song_to_playlist)

        self.right_sidebar = RightSideBar()
        inner_right_layout.addWidget(self.right_sidebar)

        inner_layout.addLayout(inner_left_layout)
        inner_layout.setStretchFactor(inner_left_layout, 1)
        inner_layout.addLayout(inner_mid_layout)
        inner_layout.setStretchFactor(inner_mid_layout, 3)
        inner_layout.addLayout(inner_right_layout)
        inner_layout.setStretchFactor(inner_right_layout, 1)

        outer_layout.addLayout(inner_layout)

        self.playback_bar = PlaybackBar()
        outer_layout.addWidget(self.playback_bar)
        self.playback_bar.play_pause_signal.connect(self.handle_play_pause)

        self.setCentralWidget(self.container)

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() != QEvent.WindowStateChange:
            return

        if event.oldState() & Qt.WindowMaximized and not self.isMaximized():
            size = self.size()
            center_x = self.screen_geometry.x() + (self.screen_geometry.width() - size.width()) // 2
            center_y = self.screen_geometry.y() + (self.screen_geometry.height() - size.height()) // 2
            self.move(center_x, center_y)

    def update_topbar(self, songs_count = 0, artists_count = 0, scanning = False):
        self.top_bar.update_counts(songs_count, artists_count)
        self.top_bar.update_status(scanning)

    def update_left_sidebar(self, playlists, artists = None):
        if artists:
            self.left_sidebar.populate_artists(artists, playlists)

        self.left_sidebar.populate_playlists(playlists)

    def handle_artist_selection(self, artist_id):
        self.artist_selected.emit(artist_id)

    def handle_artist_play(self, artist_id):
        self.artist_play.emit(artist_id)

    def handle_artist_shuffle(self, artist_id):
        self.artist_shuffle.emit(artist_id)

    def update_library_view_single(self, artist, songs, playlists):
        self.library_view.display_songs_from_artist(artist, songs, playlists)

    def update_library_view_all(self, artists, songs, playlists):
        self.library_view.display_all_songs(artists, songs, playlists)

    def handle_song_double_click(self, path):
        self.song_selected.emit(path)

    def update_playback_state(self, is_playing = False):
        self.playback_bar.update_playback_icon(is_playing)

    def handle_play_pause(self):
        self.play_pause.emit()

    def update_playback_label(self, song, artist, feat_artists):
        self.playback_bar.update_playback_label(song, artist, feat_artists)

    def update_seek_bar_duration(self, duration):
        self.playback_bar.update_duration(duration)

    def update_seek_bar_position(self, position):
        self.playback_bar.update_position(position)

    def create_new_playlist(self):
        self.playlist_menu = PlaylistCreationMenu(None, None)
        self.playlist_menu.show()
        self.playlist_menu.new_playlist.connect(lambda song_path, playlist_name: self.new_playlist.emit(self.playlist_menu, playlist_name))

    def create_new_playlist_with_song(self, song_path = None):
        self.playlist_menu = PlaylistCreationMenu(song_path, None)
        self.playlist_menu.show()
        self.playlist_menu.new_playlist.connect(lambda song_path, playlist_name: self.new_playlist_with_song.emit(self.playlist_menu, song_path, playlist_name))

    def create_new_playlist_with_artist(self, artist_id):
        self.playlist_menu = PlaylistCreationMenu(None, artist_id)
        self.playlist_menu.show()
        self.playlist_menu.new_playlist.connect(lambda song_path, playlist_name: self.new_playlist_with_artist.emit(self.playlist_menu, artist_id, playlist_name))

    def add_song_to_playlist(self, song_path, playlist_name):
        self.add_song.emit(song_path, playlist_name)

    def add_artist_to_playlist(self, artist_id, playlist_name):
        self.add_artist.emit(artist_id, playlist_name)

    def handle_playlist_selection(self, playlist_id):
        self.playlist_selected.emit(playlist_id)

    def handle_playlist_play(self, playlist_id):
        self.playlist_play.emit(playlist_id)

    def handle_playlist_shuffle(self, playlist_id):
        self.playlist_shuffle.emit(playlist_id)

    def handle_playlist_delete(self, playlist_id):
        self.playlist_delete.emit(playlist_id)

    def update_library_view_playlist(self, songs):
        self.library_view.display_playlist_songs(songs)
