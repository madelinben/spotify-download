#!/usr/bin/env python3
"""
Spotify Playlist Downloader — select a playlist, download all tracks as MP3 via YouTube.

Usage: python download.py
"""

import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import yt_dlp

load_dotenv()

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
_SCOPES = "playlist-read-private playlist-read-collaborative user-read-private"
_sp = None


def _spotify() -> spotipy.Spotify:
    global _sp
    if _sp is None:
        _sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
            client_id=os.environ["SPOTIFY_CLIENT_ID"],
            client_secret=os.environ["SPOTIFY_CLIENT_SECRET"],
            redirect_uri=os.environ.get("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback"),
            scope=_SCOPES,
            cache_path=str(ROOT / ".cache"),
            show_dialog=True,
        ))
    return _sp


def _fetch_playlists() -> list[dict]:
    sp = _spotify()
    playlists, result = [], sp.current_user_playlists(limit=50)
    while result:
        playlists.extend(result["items"])
        result = sp.next(result) if result.get("next") else None
    return playlists


def _pick_playlist(playlists: list[dict]) -> dict:
    print("\nYour playlists:")
    for i, pl in enumerate(playlists, 1):
        total = pl.get("tracks", {}).get("total", "?")
        print(f"  [{i:>2}] {pl['name']}  ({total} tracks)")
    while True:
        try:
            n = int(input("\nSelect playlist number: ").strip())
            if 1 <= n <= len(playlists):
                return playlists[n - 1]
        except (ValueError, KeyboardInterrupt):
            sys.exit(0)
        print(f"Enter 1–{len(playlists)}")


def _fetch_tracks(playlist_id: str) -> list[dict]:
    sp = _spotify()
    tracks, result = [], sp._get(f"playlists/{playlist_id}/items", limit=100, offset=0)
    while result:
        for item in result.get("items", []):
            t = (item or {}).get("track")
            if isinstance(t, dict) and t.get("id"):
                tracks.append({
                    "id": t["id"],
                    "name": t["name"],
                    "artist": ", ".join(a["name"] for a in t.get("artists", [])),
                })
        result = sp.next(result) if result.get("next") else None
    return tracks


def _safe_name(s: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", s).strip()


def _cookie_opts() -> dict:
    path = os.environ.get("YT_DLP_COOKIES_FILE", "").strip()
    if not path:
        for cand in [ROOT / "www.youtube.com_cookies.txt", ROOT / "cookies.txt"]:
            if cand.is_file():
                path = str(cand)
                print(f"  [cookies] {cand.name}")
                break
    if path and os.path.isfile(path):
        return {"cookiefile": path}
    raw = os.environ.get("YT_DLP_COOKIES_FROM_BROWSER", "").strip()
    if raw:
        parts = raw.split(":", 1)
        return {"cookiesfrombrowser": (parts[0], parts[1]) if len(parts) == 2 else (parts[0],)}
    return {}


def _download(track: dict, out_dir: Path) -> str | None:
    filename = _safe_name(f"{track['artist']} - {track['name']}")
    mp3_path = out_dir / f"{filename}.mp3"
    if mp3_path.exists():
        return str(mp3_path)

    ck = _cookie_opts()
    delay = float(os.environ.get("DOWNLOAD_DELAY_SECONDS", "10" if ck else "5"))

    opts: dict = {
        "format": "bestaudio/best",
        "outtmpl": str(out_dir / f"{filename}.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"}],
        "socket_timeout": 120,
        "retries": 3,
        **ck,
    }
    if ck:
        opts["sleep_interval_requests"] = float(os.environ.get("YT_DLP_SLEEP_INTERVAL_REQUESTS", "2"))

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([f"ytsearch1:{track['artist']} - {track['name']}"])
    except yt_dlp.utils.DownloadError as e:
        print(f"  [error] {e}")
        return None

    if mp3_path.exists():
        time.sleep(delay)
        return str(mp3_path)
    return None


def _load_state(path: Path) -> dict:
    if path.is_file():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"downloaded": {}}


def _save_state(state: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def main() -> None:
    for var in ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET"):
        if not os.environ.get(var):
            sys.exit(f"Missing {var} — copy .env.example to .env and fill it in")

    print("Connecting to Spotify...")
    playlists = _fetch_playlists()
    if not playlists:
        sys.exit("No playlists found on this account")

    playlist = _pick_playlist(playlists)
    print(f"\nFetching: {playlist['name']}")
    tracks = _fetch_tracks(playlist["id"])
    print(f"{len(tracks)} tracks found")

    out_dir = DATA_DIR / _safe_name(playlist["name"])
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = DATA_DIR / "state.json"
    state = _load_state(state_path)
    done = state.setdefault("downloaded", {})

    ok = fail = skip = 0
    total = len(tracks)

    for i, track in enumerate(tracks, 1):
        label = f"{track['artist']} - {track['name']}"
        print(f"\n[{i}/{total}] {label}")
        if done.get(track["id"]):
            print("  [skip]")
            skip += 1
            continue
        path = _download(track, out_dir)
        if path:
            done[track["id"]] = path
            _save_state(state, state_path)
            ok += 1
            print(f"  => {os.path.basename(path)}")
        else:
            fail += 1
            print("  => FAILED")

    print(f"\nDone: {ok} downloaded, {skip} already done, {fail} failed")
    print(f"Files: {out_dir}")


if __name__ == "__main__":
    main()
