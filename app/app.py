# Main orchestrator

import os
import random
from collections import defaultdict, deque

from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from backend.extractor import extract_songs
from backend.playback import play_song
from backend.scanner import scan_folder
from database import database
from ui import app
from ui.components import main_window, scan_folder_popup

# background worker for scanning folders

class ScanWorker(QObject):
    finished = Signal(int, int)
    error = Signal(str)

    def __init__(self, folder, mode = "background"):
        super().__init__()
        self.folder = folder
        self.mode = mode

    @Slot() # PySide6 Slot decorator

    def run(self):
        try:
            songs = scan_folder(self.folder)
            songs_data = extract_songs(songs, self.folder)

            if self.mode == "manual":
                database.initialize_database(songs_data)

                songs_count = database.get_songs_count()
                artists_count = database.get_artists_count()

                self.finished.emit(songs_count, artists_count)

            elif self.mode == "background":
                existing_paths = database.get_all_song_paths()
                scanned_paths = []

                for song in songs_data:
                    scanned_path = song.get("path")
                    scanned_paths.append(scanned_path)

                existing_paths = [os.path.abspath(p) for p in existing_paths]
                scanned_paths = [os.path.abspath(p) for p in scanned_paths]

                new_paths = [path for path in scanned_paths if path not in existing_paths]
                removed_paths = [path for path in existing_paths if path not in scanned_paths]

                new_songs_data = [song for song in songs_data if os.path.abspath(song.get("path")) in new_paths]

                database.update_database(new_songs_data = new_songs_data, removed_paths = removed_paths)
                songs_count = database.get_songs_count()
                artists_count = database.get_artists_count()

                self.finished.emit(songs_count, artists_count)

        except (OSError, RuntimeError, ValueError) as e:
            self.error.emit(str(e))

