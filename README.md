# IsmaVibe Rebel Edition for YM

> **IsmaVibe is now one app.** From version 0.13, the Rebel Edition and IsmaVibe for Sonos are a single app: you pick where the music plays (🏠 Sonos at home, 📱 TIDAL on the phone, 📱 YouTube Music on the phone or 💻 Pear on a PC) and switch whenever you want. Everything from this edition is there: YouTube Music without keys, Pear Desktop, the TV app and *Escuchar aquí*. **New versions are published only at [github.com/latchdrift/IsmaVibe](https://github.com/latchdrift/IsmaVibe).** This repository stays online as it is. On Android, IsmaVibe is a different app from IsmaVibe Rebel: install it from the new repository (in Obtainium, add `https://github.com/latchdrift/IsmaVibe`) and then you can uninstall the Rebel one.
>
> **IsmaVibe ahora es una sola app.** Desde la versión 0.13, la Rebel Edition e IsmaVibe for Sonos son una sola app: eliges dónde suena la música (🏠 Sonos en casa, 📱 TIDAL en el celular, 📱 YouTube Music en el celular o 💻 Pear en un PC) y cambias cuando quieras. Todo lo de esta edición está ahí: YouTube Music sin llaves, Pear Desktop, la app del TV y *Escuchar aquí*. **Las versiones nuevas solo se publican en [github.com/latchdrift/IsmaVibe](https://github.com/latchdrift/IsmaVibe).** Este repositorio sigue en línea tal como está. En Android, IsmaVibe es una app distinta de IsmaVibe Rebel: instálala desde el repositorio nuevo (en Obtainium, agrega `https://github.com/latchdrift/IsmaVibe`) y después puedes desinstalar la Rebel.

```
        |       |
    |   |   |   |       |
    |   | | |   |   |   |
  | | | | | | | | | | | |
 =========================
          REBEL
```

> **Why "Rebel".** YouTube Music has never offered a public API. There is no official way for an independent developer to read what's playing, add a song to your queue, or build anything on top of the music you already pay for. Spotify used to leave that door open, and then closed it: first the recommendations and audio analysis for new apps, then full access only for companies with a quarter of a million monthly users, and finally a cap of five people for any independent developer.
>
> The community didn't wait for permission. [Pear Desktop](https://github.com/pear-devs/pear-desktop) is the free, open-source YouTube Music app they built, with a local API that lets other apps read the song and edit the queue. IsmaVibe Rebel Edition walks through that door. Same deck, same vibe engine, no permission asked, because none was ever offered.
>
> **Por qué "Rebel".** YouTube Music nunca ha ofrecido una API pública. No hay forma oficial de que un desarrollador independiente lea qué está sonando, agregue una canción a tu cola o construya algo sobre la música que ya pagas. Spotify sí dejaba esa puerta abierta, y la fue cerrando: primero quitó las recomendaciones y el análisis de audio a las apps nuevas, después dejó el acceso completo solo para empresas con un cuarto de millón de usuarios al mes, y al final limitó a cinco personas cualquier app de un desarrollador independiente.
>
> La comunidad no esperó permiso. [Pear Desktop](https://github.com/pear-devs/pear-desktop) es la app de YouTube Music libre y de código abierto que construyeron, con una API local que deja a otras apps leer la canción y editar la cola. IsmaVibe Rebel Edition entra por esa puerta. La misma consola, el mismo motor de vibra, sin pedir permiso, porque nunca lo ofrecieron.

> **New name: VibeDeck is now IsmaVibe.** This project was born as *VibeDeck Rebel Edition*. In December 2026 we found that many other projects already use the name VibeDeck for very different things: two music player apps in the app stores, a dating app, a hardware controller, several AI-coding tools and dozens of GitHub repositories. To give it a name of its own, it's now **IsmaVibe**, from my name, Ismael. Same app, same features, same updates: nothing changes for you, and old links keep working.
>
> **Nuevo nombre: VibeDeck ahora es IsmaVibe.** Este proyecto nació como *VibeDeck Rebel Edition*. En diciembre de 2026 nos dimos cuenta de que muchos otros desarrollos ya usan el nombre VibeDeck para cosas muy distintas: dos reproductores de música en las tiendas de apps, una app de citas, un control de hardware, varias herramientas para programar con IA y decenas de repositorios en GitHub. Para darle identidad propia, ahora se llama **IsmaVibe**, por mi nombre, Ismael. Es la misma app, con las mismas funciones y actualizaciones: para ti no cambia nada y los enlaces anteriores siguen funcionando.

**The IsmaVibe console for people who listen on YouTube Music.** A DJ-style "now playing" deck with next-song suggestions that follow the vibe of what's playing, a real Auto-DJ, lyrics, genres, BPM and key. The music plays in Pear Desktop on your PC and comes out of whatever speaker that PC uses: Bluetooth, cable, a soundbar. You drive it from any browser on your home network: a tablet, a phone, a TV or the PC itself.

*[Español abajo](#español)*

Have Sonos speakers and TIDAL? Use the original: [IsmaVibe for Sonos](https://github.com/latchdrift/IsmaVibe-Sonos).

---

## What it does

- Shows what's playing in YouTube Music: cover, title, artist, a progress bar you can drag, controls and volume.
- Suggests what comes next from the song's YouTube Music radio, and gives each one a **vibe** score from 0 to 100 that mixes **BPM** (half and double time count), **key** on the Camelot wheel DJs use, and YouTube Music's own ranking. BPM comes from Deezer and GetSongBPM, key from [GetSongBPM](https://getsongbpm.com) (free key). When no database knows a song, **manual matching** listens to its 30-second preview and estimates them.
- The closer to the center record, the better the vibe. Energy filter: **All**, **Keep ⇔**, **Up ⇧**, **Down ⇩**. **Keep** also stays in the same kind of music or a close one (rock with metal, salsa with merengue; never rock to salsa or country), and Auto-DJ follows it too.
- **Country.** Pick a country and only its artists show, searched across the song's whole radio (not just the records on screen). Auto-DJ gives them priority and, if there are none, keeps the music going with the rest. The playing artist's country shows as a flag next to BPM and key.
- **Favorites (♥).** Save the songs you love with one tap and play them again from your list, on any screen.
- **Explore a country (🌎).** Pick any country and IsmaVibe finds its music, puts first the songs closest to what's playing (BPM and key) and lets Auto-DJ take you on a trip there.
- **DJ mode (⚡).** A pixel DJ fills the screen and plays the music for you: put on one song and he keeps the vibe going, moving to each song's beat, with the BPM, key, time and your city in the corner. Some bands hide a surprise, and the DJ travels to each song's country: its flag colors on his scarf and a landscape from that part of the world.
- **Artist info (ⓘ).** Tap the *i* next to who's playing: members (Wikidata) and a short review from Wikipedia, with the link to the article.
- **Spanish or English.** Each screen follows its device's language, or pick one in *Temas → Idioma*.
- **Temas (Styles and Colors).** One button with two sections: three layouts for the records (*Original* around the turntable, *Row* below a bigger turntable, *List* in a column) and five palettes for the whole room: Original, Ocean, Fire, Emerald and **To the beat**, where each song takes the color of its key on the Camelot wheel and the background light pulses on its BPM. Each screen remembers its choice.
- **iPhone and iPad.** Open the deck's address in Safari and choose *Share → Add to Home Screen*: it opens like an app, with its own icon. iOS stops web sound when the screen locks.
- **Play next**, **Play now** and **Add to end**, with the spot your song landed in and when it plays.
- **Auto-DJ**: *Always* (default) puts the best match right after each song, unless someone already queued something during it: people go first. *Off* only suggests. (*End of queue* rarely triggers here, because YouTube Music keeps filling its own queue.)
- **Genre and sub-genres**, **lyrics mode** (karaoke-style, from [LRCLIB](https://lrclib.net)), **night mode**, quick guide, TV remote navigation, full and lite visuals per device.

## How it works

```
 Pear Desktop (YouTube Music)  ◄── local API ──►  IsmaVibe server  ◄── browser ──►  tablet / phone / TV
         │                                              │
     speaker                          YouTube Music radio · Deezer · GetSongBPM
                                        MusicBrainz · LRCLIB
```

IsmaVibe never plays or downloads YouTube audio. It only tells Pear Desktop what to queue, the same way you would by clicking.

## Quick start (Windows)

1. Install Pear Desktop from its [releases page](https://github.com/pear-devs/pear-desktop/releases/latest) (on Windows the installer is still named `YouTube-Music-Web-Setup-….exe`). Sign in to YouTube Music in it.
2. In Pear: **Plugins → API Server → on**. If you don't see the menu, press **Alt**.
3. Install [Python 3.11+](https://www.python.org/downloads/), download this repo and run `scripts\start-windows.bat`.
4. Pear asks whether to allow IsmaVibe: press **Allow** (once).
5. Open the "From the tablet" address on your tablet, phone or TV browser.

Try it without anything installed: `python -m vibedeck --demo`.

## On the TV (Android TV, tablets, phones)

Install **IsmaVibe Rebel** from the [latest release](https://github.com/latchdrift/IsmaVibe-Rebel-Edition/releases/latest) (`IsmaVibe-Rebel-vX.Y.Z.apk`), or add this repo to [Obtainium](https://github.com/ImranR98/Obtainium) for updates. Open it with IsmaVibe running on the PC: it finds the PC on your Wi-Fi by itself. If it doesn't (some routers block it), type the "From the tablet" address shown in the PC's window. LG and Samsung TVs without Android can open that address in their browser.

**Sound on the TV.** Tap the speaker button (🔊 *Escuchar aquí*) and Pear's sound comes out of the TV too. Only Pear's sound is sent, never anything else from the PC (notifications, voice notes). It arrives about half a second later than on the PC, so turn the PC's volume down to avoid hearing it twice. Needs IsmaVibe and Pear on the same Windows 10 (2004 or later) or 11 PC. It uses about 1.5 Mbps of Wi-Fi per device listening; the capture only runs while someone listens.

### No PC? YouTube Music on the phone (beta, Premium)

The app can also run IsmaVibe **by itself on a phone or tablet** and drive the **YouTube Music app on that same device**, like a remote: the music plays through its speaker, headphones or Bluetooth, and the deck works as usual (vibe suggestions, BPM and key, Auto-DJ, DJ mode, Explore a country, favorites).

1. Install YouTube Music and sign in with a **Premium** account. Without Premium, YouTube Music pauses whenever it isn't on screen, and here the screen is IsmaVibe's.
2. Open IsmaVibe Rebel and tap **📱 Use YouTube Music here** (on the screen that looks for a PC).
3. The deck asks for **Notification access**. Android only shares other apps' players with apps allowed there. IsmaVibe reads no notifications; it's the same permission smartwatches and car apps use to show and control what's playing.
4. Open YouTube Music, play any song, and come back.

How it works: reading and controlling YouTube Music (play, pause, next, seek, volume) uses Android's public media-session API, the one Google Assistant and Android Auto use. A remote can't add songs to YouTube Music's own queue, so IsmaVibe keeps its own "up next" and starts each song when the current one is about to end, trying the standard ways Android offers (play from search, the song's music.youtube.com link, play from URI, the Assistant's play intent) and remembering the one your YouTube Music version accepts. To go back to a PC's console: Settings → *Show a PC's IsmaVibe console instead*.

Only on Android (iPhone and iPad don't let apps control other apps' players). Performance: very light, a local call twice a second to read the player, with no extra network. The app is bigger than before (it now carries the IsmaVibe server inside), but in PC-console mode nothing extra runs.

## Config (`config.json`)

| Key | What |
|---|---|
| `pear_host`, `pear_port` | Where Pear Desktop runs (default `127.0.0.1`, `26538`) |
| `getsongbpm_api_key` | Free key for musical key (recommended) |
| `lastfm_api_key` | Optional fallback for suggestions |
| `autodj` | `always` (default), `end` or `off` |

Everything can also be set from the console's settings page. The Pear access token is kept in `vibedeck-pear.json`, next to `config.json`. Neither file is ever uploaded.

## Performance

Light on the console: small local requests to Pear and a few lookups per song, all cached. Pear Desktop itself is a full browser running YouTube Music, so the PC does the heavy lifting.

## Active-user count

IsmaVibe collects **no personal information**. Once every 24 hours, your IsmaVibe sends one tiny signal (from one of its open screens; the PC makes sure it's only once a day for the whole install) so I can know how many people are actually using it. The signal carries only:

- a random install number, made the first time IsmaVibe runs (it says nothing about you, your PC, your music or your home),
- the edition and the version.

That's all. No names, no songs, no listening history, no device details, no cookies. The count goes to [GoatCounter](https://www.goatcounter.com), an open-source counter: like any website it sees the IP address that sends the signal; it only keeps the **country** it comes from (since Dec 27, 2026, so the developer can tell his own installs apart from everyone else's), and [doesn't store the IP](https://www.goatcounter.com/help/sessions). The random number lives in `vibedeck-id.json` next to your config; delete that file and you get a new one. The code is in [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). Demo mode sends nothing.

## Honest notes

- Pear Desktop and ytmusicapi are community projects, not official. If Google changes YouTube Music, they may break until the community fixes them.
- Pear has plugins (ad blocking, downloads). IsmaVibe doesn't need or use any of them.
- YouTube, YouTube Music and Google are trademarks of Google LLC. This project is not affiliated with or endorsed by Google.

## Why I built this

I've always been a DJ in silence. The kind of person who, at a gathering, is already thinking about the next song: reading the room, knowing when to turn it up and when to let the music breathe, without ever having had a booth.

IsmaVibe was born from that: wanting the music at home to sound like someone was taking care of it. One song leading into the next without breaking the vibe, and anyone, from a tablet or a phone, able to join in.

I built it on nights and weekends, with my family as its first audience. My kids pitched in: one wanted the DJ to travel the world, and another laughed at a zombie hand that looked like a Pac-Man ghost, until we got it right. My friends tested it song by song. That's why IsmaVibe carries a little of each of them.

It's free and it will stay free. It isn't a product: it's my way of thanking music for everything it has given me. If a song it suggested ever made you close your eyes or pull someone up to dance, it was worth it.

Thanks for letting it play in your home.

— **Isma** · *latchdrift* · Bogotá · [github.com/latchdrift/IsmaVibe-Rebel-Edition](https://github.com/latchdrift/IsmaVibe-Rebel-Edition) · free software (GPL)

## Thanks

**Thanks to…** For a song to play and the next ones to show up, many pieces have to work together. These are them:

**The ones that make the music play**

- **[Pear Desktop](https://github.com/pear-devs/pear-desktop)**, the free YouTube Music app the community built, with the local API that lets other apps read the song and edit the queue.
- **[ytmusicapi](https://github.com/sigma67/ytmusicapi)**, for the catalog, the covers and each song's "radio", where the suggestions come from. Together they opened the door YouTube Music never did.
- **Android's media-session API**, the one watches and cars use, for letting IsmaVibe drive the YouTube Music app on your phone like a remote. The idea came from two open projects: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) and Google's [Media Controller Test](https://github.com/googlesamples/android-media-controller).

**The ones that give each song meaning**

- **[GetSongBPM](https://getsongbpm.com) and [Deezer](https://www.deezer.com)**, for BPM and key. With them and the **Camelot wheel**, the one DJs use to mix in harmony, IsmaVibe decides whether a song keeps, raises or lowers the energy.
- **[Last.fm](https://www.last.fm)**, for similar songs when the catalog falls short.
- **[MusicBrainz](https://musicbrainz.org) and Deezer**, for the genres made by the community and music lovers.
- **[LRCLIB](https://lrclib.net)**, the free and open lyrics database.
- **[Wikidata](https://www.wikidata.org) and [Wikipedia](https://www.wikipedia.org)**, for each artist's members, country and story. Thanks to them, *Explore a country* can travel through the music of any corner of the world.

**The ones that make it work on any screen**

- **[Python](https://www.python.org)**, the heart of IsmaVibe, and **[Chaquopy](https://chaquo.com/chaquopy/)**, which carries all of it inside an Android app.
- **Kotlin and Android's WebView**, for the TV, tablet and phone app that finds your PC on the network by itself.
- **Windows and its per-process audio capture**, which sends only Pear's sound to the TV and nothing else, and its mixer, which lets the deck set Pear's volume.
- **[GitHub Actions](https://github.com/features/actions)**, which builds and signs every version in the cloud, and **[Obtainium](https://github.com/ImranR98/Obtainium)**, which delivers it to everyone without app stores.
- **[GoatCounter](https://www.goatcounter.com)**, for counting active users without collecting a single piece of personal data.

**The ones who gave it a soul**

- **[SERRAFON](https://github.com/SERRAFON)**, who first pointed me to Pear Desktop (this edition exists because of him), designed and built *Styles and Colors* ([his module](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)), and tests every version before anyone else.
- **My family**, who listened to it, criticized it and gave it ideas: a DJ who travels the world, and a zombie hand that had to stop looking like a Pac-Man ghost.
- The **pixel DJ**, his 210 flags, his landscapes and his graveyard: all drawn by hand, dot by dot, copied from no one.

*Data licenses:* Wikidata facts are CC0; Wikipedia reviews are CC BY-SA 4.0, and each card credits and links its article. Lyrics belong to their authors and publishers.

Special thanks to [SERRAFON](https://github.com/SERRAFON), who first pointed me to Pear Desktop. That tip is the reason this edition exists.

**Tester:** [SERRAFON](https://github.com/SERRAFON) tests every Rebel version on his own setup: the pauses Pear doesn't report, the sound on the TV, the genres in *Keep*… Without him these features couldn't be confirmed.

Idea, design and decisions by latchdrift, with AI as a coding copilot.

## License

**GPL-3.0-or-later** © 2026 latchdrift — see [LICENSE](LICENSE).

---

## Español

**La consola IsmaVibe para quienes escuchan en YouTube Music.** Una consola tipo DJ que muestra lo que suena y te sugiere las siguientes según la vibra, con Auto-DJ de verdad, letras, géneros, BPM y tonalidad. La música suena en Pear Desktop en tu PC y sale por el parlante que use ese PC: Bluetooth, cable, barra de sonido. La manejas desde cualquier navegador de tu casa: tablet, celular, TV o el mismo PC.

¿Tienes Sonos y TIDAL? Usa la original: [IsmaVibe for Sonos](https://github.com/latchdrift/IsmaVibe-Sonos).

**Cómo arrancar (Windows)**
1. Instala Pear Desktop desde su [página de descargas](https://github.com/pear-devs/pear-desktop/releases/latest) (en Windows el instalador todavía se llama `YouTube-Music-Web-Setup-….exe`) y entra con tu cuenta de YouTube Music.
2. En Pear: **Plugins → API Server → activado**. Si no ves el menú, presiona **Alt**.
3. Instala [Python 3.11+](https://www.python.org/downloads/), baja este repo y corre `scripts\start-windows.bat`.
4. Pear te pregunta si permites a IsmaVibe: dale **Permitir** (una sola vez).
5. Abre la dirección "From the tablet" en el navegador de tu tablet, celular o TV.

**Temas (Estilos y Colores):** un solo botón con tres acomodos de los discos (Original, Fila y Lista) y cinco paletas, incluida *Al ritmo de la música*, que da a cada canción el color de su tonalidad y hace latir el fondo con sus BPM. Los diseñó y programó [SERRAFON](https://github.com/SERRAFON).

**Favoritas (♥):** guarda con un toque las canciones que te encantan y vuelve a ponerlas desde tu lista, en cualquier pantalla.

**Explorar un país (🌎):** elige cualquier país y IsmaVibe busca su música, pone primero las canciones más parecidas a lo que suena (BPM y tonalidad) y el Auto-DJ te lleva de viaje por allá.

**Modo DJ (⚡):** un DJ en pixeles llena la pantalla y pone la música por ti: pon una canción y él sigue con esa vibra, moviéndose al ritmo de cada canción, con BPM, tonalidad, la hora y tu ciudad en la esquina. Algunas bandas esconden una sorpresa, y el DJ viaja al país de cada canción: los colores de su bandera en la bufanda y un paisaje de esa parte del mundo.

**¿Sin PC? YouTube Music en el celular (beta, Premium):** la app puede correr IsmaVibe sola en un celular o tablet y manejar la app de YouTube Music de ese mismo equipo, como un control remoto (suena por su parlante, audífonos o Bluetooth), con todo lo demás igual: sugerencias, BPM y tonalidad, Auto-DJ, Modo DJ, Explorar un país y favoritas. En la pantalla que busca el PC toca *📱 Usar YouTube Music aquí*. Necesitas YouTube Music **Premium**: sin Premium, YouTube Music se pausa cuando no está en pantalla, y aquí la pantalla la ocupa IsmaVibe. Android te pide el *acceso a notificaciones*: IsmaVibe no lee tus notificaciones, es el mismo permiso que usan los relojes y los carros para mostrar y controlar lo que suena. Solo Android. Muy liviano: leer el reproductor es una consulta local dos veces por segundo, sin red.

**Info del artista (ⓘ):** toca la *i* junto a quien suena: integrantes (Wikidata) y una breve reseña de Wikipedia, con el enlace al artículo.

**Español o inglés:** cada pantalla sigue el idioma de su equipo, o lo eliges en *Temas → Idioma*.

**País:** elige un país y solo salen sus artistas, buscados en toda la radio de la canción; el Auto-DJ les da prioridad.

**iPhone y iPad:** abre la dirección del deck en Safari y elige *Compartir → Agregar a inicio*: se abre como una app, con su propio ícono. iOS corta el sonido web cuando se bloquea la pantalla.

**Sonido en el TV:** toca el botón del parlante (🔊 *Escuchar aquí*) y el sonido de Pear sale también por el TV. Solo se envía el de Pear, nada más del PC. Llega medio segundo después, así que baja el volumen del PC para no oírlo doble.

**En el TV:** instala **IsmaVibe Rebel** desde el [último release](https://github.com/latchdrift/IsmaVibe-Rebel-Edition/releases/latest) (`IsmaVibe-Rebel-vX.Y.Z.apk`). Ábrela con IsmaVibe corriendo en el PC: encuentra el PC sola en tu Wi-Fi. Si no lo encuentra, escribe la dirección "From the tablet" que muestra la ventana del PC.

**Qué hace:** lo mismo que IsmaVibe para Sonos. Sugerencias desde la radio de YouTube Music con puntaje de vibra, cola con *Poner después de esta*, *Sonar ya* y *Al final*, Auto-DJ (*Siempre* por defecto, respetando lo que encole la gente), género y subgéneros, modo letra, modo noche, guía rápida y manejo con el control del TV.

**Conteo de usuarios activos:** IsmaVibe **no recolecta información personal**. Cada 24 horas, tu IsmaVibe envía una sola señal diminuta (desde una de sus pantallas abiertas; el PC se asegura de que sea una sola al día por instalación) para saber cuántas personas lo están usando. Lleva solamente un número de instalación al azar (creado la primera vez que corre IsmaVibe; no dice nada de ti, de tu PC, de tu música ni de tu casa), la edición y la versión. Eso es todo: ni nombres, ni canciones, ni historial, ni datos del equipo, ni cookies. El conteo llega a [GoatCounter](https://www.goatcounter.com), un contador de código abierto: como cualquier sitio web ve la IP que envía la señal; solo guarda el **país** desde donde llega (desde el 27-dic-2026, para que el desarrollador pueda separar sus propias instalaciones de las de los demás), y [no guarda la IP](https://www.goatcounter.com/help/sessions). El número vive en `vibedeck-id.json` junto a tu configuración; si borras ese archivo, se crea uno nuevo. El código está en [`vibedeck/heartbeat.py`](vibedeck/heartbeat.py). El modo demo no envía nada.

**Notas honestas:** Pear Desktop y ytmusicapi son proyectos de la comunidad, no oficiales, y se pueden romper si Google cambia algo. IsmaVibe nunca reproduce ni descarga audio de YouTube: solo le dice a Pear qué encolar. YouTube y YouTube Music son marcas de Google LLC; este proyecto no tiene relación con Google.

Gracias especiales a [SERRAFON](https://github.com/SERRAFON), que me dio la primera pista de Pear Desktop. Gracias a esa pista existe esta edición.

**Tester:** [SERRAFON](https://github.com/SERRAFON) prueba cada versión de la Rebel en su propio equipo: las pausas que Pear no avisa, el sonido en el TV, los géneros en *Mantener*… Sin él no podríamos confirmar estas funciones.

Idea, diseño y decisiones de latchdrift, con la IA como copiloto de programación.

### Por qué lo hice

Siempre fui un DJ en silencio. De esos que en una reunión están pendientes de la siguiente canción, que leen el ambiente y saben cuándo subirle y cuándo dejar que la música respire, aunque nunca hayan tenido una cabina.

IsmaVibe nació de eso: de querer que la música de mi casa sonara como si alguien la estuviera cuidando. Que una canción llevara a la otra sin cortar la vibra, y que cualquiera, desde una tablet o un celular, pudiera sumarse.

Lo construí en mis noches y fines de semana, con mi familia como primer público. Mis hijos le pusieron ideas. Uno quiso que el DJ viajara por el mundo y otro se rió de una mano de zombi que parecía un fantasma de Pac-Man, hasta que quedó bien. Mis amigos lo probaron canción por canción. Por eso IsmaVibe tiene un poco de cada uno de ellos.

Es gratis y lo seguirá siendo. No es un producto: es mi forma de agradecerle a la música todo lo que me ha dado. Si alguna vez una canción que te sugirió te hizo cerrar los ojos o sacar a bailar a alguien, ya valió la pena.

Gracias por dejarlo sonar en tu casa.

— **Isma** · *latchdrift* · Bogotá · [github.com/latchdrift/IsmaVibe-Rebel-Edition](https://github.com/latchdrift/IsmaVibe-Rebel-Edition) · software libre (GPL)

### Agradecimientos

**Gracias a…** Para que suene una canción y aparezcan las siguientes, muchas piezas tienen que trabajar juntas. Estas son:

**Los que hacen sonar la música**

- **[Pear Desktop](https://github.com/pear-devs/pear-desktop)**, la app libre de YouTube Music que hizo la comunidad, con la API local que deja leer la canción y editar la cola.
- **[ytmusicapi](https://github.com/sigma67/ytmusicapi)**, por el catálogo, las portadas y la «radio» de cada canción, de donde salen las sugerencias. Entre las dos abrieron la puerta que YouTube Music nunca abrió.
- **Android y su API de sesiones de medios**, la misma que usan los relojes y los carros, por dejar que IsmaVibe maneje la app de YouTube Music de tu celular como un control remoto. La idea salió de dos proyectos abiertos: [KDE Connect](https://invent.kde.org/network/kdeconnect-android) y el [Media Controller Test](https://github.com/googlesamples/android-media-controller) de Google.

**Los que le dan sentido a cada canción**

- **[GetSongBPM](https://getsongbpm.com) y [Deezer](https://www.deezer.com)**, por el BPM y la tonalidad. Con esos datos y la **rueda de Camelot**, la misma que usan los DJ para mezclar en armonía, IsmaVibe decide si una canción mantiene, sube o baja la energía.
- **[Last.fm](https://www.last.fm)**, por las canciones parecidas cuando el catálogo no alcanza.
- **[MusicBrainz](https://musicbrainz.org) y Deezer**, por los géneros que hacen la comunidad y los melómanos.
- **[LRCLIB](https://lrclib.net)**, la base de letras libre y abierta.
- **[Wikidata](https://www.wikidata.org) y [Wikipedia](https://www.wikipedia.org)**, por los integrantes, el país y la historia de cada artista. Gracias a ellas, *Explorar un país* puede recorrer la música de cualquier rincón del mundo.

**Los que lo hacen funcionar en cualquier pantalla**

- **[Python](https://www.python.org)**, el corazón de IsmaVibe, y **[Chaquopy](https://chaquo.com/chaquopy/)**, que lo lleva completo adentro de una app de Android.
- **Kotlin y el WebView de Android**, por la app de TV, tablet y celular que encuentra tu PC sola en la red.
- **Windows y su captura de audio por proceso**, que manda a la TV solo el sonido de Pear, nada más, y su mezclador, que deja manejar el volumen de Pear desde la consola.
- **[GitHub Actions](https://github.com/features/actions)**, que compila y firma cada versión en la nube, y **[Obtainium](https://github.com/ImranR98/Obtainium)**, que se la lleva a todos sin tiendas de por medio.
- **[GoatCounter](https://www.goatcounter.com)**, por contar usuarios activos sin recoger un solo dato personal.

**Los que le pusieron alma**

- **[SERRAFON](https://github.com/SERRAFON)**, que me mostró Pear Desktop (por él existe esta edición), diseñó y programó *Estilos y Colores* ([su módulo](https://github.com/Serrafon/Style-and-Colors----VibeDeck-Rebel-Edition-for-YM-)) y prueba cada versión antes que nadie.
- **Mi familia**, que lo escuchó, lo criticó y le dio ideas: un DJ que viaja por el mundo, y una mano de zombi que tuvo que dejar de parecer un fantasma de Pac-Man.
- El **DJ en pixeles**, sus 210 banderas, sus paisajes y su cementerio: todo dibujado a mano, punto por punto, sin copiar a nadie.
