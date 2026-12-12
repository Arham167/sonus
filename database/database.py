import os
import shutil
import sqlite3
import sys
import uuid

# Persistent user data, outside the packaged application.
app_data_dir = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")),
    "Sonus"
)
os.makedirs(app_data_dir, exist_ok=True)

db_path = os.path.join(app_data_dir, "sonus.db")

if getattr(sys, "frozen", False):
    bundled_db_path = os.path.join(sys._MEIPASS, "database", "sonus.db")
else:
    bundled_db_path = os.path.join(os.path.dirname(__file__), "sonus.db")

if not os.path.exists(db_path):
    shutil.copy2(bundled_db_path, db_path)

# Bundled schema file, located alongside this module's package.
base_dir = os.path.dirname(os.path.abspath(__file__))
schema_path = os.path.join(base_dir, "schema.sql")

def initialize_database(songs_data = None, folder = None):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            create_tables(cursor)

            if folder:
                insert_settings(cursor, key = "music_folder", value = folder)

            if songs_data:
                for song in songs_data:
                    name = song.get("name")
                    artist = song.get("artist")
                    path = song.get("path", "")
                    feat_artists = song.get("feat_artists", "NULL")

                    add_song(cursor, name, artist, feat_artists, path)

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def update_database(folder = None, new_songs_data = None, removed_paths = None):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            create_tables(cursor)

            if folder:
                insert_settings(cursor, key = "music_folder", value = folder)

            if new_songs_data is not None and len(new_songs_data) > 0:
                for song in new_songs_data:
                    name = song.get("name")
                    artist = song.get("artist")
                    path = song.get("path", "")
                    feat_artists = song.get("feat_artists", "NULL")

                    add_song(cursor, name, artist, feat_artists, path)

            if removed_paths is not None and len(removed_paths) > 0:
                for path in removed_paths:
                        delete_song(cursor, path)

            return True

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def create_tables(cursor):
    with open(schema_path) as f:
        cursor.executescript(f.read())

def add_song(cursor, name, artist, feat_artists, path):
    insert_song_statement = """INSERT INTO songs(song_id, name, artist, featuring_artists, path)
                                VALUES (?,?,?,?,?)"""
    song_id = song_exists(cursor, path)

    if not song_id:
        artist_id = add_artist(cursor, artist)
        song_id = str(uuid.uuid4())

        cursor.execute(insert_song_statement, (song_id, name, artist_id, feat_artists, path))

    else:
        print("already exists")

def add_artist(cursor, artist_name):
    insert_artist_statement = """INSERT INTO artists(artist_id, artist_name)
                                 VALUES (?, ?)"""
    artist_id = artist_exists(cursor, artist_name)

    if not artist_id:
        artist_id = str(uuid.uuid4())
        cursor.execute(insert_artist_statement, (artist_id, artist_name))

        return artist_id
    else:
        return artist_id[0]

def add_playlist(playlist_name):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            if playlist_exists(playlist_name) is None:
                playlist_id = str(uuid.uuid4())
                cursor.execute("""INSERT INTO playlists(playlist_id, playlist_name)
                              VALUES (?, ?)""", (playlist_id, playlist_name))

                return playlist_id

            else:
                return False

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def add_song_to_playlist(song_path, playlist_name):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            song_id = get_song_from_path(song_path)
            playlist_id = playlist_exists(playlist_name)

            if not playlist_id:
                playlist_id = add_playlist(playlist_name)

            if not song_exists_in_playlist(cursor, song_id, playlist_id):
                cursor.execute("""INSERT INTO playlists_songs(playlist_id, song_id)
                                    VALUES (?, ?)""", (playlist_id[0], song_id[0]))

            return True

    except sqlite3.OperationalError as e:
        print(f"error happened .: {e}")

def add_artist_to_playlist(artist_id, playlist_name):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            print("yes")

            playlist_id = playlist_exists(playlist_name)

            if not playlist_id:
                playlist_id = add_playlist(playlist_name)

            songs = get_songs_from_artist(artist_id)

            for song in songs:
                song_id = song[0]

                if not song_exists_in_playlist(cursor, (song_id,), playlist_id):
                    cursor.execute("""INSERT INTO playlists_songs(playlist_id, song_id)
                                        VALUES (?, ?)""", (playlist_id[0], song_id))

            return True

    except sqlite3.OperationalError as e:
        print(f"error happened .: {e}")

def song_exists(cursor, path):
    search_song_statement = """SELECT 1
                               FROM songs
                               WHERE path = ?
                               LIMIT 1"""

    cursor.execute(search_song_statement, (path,))
    song_id = cursor.fetchone()

    if song_id is not None:
        return song_id

def artist_exists(cursor, artist_name):
    search_artist_statement = """SELECT artist_id
                                 FROM artists
                                 WHERE artist_name = ?"""

    cursor.execute(search_artist_statement, (artist_name,))
    artist_id = cursor.fetchone()

    if artist_id is not None:
        return artist_id

