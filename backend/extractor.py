import os
import time


def extract_songs(songs, folder):
    songs_data = []

    for song in songs:
        song_path = os.path.abspath(song)
        relative_path = os.path.relpath(song, folder)
        split_name = relative_path.split(os.sep)

        if len(split_name) > 1:
            artist = split_name[0]
            name = split_name[-1]
            songs_data.append({
                "name": name,
                "artist": artist,
                "path": song_path})

            time.sleep(0.001)

    return songs_data