class SonusApplication(QObject):
    def __init__(self):
        super().__init__()

        self.application = app.App()

        screen = self.application.primaryScreen()

        self.window = main_window.MainWindow(screen)
        self.window.artist_selected.connect(self.handle_artist_selection)
        self.window.artist_play.connect(self.handle_artist_play)
        self.window.artist_shuffle.connect(self.handle_artist_shuffle)
        self.window.song_selected.connect(self.handle_song_double_click)
        self.window.play_pause.connect(self.handle_playback)
        self.window.new_playlist.connect(self.create_new_playlist)
        self.window.new_playlist_with_song.connect(self.create_new_playlist_with_song)
        self.window.new_playlist_with_artist.connect(self.create_new_playlist_with_artist)
        self.window.add_song.connect(self.add_song_to_playlist)
        self.window.add_artist.connect(self.add_artist_to_playlist)
        self.window.playlist_selected.connect(self.handle_playlist_selection)
        self.window.playlist_play.connect(self.handle_playlist_play)
        self.window.playlist_shuffle.connect(self.handle_playlist_shuffle)
        self.window.playlist_delete.connect(self.handle_playlist_delete)
        self.window.showMaximized()

        self.player = QMediaPlayer()
        self.song_queue = []
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.player.playbackStateChanged.connect(self.on_playback_state_changed)
        self.player.durationChanged.connect(self.on_duration_changed)
        self.player.positionChanged.connect(self.on_position_changed)
        self.player.mediaStatusChanged.connect(self.play_next_song)

        folder = database.get_settings("music_folder")

        if folder and os.path.isdir(folder):
            self.background_scan(folder)

        else:
            self.popup = scan_folder_popup.ScanPopup(self.window)
            self.popup.scan_requested.connect(self.import_library)
            QTimer.singleShot(0, self.popup.show)

    def import_library(self, folder):
        self.popup.submit_button.setEnabled(False)
        self.popup.submit_button.setText("Scanning...")
        self.window.update_topbar(scanning = True)

        self.window.left_sidebar.artist_button.setEnabled(False)
        self.window.left_sidebar.playlist_button.setEnabled(False)

        try:
            database.initialize_database(folder = folder)

        except Exception:  # noqa: BLE001
            self.popup.submit_button.setEnabled(True)
            self.popup.submit_button.setText("Submit")
            self.window.left_sidebar.artist_button.setEnabled(True)
            self.window.left_sidebar.playlist_button.setEnabled(True)
            self.window.update_topbar(scanning = False)
            return

        self.scan_thread = QThread()
        self.scan_worker = ScanWorker(folder, mode = "manual")
        self.scan_worker.moveToThread(self.scan_thread)

        self.scan_thread.started.connect(self.scan_worker.run)
        self.scan_worker.finished.connect(self.on_import_finished)
        self.scan_worker.error.connect(self.on_import_error)
        self.scan_worker.finished.connect(self.scan_thread.quit)
        self.scan_worker.finished.connect(self.scan_worker.deleteLater)
        self.scan_thread.finished.connect(self.scan_thread.deleteLater)

        self.scan_thread.start()

    def background_scan(self, folder):
        self.window.update_topbar(scanning = True)
        self.window.left_sidebar.artist_button.setEnabled(False)
        self.window.left_sidebar.playlist_button.setEnabled(False)

        self.scan_thread = QThread()
        self.scan_worker = ScanWorker(folder, mode = "background")
        self.scan_worker.moveToThread(self.scan_thread)

        self.scan_thread.started.connect(self.scan_worker.run)
        self.scan_worker.finished.connect(self.on_scan_finished)
        self.scan_worker.finished.connect(self.scan_thread.quit)
        self.scan_worker.finished.connect(self.scan_worker.deleteLater)
        self.scan_thread.finished.connect(self.scan_thread.deleteLater)

        self.scan_thread.start()

    def on_import_finished(self, songs_count, artists_count):
        self.popup.submit_button.setEnabled(True)
        self.popup.submit_button.setText("Submit")
        self.popup.close()

        self.window.left_sidebar.artist_button.setEnabled(True)
        self.window.left_sidebar.playlist_button.setEnabled(True)

        self.window.update_topbar(songs_count, artists_count, scanning = False)
        self.get_artists_and_playlists_from_db()

    def on_import_error(self, message):
        self.popup.submit_button.setEnabled(True)
        self.popup.submit_button.setText("Submit")

        self.window.left_sidebar.artist_button.setEnabled(True)
        self.window.left_sidebar.playlist_button.setEnabled(True)

        self.window.update_topbar(scanning = False)

    def on_scan_finished(self, songs_count, artists_count):
        self.window.update_topbar(songs_count, artists_count, scanning = False)
        self.window.left_sidebar.artist_button.setEnabled(True)
        self.window.left_sidebar.playlist_button.setEnabled(True)

        self.get_artists_and_playlists_from_db()

    def get_artists_and_playlists_from_db(self):
        artists = database.get_all_artists()
        playlists = database.get_all_playlists()
        self.window.update_left_sidebar(playlists, artists)

    def handle_artist_selection(self, artist_id):
        playlists = database.get_all_playlists()

        if artist_id == "all":
            songs = database.get_all_songs()
            artists = database.get_all_artists()
            self.window.update_library_view_all(artists, songs, playlists)
        else:
            songs = database.get_songs_from_artist(artist_id)
            artist = database.get_artist_from_id(artist_id)
            self.window.update_library_view_single(artist, songs, playlists)

    def handle_artist_play(self, artist_id):
        if artist_id == "all":
            self.make_all_artist_queue(database.get_all_artists())
        else:
            self.make_single_artist_queue(artist_id)

        self.play_queue()

    def handle_artist_shuffle(self, artist_id):
        if artist_id == "all":
            ...

        else:
            self.shuffle_single_artist(artist_id)

        self.play_queue()

    def shuffle_single_artist(self, artist_id):
        self.make_single_artist_queue(artist_id)
        self.song_queue = random.sample(self.song_queue, len(self.song_queue))

    def shuffle_all_artists(self, artists):
        ...

    def make_single_artist_queue(self, artist_id):
        songs = database.get_songs_from_artist(artist_id)
        artist = database.get_artist_from_id(artist_id)
        playlists = database.get_all_playlists()
        self.window.update_library_view_single(artist, songs, playlists)

        if songs:
            self.song_queue = []
            for song in songs:
                self.song_queue.append(song[4])

    def make_all_artist_queue(self, artists):
        songs = database.get_all_songs()
        playlists = database.get_all_playlists()
        self.window.update_library_view_all(artists, songs, playlists)

        if songs:
            self.song_queue = []
            for song in songs:
                self.song_queue.append(song[4])

    def play_queue(self):
        if self.song_queue:
            play_song(self.player, self.song_queue[0])
            self.is_playing = True
            self.window.update_playback_state(self.is_playing)

            song, artist, feat_artists = database.get_song_and_artist_from_path(self.song_queue[0])
            self.window.update_playback_label(song, artist, feat_artists)

    def play_next_song(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia and self.song_queue:
            self.song_queue.pop(0)

            if self.song_queue:
                self.play_queue()

    def handle_song_double_click(self, path):
        self.song_queue = []

        play_song(self.player, path)
        self.is_playing = True
        self.window.update_playback_state(self.is_playing)

        song, artist, feat_artists = database.get_song_and_artist_from_path(path)
        self.window.update_playback_label(song, artist, feat_artists)

    def handle_playback(self):
        playing_state = QMediaPlayer.PlaybackState.PlayingState

        if self.player.playbackState() == playing_state:
            self.player.pause()
        elif self.player.source().isValid():
            self.player.play()

    def on_playback_state_changed(self, state):
        playing_state = QMediaPlayer.PlaybackState.PlayingState
        self.is_playing = state == playing_state
        self.window.update_playback_state(self.is_playing)

    def on_duration_changed(self, duration):
        self.window.update_seek_bar_duration(duration)

    def on_position_changed(self, position):
        self.window.update_seek_bar_position(position)

    def create_new_playlist(self, menu, song_path, playlist_name):
        if database.add_playlist(playlist_name):
            self.background_scan(database.get_settings("music_folder"))
            menu.close()
        else:
            menu.label.setText("Playlist already exists")

    def create_new_playlist_with_song(self, menu, song_path, playlist_name):
        if database.add_playlist(playlist_name):
            if song_path is not None:
                if database.add_song_to_playlist(song_path, playlist_name):
                    menu.close()
                    self.background_scan(database.get_settings("music_folder"))
                else:
                    menu.label.setText("Song already exists in playlist")
            else:
                self.background_scan(database.get_settings("music_folder"))
                menu.close()
        else:
            menu.label.setText("Playlist already exists")

    def create_new_playlist_with_artist(self, menu, artist_id, playlist_name):
        if database.add_playlist(playlist_name):
            if artist_id is not None:
                if database.add_artist_to_playlist(artist_id, playlist_name):
                    menu.close()
                    self.background_scan(database.get_settings("music_folder"))
                else:
                    menu.label.setText("Artist already exists in playlist")
            else:
                self.background_scan(database.get_settings("music_folder"))
                menu.close()
        else:
            menu.label.setText("Playlist already exists")

    def add_song_to_playlist(self, song_path, playlist_name):
        if database.playlist_exists(playlist_name) and database.add_song_to_playlist(song_path, playlist_name):
                print("yes")

    def add_artist_to_playlist(self, artist_id, playlist_name):
        if database.playlist_exists(playlist_name) and database.add_artist_to_playlist(artist_id, playlist_name):
                print("yes")

    def handle_playlist_selection(self, playlist_id):
        song_ids = database.get_songs_from_playlist(playlist_id)
        song_names = []
        for song in song_ids:
            song_name = database.get_song_from_id(song[0])
            song_names.append(song_name)

        self.window.update_library_view_playlist(song_names)

    def handle_playlist_play(self, playlist_id):
        if database.get_playlist_from_id(playlist_id):
            self.song_queue = []
            song_ids = database.get_songs_from_playlist(playlist_id)
            for song in song_ids:
                song_path = database.get_song_from_id(song[0])[4]
                self.song_queue.append(song_path)

            self.play_queue()

    def handle_playlist_shuffle(self, playlist_id):
        song_ids = database.get_songs_from_playlist(playlist_id)
        songs = [database.get_song_from_id(row[0]) for row in song_ids]

        self.song_queue = self.artist_cooldown_shuffle(songs)
        self.play_queue()

    def handle_playlist_delete(self, playlist_id):
        if database.delete_playlist(playlist_id):
            self.background_scan(database.get_settings("music_folder"))

    @staticmethod
    def artist_cooldown_shuffle(songs):
        by_artist = defaultdict(list)
        for song in songs:
            by_artist[song[2]].append(song[4])

        if not by_artist:
            return []

        if len(by_artist) < 3:
            paths = [path for tracks in by_artist.values() for path in tracks]
            random.shuffle(paths)
            return paths

        for tracks in by_artist.values():
            random.shuffle(tracks)

        artist_counts = {artist: len(tracks) for artist, tracks in by_artist.items()}
        scheduled = {artist: 0 for artist in by_artist}
        total_songs = sum(artist_counts.values())

        recent = deque(maxlen = 2)
        queue = []

        while len(queue) < total_songs:
            available = [
                artist for artist, tracks in by_artist.items()
                if tracks and artist not in recent
            ]

            if not available:
                available = [
                    artist for artist, tracks in by_artist.items()
                    if tracks and (not recent or artist != recent[-1])
                ]


            if not available:
                available = [artist for artist, tracks in by_artist.items() if tracks]

            if not queue:
                artist = random.choices(available, weights = [artist_counts[a] for a in available], k = 1,)[0]
            else:
                turn = len(queue) + 1
                most_due = max(turn * artist_counts[a] - scheduled[a] * total_songs for a in available)
                tied = [a for a in available
                        if turn * artist_counts[a] - scheduled[a] * total_songs == most_due]
                artist = random.choice(tied)

            queue.append(by_artist[artist].pop())
            scheduled[artist] += 1
            recent.append(artist)

        print(queue)
        return queue

    def run(self):
        self.application.exec()
