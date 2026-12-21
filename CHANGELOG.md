# Changelog

## 0.3.1

- **Pauses the API didn't report.** A pause made in Pear itself, with the media keys or from Windows isn't always reported by Pear's API, so the progress bar kept running to the end. On the same PC, VibeDeck now also checks Pear's sound level in the Windows mixer: 1.5 s of total silence counts as a pause, and the bar stops where the sound stopped. If Pear's slider is at 0 or muted, this check is skipped.
- Performance: one quick read of the mixer level per screen refresh, on the PC only. Nothing changes on the tablet or the TV.

## 0.3.0

- **Updates itself on the PC.** `start-windows.bat` now asks GitHub for the latest release when it starts; if it's newer, it downloads it and replaces the program files, then starts. Your `config.json`, the Pear permission, caches and anything else of yours are never touched. No internet? It starts with the version it has. Turn it off with `"auto_update": false` in `config.json`. (This version still has to be copied by hand once.)

## 0.2.0 — the TV app

- **Android app for TVs, tablets and phones.** A small console app (no server inside: Pear Desktop runs on the PC). It finds the PC running VibeDeck on the home Wi-Fi by itself, remembers it and shows the console full screen, with the TV remote. If it can't find it, it asks for the address once ("From the tablet" in the PC's window). Shows up in the Android TV launcher with its own banner, works on 32-bit TVs, starts a fresh page if the TV freezes it, and reconnects on its own when the PC comes back.
- **The PC answers the TV app.** VibeDeck listens for the app's "who's there?" on the local network (UDP port 47800) and answers with its address. Nothing else is answered and nothing leaves the network.

## 0.1.0 — first Rebel release

VibeDeck for people who listen on YouTube Music, built on the engine of [VibeDeck for Sonos](https://github.com/latchdrift/Sonos-VibeDeck) 0.8.2. Thanks to [SERRAFON](https://github.com/SERRAFON) for the first tip about Pear Desktop.

- **Pear Desktop bridge.** Reads the song, the queue and the volume from Pear Desktop's API Server plugin, controls playback (play, pause, next, previous, seek, volume) and adds songs to YouTube Music's queue: right after the current song, at the end, or now. Asks Pear for access once and keeps the token.
- **YouTube Music as the catalog.** Suggestions come from the song's YouTube Music radio (through ytmusicapi, no account needed), scored with the same vibe engine: BPM, Camelot key and ranking.
- **BPM without ISRC.** YouTube Music gives no ISRC, so Deezer is searched by artist and title; GetSongBPM and manual matching work as before. When Deezer and GetSongBPM disagree by about 2×, the lower tempo wins.
- **Auto-DJ "Always" by default**, because YouTube Music keeps filling its own queue. People still go first.
- Everything else from VibeDeck 0.8.2: genres and sub-genres, lyrics mode, night mode, quick guide, TV remote navigation, full and lite visuals.
- Settings page for Pear (host and port) instead of Sonos and TIDAL.
- **BPM range on screen** (Settings): show every BPM inside 78–156 (default here), 90–180, or as it comes. Databases sometimes give double or half the felt tempo, and YouTube Music gives no ISRC, so it happens more often here. Display only: the vibe score and Auto-DJ already treat half and double time as compatible.