def playlist_exists(playlist_name):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            search_playlist_statement = """SELECT playlist_id
                                   FROM playlists
                                   WHERE playlist_name = ?"""

            cursor.execute(search_playlist_statement, (playlist_name,))
            playlist_id = cursor.fetchone()

            if playlist_id:
                return playlist_id

            else:
                return None

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def song_exists_in_playlist(cursor, song_id, playlist_id):
    cursor.execute("""SELECT * FROM playlists_songs
                    WHERE song_id = ?
                    AND playlist_id = ?
                    LIMIT 1""", (song_id[0], playlist_id[0]))
    row = cursor.fetchone()

    if row:
        return row

    else:
        return False

def delete_song(cursor, path):
    delete_statement = """DELETE FROM songs
                          WHERE path = ?"""
    cursor.execute(delete_statement, (path,))

def delete_playlist(playlist_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            cursor.execute("DELETE FROM playlists WHERE playlist_id = ?", (playlist_id,))
            cursor.execute("DELETE FROM playlists_songs WHERE playlist_id = ?", (playlist_id,))

            return True

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")
        return False

def get_songs_count():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS TotalRows FROM songs")
            return cursor.fetchone()[0]

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_artists_count():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS TotalRows FROM artists")
            return cursor.fetchone()[0]

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_all_song_paths():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT path FROM songs")

            rows = cursor.fetchall()

            paths = []

            for row in rows:
                path = row[0]
                paths.append(path)

            return paths

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_all_artists():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM artists")

            rows = cursor.fetchall()

            artists = []

            for row in rows:
                artists.append(row)

            return artists

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_all_playlists():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM playlists")

            rows = cursor.fetchall()

            playlists = []

            for row in rows:
                playlists.append(row)

            return playlists

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_all_songs():
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            get_statement = """SELECT * FROM songs"""

            cursor.execute(get_statement)
            rows = cursor.fetchall()

            return rows

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_songs_from_artist(artist_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT * FROM songs WHERE artist = ?"""
            cursor.execute(get_statement, (artist_id,))
            rows = cursor.fetchall()

            return rows

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_song_from_path(song_path):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT song_id FROM songs WHERE path = ? LIMIT 1"""
            cursor.execute(get_statement, (song_path,))
            song_id = cursor.fetchone()

            return song_id

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_song_from_id(song_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT * FROM songs WHERE song_id = ? LIMIT 1"""
            cursor.execute(get_statement, (song_id,))
            song = cursor.fetchone()

            return song

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_songs_from_playlist(playlist_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """
                            SELECT playlists_songs.song_id
                            FROM playlists_songs
                            JOIN songs ON songs.song_id = playlists_songs.song_id
                            JOIN artists on artists.artist_id = songs.artist
                            WHERE playlists_songs.playlist_id = ?
                            ORDER BY artists.artist_name COLLATE NOCASE, songs.name COLLATE NOCASE
                            """
            cursor.execute(get_statement, (playlist_id,))
            rows = cursor.fetchall()

            return rows

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_artist_from_id(artist_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT artist_name FROM artists WHERE artist_id = ?"""
            cursor.execute(get_statement, (artist_id,))
            artist = cursor.fetchone()

            return artist

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_playlist_from_id(playlist_id):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT * FROM playlists WHERE playlist_id = ? LIMIT 1"""
            cursor.execute(get_statement, (playlist_id,))
            playlist = cursor.fetchone()

            return playlist

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_featuring_artists(path):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT featuring_artists FROM songs WHERE path = ?"""
            cursor.execute(get_statement, (path,))
            feat_artist = cursor.fetchone()

            return feat_artist[0]

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def get_song_and_artist_from_path(path):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            get_statement = """SELECT * FROM songs WHERE path = ?"""
            cursor.execute(get_statement, (path,))
            row = cursor.fetchone()
            song = os.path.splitext(row[1])[0]
            artist = get_artist_from_id(row[2])[0]
            feat_artist = row[3]

            return song, artist, feat_artist

    except sqlite3.OperationalError as e:
        print(f"error happened: {e}")

def insert_settings(cursor, key, value):
    create_tables(cursor)

    insert_statement = """INSERT INTO settings(key, value)
                          VALUES (?,?)
                          ON CONFLICT (key)
                          DO UPDATE SET value = excluded.value"""
    cursor.execute(insert_statement, (key, value))

def get_settings(key):
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            create_tables(cursor)

            get_statement = """SELECT value
                            FROM settings
                            WHERE key = (?)"""
            cursor.execute(get_statement, (key,))

            row = cursor.fetchone()
            if row:
                return row[0]

            return None

    except sqlite3.OperationalError as e:
        print(f"Error happened: {e}")
