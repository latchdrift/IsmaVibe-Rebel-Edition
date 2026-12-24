# Changelog

## Unreleased

- **Fixed: the suggestions kept refreshing every couple of seconds** when the playing song has no BPM in the databases and nothing can estimate it (the phone app, or a song with no preview). IsmaVibe tried to listen to it again on every rebuild, and every try redrew the records. Now each song is tried at most once every 10 minutes, and the records only redraw when something new was learned. Performance: better, fewer lookups and redraws.
- **Fixed: searching YouTube Music when the deck is in Spanish.** ytmusicapi finds the songs in the search results by the section's name, and in Spanish ("Canciones") the songs filter came back empty. Search now always runs in English (only labels change), with the unfiltered results as a fallback. This brings back suggestions for YouTube Music on the phone, and also fixes *Explore a country* in the Rebel edition. Checked with real searches: Michael Jackson, Lorna Shore, Avatar, Charanjit Singh.
- **YouTube Music on the phone: suggestions for songs the app doesn't identify.** YouTube Music doesn't share the song's id, so IsmaVibe looks it up in the catalog. The lookup now reads the top 5 results and accepts the same title even when the artists are written differently (featured artists, "(Official)", capitals), so the radio and the suggestions show up.
- `/api/diag` runs a live catalog search for the playing song and shows what came back; `/api/diag?search=...` tries any search.
- **About.** The quick guide (❓) ends with an *About* section: technical thanks to every piece IsmaVibe stands on, grouped and folded (Pear Desktop, ytmusicapi and Android's media sessions; the data that gives each song meaning; what makes it run on any screen, including Windows' per-process audio capture; and the people who gave it a soul), followed by why it was built, signed by Isma. Same text in the README, in English and Spanish. Performance: none, it's text shown only when the guide is open.

## 0.7.0

- **New name: VibeDeck is now IsmaVibe.** We found that many other projects already use the name VibeDeck for very different things (music player apps in the stores, a dating app, a hardware controller, AI-coding tools and dozens of GitHub repositories), so the project now has a name of its own: **IsmaVibe Rebel Edition for YM**, from Ismael. Same app and features; the Android app updates as usual and keeps your settings, and the old GitHub links redirect to the new ones.
- **No PC? YouTube Music on the phone (beta, Premium).** The Android app can now run VibeDeck by itself and drive the YouTube Music app on the same phone or tablet, like a remote, with every deck feature: suggestions, BPM and key, Auto-DJ, DJ mode, Explore a country and favorites. Tap *📱 Use YouTube Music here* on the screen that looks for a PC.
  - Reads and controls YouTube Music (song, cover, position, play/pause, next, previous, seek, volume) through Android's public media-session API. Needs *Notification access* once; VibeDeck reads no notifications.
  - VibeDeck keeps its own "up next" and starts each song when the current one is about to end. To start a particular song it tries play-from-search, the song's link, play-from-URI and the Assistant's play intent, and remembers the one YouTube Music accepts. YouTube Music shares each song's own id, so BPM, key and suggestions need no extra search.
  - ⏭ always moves on (with an empty queue it plays the best suggestion), ⏮ goes back to the start or, tapped again in the first seconds, to the song before. Taps say what they did, and no double skips.
  - Needs YouTube Music Premium: without it, YouTube Music pauses when it isn't on screen.
  - Suggestions always appear: if YouTube Music doesn't share the song's id, VibeDeck finds it in the catalog. Once it learns how the app writes its ids, it reads them directly and starts songs by id (no search, no app switching).
  - Without Pear, the empty-deck message now says to play something in YouTube Music.
  - Fixed: the *Open YouTube Music* button, and the notice now fits phone screens (button below the text).
  - Ideas from KDE Connect and Google's Media Controller Test (open source); same engine as *TIDAL on this device* in the Sonos edition.
- Phones: the vibe filter and the country picker share one row above the queue, and the player is more compact so the volume always fits.
- Performance: very light (a local call twice a second, no extra network). The APK is bigger because it now carries the VibeDeck server; in PC-console mode nothing extra runs.

## 0.6.4

