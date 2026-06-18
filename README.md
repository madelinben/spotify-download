# spotify-download

Download a Spotify playlist as MP3s via YouTube search.

---

## Prerequisites

- Python 3.12+
- [ffmpeg](https://ffmpeg.org/download.html) on PATH — Windows: `winget install ffmpeg` (or set `FFMPEG_PATH` in `.env`)
- YouTube cookies (recommended — avoids bot detection)
- Spotify developer app credentials

---

## Step 1 — Get YouTube cookies

1. Install the **[Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)** Chrome extension.
2. Sign into YouTube in Chrome.
3. Click the extension on `youtube.com` → export cookies.
4. Save as `www.youtube.com_cookies.txt` in the project root.

---

## Step 2 — Create a Spotify app

1. Go to [Spotify Developer Dashboard](https://developer.spotify.com/dashboard).
2. Create an app.
3. **Settings → Redirect URIs** → add `http://127.0.0.1:8888/callback`
4. Copy **Client ID** and **Client Secret**.

---

## Step 3 — Install

```bash
git clone <repo>
cd spotify-download

python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env   # then fill in SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET
```

---

## Step 4 — Run

```bash
python download.py
```

Select a playlist from the numbered list. Tracks are downloaded and converted to MP3 in `data/<playlist-name>/`.

Re-running is safe — already-downloaded tracks are skipped.

---

## Notes

- Keep yt-dlp current: `pip install -U yt-dlp`
- `.env`, `.cache`, cookies, and all of `data/` are gitignored and never committed.
- Use a throwaway Google account for YouTube cookies if downloading large playlists.
