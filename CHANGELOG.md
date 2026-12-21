# Changelog

## 0.1.0 — first Rebel release

VibeDeck for people who listen on YouTube Music, built on the engine of [VibeDeck for Sonos](https://github.com/latchdrift/Sonos-VibeDeck) 0.8.2. Thanks to [SERRAFON](https://github.com/SERRAFON) for the first tip about Pear Desktop.

- **Pear Desktop bridge.** Reads the song, the queue and the volume from Pear Desktop's API Server plugin, controls playback (play, pause, next, previous, seek, volume) and adds songs to YouTube Music's queue: right after the current song, at the end, or now. Asks Pear for access once and keeps the token.
- **YouTube Music as the catalog.** Suggestions come from the song's YouTube Music radio (through ytmusicapi, no account needed), scored with the same vibe engine: BPM, Camelot key and ranking.
- **BPM without ISRC.** YouTube Music gives no ISRC, so Deezer is searched by artist and title; GetSongBPM and manual matching work as before. When Deezer and GetSongBPM disagree by about 2×, the lower tempo wins.
- **Auto-DJ "Always" by default**, because YouTube Music keeps filling its own queue. People still go first.
- Everything else from VibeDeck 0.8.2: genres and sub-genres, lyrics mode, night mode, quick guide, TV remote navigation, full and lite visuals.
- Settings page for Pear (host and port) instead of Sonos and TIDAL.
- **BPM range on screen** (Settings): show every BPM inside 78–156 (default here), 90–180, or as it comes. Databases sometimes give double or half the felt tempo, and YouTube Music gives no ISRC, so it happens more often here. Display only: the vibe score and Auto-DJ already treat half and double time as compatible.