- **Favorites (♥).** Tap ♥ next to the playing song, or in any suggested record's window, to save it. The ♥ button at the top opens your list: ▶ plays one now, ⏭ after the current song, ✕ removes it, and ＋ All sends them all to the queue. They're kept on the PC in `vibedeck-favorites.json`, so every screen sees the same list (and the PC updater never touches it). Performance: a tiny file, read only when the list is opened or changes.
- **The DJ travels.** In DJ mode he goes to the country picked in "Explore a country" (or, with none picked, to the playing artist's country), and the stage changes with it:
  - a fan's **scarf in that country's flag colors** around his neck, and **bunting** in the same colors across the stage, swinging to the beat (about 210 countries);
  - a **landscape by region**, all of our own design and each with something that moves to the BPM: mountains with a gliding bird, a beach with waves, desert dunes under the stars (with cacti for Mexico), a savanna sunset, temple roofs with swaying lanterns, a skyline with windows lighting up, a jungle with blinking flowers, open plains, a fjord under the northern lights, and an old town;
  - a bits message: *"The DJ is now in (country)"*.
- Band easter eggs keep priority over the trip.
- Performance: same as DJ mode. Everything is drawn in the same tiny canvas, about 4 times a second, with no network.

## 0.6.3

- **Explore a country (🌎).** The country button now lists every country in the world, not only the ones in the song's radio. Pick one and VibeDeck goes and finds its music:
  1. its best-known bands and singers, from [Wikidata](https://www.wikidata.org) (ordered by how many Wikipedias write about them);
  2. their songs on YouTube Music;
  3. the BPM and key of each song.
- While it works, a glowing, blinking notice over the turntable says what it's doing right now ("gathering music from…", "searching songs… 8 of 24 artists", "measuring BPM and key…") with a progress bar.
- Then the records around the turntable fill with that country's music, the closest to the playing song first (BPM and key), re-ranked for every new song. Auto-DJ picks from it too, so it becomes a musical trip. "All" brings everything back.
- Each country is kept for two weeks in `vibedeck-explore.json`, so the second time it's instant.
- Performance: the search runs on the PC, in the background, only when a country is picked (about 25 searches plus the BPM lookups). Screens only show the notice, a light animation.

## 0.6.2

- **DJ mode has a new button:** a record with a lightning bolt in the middle (people thought the headphones meant "put your headphones on").
- **Band easter eggs.** Some bands make the DJ do something special. The first one is **Metallica**: the whole DJ screen turns into a dark graveyard of our own design (pale moon, bats, fog, a field of old tombstones, one of them LATCHDRIFT's with a zombie hand coming out of the ground to the beat), the DJ gets a gloomy look with candles on his booth, and he throws horns, points at you and gives an OK sign. Bits messages announce *"The DJ is now in (song) mode"* and, about 30% in, *"The DJ feels inspired by this one"*. More bands can be added with one line each.
- Messages in DJ mode now wait their turn, with a short pause between them, so they never cover each other.
- Performance: same as DJ mode. Everything is drawn in the same tiny canvas, about 4 times a second, no network.

## 0.6.1

- **Active-user count.** Once every 24 hours, VibeDeck sends one tiny signal so we can know how many people are really using it. It carries only a random install number (made the first time VibeDeck runs, it says nothing about you), the edition and the version. No personal information, no songs, no history, no cookies. It goes to [GoatCounter](https://www.goatcounter.com), an open-source counter that doesn't store IP addresses, set up to keep nothing else (no browser, screen, country or language). Demo mode sends nothing. Details in the README.
- Performance: a request of a few bytes once a day, plus a local check with the PC every hour. Nothing on the TV.

## 0.6.0

- **DJ mode (🎧).** A pixel-art DJ fills the whole screen and plays the music for you, like Google's "I'm feeling lucky": put on one song, trust the DJ, and he keeps going in that vibe (it turns on Auto-DJ **always** + **Keep**, and puts back what you had when you leave).
  - He's drawn in the colors of the theme you picked in Temas, with VibeDeck written on his booth.
  - He moves only to the beat of the song: a set of moves (grooving on both decks, scratching, listening on his headphones, pointing up, hands up) that change every 8 beats, calm moves on slow songs and party moves on fast ones. When the music stops or pauses, he stands still.
  - A banner across the top rolls the song and the band from right to left, in bits like the DJ (any letter works: ñ, accents…). It stops with the music too.
  - Bottom right: BPM and key, the time (like *9:15 pm*) and your city (like *Bogotá, Colombia*), taken from the device's time zone. All the text in DJ mode is in bits too, like the DJ.
  - Bottom left: VibeDeck's logo in bits, the record icon in the theme's colors and the name.
  - It closes with ✕ (top right, under the banner), Esc or Back on the TV.
  - The 🎧 button gives a short flash of light every 1.5 minutes, so people notice it and try it.
  - Performance: lighter than the deck itself. A tiny canvas (about 150×90 real pixels, scaled up without blur) redrawn only on each half beat, about 4 times a second at 120 BPM, with no network, no GPU effects and the deck hidden underneath so it isn't painted.
- **Spanish or English, on every screen.** Each screen follows its own device's language: Spanish on Spanish devices, English on everything else. You can also pick it in **Temas → Idioma** (Automatic / Español / English), and each screen remembers it. The deck, the quick guide, the menus, the messages, the settings page and the artist card all switch, and so do the country names and the Wikipedia review. Song titles, artists, lyrics and zone names are never translated.
- Performance: one small file (about 34 KB) loaded once. The text swap runs as the page changes, with no network and no GPU.
- The TV app's own screens (looking for the PC, picking it) follow the device's language too.
- **Artist info (ⓘ).** A small *i* button next to the name of who's playing opens a card over the deck:
  - Name, country (flag) and years active.
  - Members: current ones first, then past ones, with instruments and years when known.
  - A short review from Wikipedia: the Spanish article, or the English one if there is none.
  - It closes with ✕, by tapping outside or with Back on the TV.
  - VibeDeck's logo (each edition its own) sits in the card's bottom-right corner, next to a small spinning record (still in lite mode).
- Where it comes from:
  - Who it is, members, years and country: **Wikidata** (CC0). Its search only accepts an entry whose description says it makes music (a band, a singer…), so "Oasis" is the band, not the desert, and "Queen" is not a queen. Tested against the real API with 16 artists, all right.
  - The review: the artist's own **Wikipedia** article. The card credits Wikipedia, links to the article and states the CC BY-SA 4.0 license, as that license requires. No band photos (they are usually copyrighted).
  - MusicBrainz is only a quiet extra for bands whose members Wikidata doesn't list. If it's busy, it's skipped: the card never shows an error because of it.
- Performance: nothing runs until someone taps *i*. Then about 4–5 small requests to Wikidata and Wikipedia (fast, no 1-per-second limit), cached per artist: the second time it's instant. On the TV it's just a text card, no GPU.

## 0.5.1

- **Temas: one button for Styles and Colors.** The two header buttons are now a single **Temas** button. It opens one menu with two sections, *Estilos* and *Colores*: side by side on wide screens and one under the other on phones. The menu stays open so you can pick both in one go; tap outside or press Back to close it. It also frees one spot in the header.
- Performance: none.

## 0.5.0

- **Styles and Colors, by [SERRAFON](https://github.com/SERRAFON).** Two new buttons in the header:
  - **Estilos**: *Original* (records around the turntable), *Row* (a bigger turntable with the records in a row below, best first) or *List* (the records in a column on the right, best on top).
  - **Colores**: the palette of the whole room, background included: Original, Ocean, Fire, Emerald, or **To the beat**, where each song takes the color of its key on the Camelot wheel (keys that mix well get neighbouring colors), the background light pulses on its BPM and the colors drift bar by bar while it plays.
  - Each screen remembers its choice. Night mode always wins; picking a color turns it off. Menus work with the TV remote and the keyboard.
  - Performance: the layouts cost nothing extra. *To the beat* animates one full-screen light layer on the beat (GPU, very light) and changes the colors once per bar; in lite mode (weak TVs) the pulse is off.
- On phones, the zone selector keeps a minimum width so its name stays readable.
- **Country filter (🌎).** A new selector next to *All / Keep / Raise / Lower* lists the countries of the artists in the song's radio, with flags and counts. Pick one and only its artists show, searched across the whole radio (about 24 songs), not just the 6-8 records on screen. It combines with *Keep*. The choice is shared by every screen and remembered. **Auto-DJ** gives that country priority and, if the radio has none, keeps the music going with the rest. The playing artist's country shows as a flag chip next to BPM and key.
- The country comes from MusicBrainz, in the same lookup as the genre: no extra requests. Artists cached by the previous version are looked up once more to get it. Collaborations count the first artist; artists MusicBrainz doesn't place stay without a country.
- **iPhone and iPad:** "Add to Home Screen" in Safari now opens VibeDeck like an app, with its own icon and full screen.
- Performance: no extra network for new artists; the first time after updating, cached artists are asked again one per second in the background. Nothing changes on the TV or the phone (a dropdown and a few chips).

## 0.4.1

- **Volume on touch screens: − / + buttons.** On phones and tablets the volume slider is replaced by two buttons, so Android's "swipe up to go home" gesture can't change the volume by accident. Each tap moves 2 points below 20 (where each point is louder) and 5 above. The PC and the TV keep the slider.
- Performance: none (two buttons and a CSS rule).

## 0.4.0

- **Sound on the TV (🔊 *Escuchar aquí*).** The speaker button in the deck plays Pear's sound on that device: the TV app, a tablet, a phone. Only Pear's own sound is captured (Windows per-app loopback, Windows 10 2004 or later), never notifications or voice notes from the PC. It plays about 0.35 s behind the PC; turn the PC down to avoid hearing it twice. Each device remembers it, and the TV app turns it back on by itself.
- Performance: the capture only runs while at least one device listens. About 1.5 Mbps of Wi-Fi per listening device, almost no CPU on the PC (no compression) and very little on the TV (plain audio, no GPU).
- **"Keep" stays in the same kind of music.** With *Keep ⇔* on, only records with a similar tempo **and** the same family of music or a close one light up: rock with metal, punk or blues; salsa with merengue, bachata or cumbia… never rock to salsa or country. Records whose genre isn't known yet are half lit. The choice is shared by every screen and remembered, and **Auto-DJ follows it too**: it picks the same family first, then a close one, and if nothing fits it doesn't queue a jump. *Raise* and *Lower* can still change genre on purpose.
- How: the genre of each suggested artist comes from MusicBrainz (what people file them under), else from Deezer, and is cached per artist.
- Performance: the first time an artist shows up, MusicBrainz is asked one artist per second, in the background, so a list of 10 new artists takes about 10 s to fill in; the deck works normally meanwhile. After that it's all cached. Nothing changes on the tablet or the TV.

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
