/* VibeDeck · idioma / language
   ---------------------------------------------------------------
   Every screen speaks its own language: the device's (navigator.language),
   or the one picked in Temas → Idioma (localStorage "vdLang").
   Spanish is the source text of the pages; in English this file swaps it
   as the page builds and changes (a MutationObserver), so the rest of the
   code doesn't need to change. Song titles, artists, lyrics, zone names
   and Wikipedia text are never touched (see NO).
   Load it in <head>, before anything else.
   window.VDLANG = "es" | "en";  window.t("texto en español") -> its English, or the same text. */
(() => {
  let pick = "auto";
  try { pick = localStorage.getItem("vdLang") || "auto"; } catch(e){}
  const sys = ((navigator.languages && navigator.languages[0]) || navigator.language || "es").toLowerCase();
  const LANG = pick === "es" || pick === "en" ? pick : (sys.startsWith("es") ? "es" : "en");
  window.VDLANG = LANG;
  window.VDLANG_PICK = pick;
  document.documentElement.lang = LANG;

  // whole paragraphs with their bold parts (the quick guide, the setup page)
  const HTML = {
    "Necesitas la app de YouTube Music con una cuenta <b>Premium</b>: sin Premium, YouTube Music se pausa cuando no está en pantalla, y aquí la pantalla la ocupa VibeDeck. La primera vez Android te pedirá dar a VibeDeck el <b>acceso a notificaciones</b>: no lee tus notificaciones, es la única forma en que Android le deja ver y controlar lo que suena.": "You need the YouTube Music app with a <b>Premium</b> account: without Premium, YouTube Music pauses when it's not on screen, and here the screen is VibeDeck's. The first time, Android will ask you to give VibeDeck <b>notification access</b>: it doesn't read your notifications, it's the only way Android lets it see and control what's playing.",
    "Guía rápida de Vibe<b>Deck</b>": "Vibe<b>Deck</b> quick guide",
    "Qué significa cada cosa. La vuelves a ver cuando quieras con el botón <b>?</b> de arriba.": "What each thing means. Open it again any time with the <b>?</b> button at the top.",
    "<b>Vibra (0–100).</b> Qué tan bien empata con la que suena: tempo, tonalidad, popularidad y lo que YouTube Music considera parecido. Más alto, mejor transición.": "<b>Vibe (0–100).</b> How well it matches what's playing: tempo, key, popularity and what YouTube Music considers similar. Higher means a smoother transition.",
    "<b>Vibra (0–100).</b> Qué tan bien empata con la que suena: tempo, tonalidad, popularidad y lo que TIDAL considera parecido. Más alto, mejor transición.": "<b>Vibe (0–100).</b> How well it matches what's playing: tempo, key, popularity and what TIDAL considers similar. Higher means a smoother transition.",
    "<b>Más cerca del vinilo = mejor vibra.</b> Las mejores rodean el disco central (la mejor arriba a la derecha, luego en sentido del reloj). Las que no caben ahí van en una segunda línea, más afuera. En los estilos <b>Fila</b> y <b>Lista</b> la mejor va primero (a la izquierda o arriba).": "<b>Closer to the record = better vibe.</b> The best ones circle the center record (the best at the top right, then clockwise). Those that don't fit go on a second ring, further out. In the <b>Row</b> and <b>List</b> styles the best comes first (on the left or at the top).",
    "<b>Sube la energía.</b> Va más rápido que la canción actual (más de 4 BPM). Para prender la fiesta.": "<b>Raises the energy.</b> Faster than the current song (more than 4 BPM). To fire up the party.",
    "<b>Mantiene la energía.</b> Tempo parecido (±4 BPM, cuenta mitad y doble tiempo). Transición suave.": "<b>Keeps the energy.</b> Similar tempo (±4 BPM, half and double time count). Smooth transition.",
    "<b>Baja la energía.</b> Más lenta que la actual. Para calmar el ambiente.": "<b>Lowers the energy.</b> Slower than the current one. To calm things down.",
    "<b>Toca un disco</b> para elegir: <b>Poner después de esta</b>, <b>Sonar ya</b> o <b>Al final de la cola</b>.": "<b>Tap a record</b> to choose: <b>Play next</b>, <b>Play now</b> or <b>Add to the end</b>.",
    "<b>Tempo</b> en pulsos por minuto (de Deezer).": "<b>Tempo</b> in beats per minute (from Deezer).",
    "<b>Tonalidad</b> en la rueda Camelot de los DJs. Números vecinos (7A, 8A, 9A) o la misma letra cambiada (8A↔8B) mezclan bien.": "<b>Key</b> on the DJs' Camelot wheel. Neighbouring numbers (7A, 8A, 9A) or the same number with the other letter (8A↔8B) mix well.",
    "<b>Género</b> (Deezer) y hasta dos <b>subgéneros</b> (MusicBrainz). Si la canción no tiene los suyos, se usan los del artista.": "<b>Genre</b> (Deezer) and up to two <b>sub-genres</b> (MusicBrainz). If the song has none of its own, the artist's are used.",
    "<b>Valor con ~</b>: estimado por VibeDeck escuchando la muestra de 30 s, porque ninguna base de datos lo tenía.": "<b>Value with ~</b>: estimated by VibeDeck from the 30 s preview, because no database had it.",
    "<b>Unmatched</b>: ni Deezer ni GetSongBPM conocen la canción. El <b>manual matching</b> la escucha y estima los datos solo.": "<b>Unmatched</b>: neither Deezer nor GetSongBPM knows the song. <b>Manual matching</b> listens to it and estimates the data by itself.",
    "<b>Todo / Mantener / Subir / Bajar</b> resalta los discos con esa energía y apaga los demás, sin moverlos de su sitio. <b>Mantener</b> además se queda en el mismo tipo de música (o uno vecino: rock con metal, salsa con merengue…), y el Auto-DJ también lo respeta.": "<b>All / Keep / Raise / Lower</b> lights up the records with that energy and dims the rest, without moving them. <b>Keep</b> also stays in the same kind of music (or a close one: rock with metal, salsa with merengue…), and Auto-DJ follows it too.",
    "<b>Info del artista</b>: junto al nombre de quien suena. Muestra los integrantes de la banda (Wikidata) y una breve reseña de Wikipedia, con el enlace al artículo.": "<b>Artist info</b>: next to the name of who's playing. Shows the band's members (Wikidata) and a short review from Wikipedia, with the link to the article.",
    "<b>País</b>: solo artistas de ese país. Busca en toda la radio de la canción, no solo en los discos de la pantalla, y el Auto-DJ les da prioridad (si no hay ninguno, la música sigue con los demás).": "<b>Country</b>: only artists from that country. It searches the song's whole radio, not just the records on screen, and Auto-DJ gives them priority (if there are none, the music goes on with the rest).",
    "<b>Auto-DJ</b>: ⏻ <b>apagado</b>, ☰↓ <b>al final de la cola</b> (agrega la mejor cuando la cola se acaba) o ∞ <b>siempre</b> (una después de cada canción, pero lo que encola la gente va primero).": "<b>Auto-DJ</b>: ⏻ <b>off</b>, ☰↓ <b>end of queue</b> (adds the best one when the queue runs out) or ∞ <b>always</b> (one after every song, but what people queue goes first).",
    "<b>En cola</b>: toca para ver la cola completa de YouTube Music. El número dice cuántas faltan.": "<b>Up next</b>: tap to see YouTube Music's whole queue. The number says how many are left.",
    "<b>En cola</b>: toca para ver la cola completa del Sonos. El número dice cuántas faltan.": "<b>Up next</b>: tap to see the Sonos's whole queue. The number says how many are left.",
    "El <b>anillo</b> alrededor del disco, la <b>aguja</b> y la <b>barra</b> muestran el avance. Arrastra la barra para moverte en la canción.": "The <b>ring</b> around the record, the <b>needle</b> and the <b>bar</b> show the progress. Drag the bar to move through the song.",
    "<b>Punto verde</b>: conectado con Pear Desktop. Si se cae la red verás <b>Reconectando…</b> y se recupera solo.": "<b>Green dot</b>: connected to Pear Desktop. If the network drops you'll see <b>Reconnecting…</b> and it recovers by itself.",
    "<b>Punto verde</b>: conectado con tu Sonos. Si se cae la red verás <b>Reconectando…</b> y se recupera solo.": "<b>Green dot</b>: connected to your Sonos. If the network drops you'll see <b>Reconnecting…</b> and it recovers by itself.",
    "<b>Modo letra</b>: el disco a la izquierda y la letra a la derecha, siguiendo la canción con la línea actual resaltada. Atrás o el mismo botón lo cierran.": "<b>Lyrics mode</b>: the record on the left and the lyrics on the right, following the song with the current line highlighted. Back or the same button closes it.",
    "<b>Escuchar aquí</b>: el sonido de Pear sale también por este equipo (la TV, una tablet…), solo el de Pear, nada más del PC. Llega medio segundo después; baja el volumen del PC para no oírlo doble. Se recuerda en cada pantalla.": "<b>Listen here</b>: Pear's sound also plays on this device (the TV, a tablet…), only Pear's, nothing else from the PC. It arrives half a second later; turn the PC down to avoid hearing it twice. Each screen remembers it.",
    "<b>Temas</b>: tres secciones en un solo botón. <b>Estilos</b>: Original (discos alrededor), Fila (disco grande y los demás en fila abajo) o Lista (los demás en columna a la derecha). <b>Colores</b>: Original, Océano, Fuego, Esmeralda o <b>Al ritmo de la música</b>, que da a cada canción el color de su tonalidad, late con su tempo y va cambiando mientras suena. <b>Idioma</b>: automático, español o inglés. Se recuerda en cada pantalla.": "<b>Themes</b>: one button with three sections. <b>Styles</b>: Original (records around), Row (a big record and the rest in a row below) or List (the rest in a column on the right). <b>Colors</b>: Original, Ocean, Fire, Emerald or <b>To the beat</b>, which gives each song the color of its key, pulses with its tempo and keeps changing while it plays. <b>Language</b>: automatic, Spanish or English. Each screen remembers its choice.",
    "<b>Favoritas</b>: toca ♥ junto a la canción que suena (o en la ventana de un disco sugerido) para guardarla. El botón ♥ de arriba abre tu lista: ▶ la pone ya, ⏭ después de la actual, y ＋ Todas las manda a la cola. Se guardan en el PC, así que las ves desde cualquier pantalla.": "<b>Favorites</b>: tap ♥ next to the playing song (or in a suggested record's window) to save it. The ♥ button at the top opens your list: ▶ plays it now, ⏭ after the current one, and ＋ All sends them to the queue. They're kept on the PC, so every screen sees them.",
    "Todavía no hay favoritas.<br>Toca ♥ junto a la canción que suena, o en la ventana de cualquier disco sugerido.": "No favorites yet.<br>Tap ♥ next to the playing song, or in any suggested record's window.",
    "<b>Modo DJ</b>: un DJ en pixeles llena la pantalla y pone la música por ti. Pon una canción y él sigue con esa vibra (Auto-DJ <b>siempre</b> + <b>Mantener</b>); se mueve al ritmo de cada canción y se queda quieto cuando la música para. Abajo a la derecha: BPM, tonalidad, la hora y tu ciudad. Al salir, todo vuelve como estaba.": "<b>DJ mode</b>: a pixel DJ fills the screen and plays the music for you. Put on one song and he follows its vibe (Auto-DJ <b>always</b> + <b>Keep</b>); he moves to each song's beat and stands still when the music stops. Bottom right: BPM, key, the time and your city. When you leave, everything goes back to how it was.",
    "<b>Modo noche</b>: todo en escala de grises, sin colores. Se recuerda en cada pantalla.": "<b>Night mode</b>: everything in greyscale, no colors. Each screen remembers it.",
    "<b>Configuración</b> (zona, llaves, efectos visuales) y <b>pantalla completa</b>.": "<b>Settings</b> (zone, keys, visual effects) and <b>full screen</b>.",
    // setup page
    "VibeDeck Rebel Edition maneja YouTube Music a través de <a href=\"https://github.com/pear-devs/pear-desktop\" target=\"_blank\" rel=\"noopener\">Pear Desktop</a>, la app libre que la comunidad construyó porque YouTube Music no ofrece una API.": "VibeDeck Rebel Edition drives YouTube Music through <a href=\"https://github.com/pear-devs/pear-desktop\" target=\"_blank\" rel=\"noopener\">Pear Desktop</a>, the free app the community built because YouTube Music offers no API.",
    "Instala Pear Desktop desde su <a href=\"https://github.com/pear-devs/pear-desktop/releases/latest\" target=\"_blank\" rel=\"noopener\">página de descargas</a> (en Windows el instalador se llama <b>YouTube-Music-Web-Setup-….exe</b>) y entra con tu cuenta de YouTube Music.": "Install Pear Desktop from its <a href=\"https://github.com/pear-devs/pear-desktop/releases/latest\" target=\"_blank\" rel=\"noopener\">downloads page</a> (on Windows the installer is called <b>YouTube-Music-Web-Setup-….exe</b>) and sign in with your YouTube Music account.",
    "En Pear, abre <b>Plugins → API Server</b> y actívalo (si no ves el menú, presiona <b>Alt</b>).": "In Pear, open <b>Plugins → API Server</b> and turn it on (if you don't see the menu, press <b>Alt</b>).",
    "La primera vez que VibeDeck se conecte, Pear te pregunta si lo permites: dale <b>Permitir</b>.": "The first time VibeDeck connects, Pear asks whether to allow it: press <b>Allow</b>.",
    "Para que la vibra use el tempo y la tonalidad (rueda Camelot). El BPM llega de Deezer sin hacer nada; la tonalidad necesita una llave gratuita de <a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM.com</a>.": "So the vibe uses tempo and key (Camelot wheel). BPM comes from Deezer with nothing to do; the key needs a free key from <a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM.com</a>.",
    "Entra a <a href=\"https://getsongbpm.com/api\" target=\"_blank\" rel=\"noopener\">getsongbpm.com/api</a> y pide tu llave con tu correo.": "Go to <a href=\"https://getsongbpm.com/api\" target=\"_blank\" rel=\"noopener\">getsongbpm.com/api</a> and request your key with your email.",
    "Como enlace de vuelta (backlink) puedes usar la página del proyecto: <b>github.com/latchdrift/VibeDeck-Rebel-Edition#credits</b>.": "As the backlink you can use the project's page: <b>github.com/latchdrift/VibeDeck-Rebel-Edition#credits</b>.",
    "Como enlace de vuelta (backlink) puedes usar la página del proyecto: <b>github.com/latchdrift/Sonos-VibeDeck#credits</b>.": "As the backlink you can use the project's page: <b>github.com/latchdrift/Sonos-VibeDeck#credits</b>.",
    "Datos de BPM y tonalidad: <a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM.com</a> y Deezer.": "BPM and key data: <a href=\"https://getsongbpm.com\" target=\"_blank\" rel=\"noopener\">GetSongBPM.com</a> and Deezer.",
    "Entra a <a href=\"https://developer.tidal.com/dashboard\" target=\"_blank\" rel=\"noopener\">developer.tidal.com/dashboard</a> con tu cuenta de TIDAL (Google, Apple o correo).": "Go to <a href=\"https://developer.tidal.com/dashboard\" target=\"_blank\" rel=\"noopener\">developer.tidal.com/dashboard</a> with your TIDAL account (Google, Apple or email).",
    "Toca <b>Create New App</b>, ponle un nombre (por ejemplo \"VibeDeck\") y créala.": "Tap <b>Create New App</b>, give it a name (for example \"VibeDeck\") and create it.",
    "Copia el <b>Client ID</b> y el <b>Client Secret</b> aquí abajo.": "Copy the <b>Client ID</b> and the <b>Client Secret</b> below.",
  };

  // single texts: buttons, labels, titles, messages
  const TXT = {
    "Mis favoritas: las canciones que guardaste con ♥": "My favorites: the songs you saved with ♥", "Favoritas": "Favorites",
    "Guardar en favoritas": "Save to favorites", "Quitar de favoritas": "Remove from favorites",
    "Poner todas al final de la cola": "Add them all to the end of the queue", "＋ Todas": "＋ All",
    "♡ Guardar en favoritas": "♡ Save to favorites", "♥ En favoritas (tocar para quitar)": "♥ In favorites (tap to remove)",
    "Sonar ya": "Play now", "Poner después de esta": "Play after this one", "Quitada de favoritas": "Removed from favorites",
    "Esta canción no se puede guardar: no tiene un número para volver a ponerla": "This song can't be saved: it has no id to play it again",
    "Modo DJ": "DJ mode", "Modo DJ: el DJ pone la música por ti": "DJ mode: the DJ plays the music for you", "Salir del Modo DJ": "Leave DJ mode",
    "Pon una canción y el DJ sigue con esa vibra": "Play one song and the DJ takes it from there",
    "⚡ Pon una canción y el DJ sigue con esa vibra": "⚡ Play one song and the DJ takes it from there",
    "⚡ El DJ toma el control: sigue la vibra de lo que suena": "⚡ The DJ takes over: following the vibe of what's playing",
    "El DJ toma el control: sigue la vibra de lo que suena": "The DJ takes over: following the vibe of what's playing",
    "⚡ Saliste del Modo DJ": "⚡ You left DJ mode",
    // header, controls, menus
    "Conectando…": "Connecting…", "Reconectando…": "Reconnecting…", "Zona": "Zone", "Auto-DJ apagado": "Auto-DJ off",
    "Apagado": "Off", "Siempre": "Always", "Auto-DJ al final de la cola": "Auto-DJ at the end of the queue", "Auto-DJ siempre": "Auto-DJ always",
    "Auto-DJ: agrega solo la canción con mejor vibra": "Auto-DJ: adds the best-vibe song by itself",
    "Al final de la cola: agrega la mejor cuando la cola se acaba": "End of queue: adds the best one when the queue runs out",
    "Siempre: elige la siguiente de cada canción (lo que encola la gente va primero)": "Always: picks the next one after every song (what people queue goes first)",
    "Letra de la canción": "Song lyrics", "Letra": "Lyrics", "Letras de LRCLIB.net": "Lyrics from LRCLIB.net", "♪ Letra": "♪ Lyrics",
    "Escuchar aquí: el sonido de Pear sale por este equipo (TV, tablet…)": "Listen here: Pear's sound plays on this device (TV, tablet…)",
    "Temas: estilos (cómo se acomodan los discos), colores del entorno e idioma": "Themes: styles (how the records are laid out), colors and language",
    "Temas": "Themes", "Estilos": "Styles", "Colores": "Colors", "Idioma": "Language",
    "Modo noche: todo en escala de grises": "Night mode: everything in greyscale",
    "Guía rápida: qué significa cada símbolo": "Quick guide: what each symbol means", "Guía rápida": "Quick guide",
    "Nuevas sugerencias": "New suggestions", "Configuración": "Settings", "Pantalla completa": "Full screen",
    "Quién es este artista: integrantes y una breve reseña": "Who this artist is: members and a short review",
    "Información del artista": "Artist info", "Info del artista": "Artist info",
    "Todo": "All", "Mantener ⇔": "Keep ⇔", "Subir ⇧": "Raise ⇧", "Bajar ⇩": "Lower ⇩", "Mantener": "Keep",
    "Elige un país: VibeDeck busca su música y pone primero la que más se parece a lo que suena": "Pick a country: VibeDeck finds its music and puts first what's closest to what's playing",
    "País": "Country", "🌎 Todos": "🌎 All", "EN COLA": "UP NEXT", "En cola": "Up next", "Ver la cola completa": "See the whole queue", "Cola": "Queue",
    "Toca para ver el detalle": "Tap to see the details", "Esperando la canción actual…": "Waiting for the current song…",
    "Anterior": "Previous", "Siguiente": "Next", "Play/Pausa": "Play/Pause", "Volumen": "Volume", "Bajar volumen": "Volume down", "Subir volumen": "Volume up",
    "Arrastra o toca para mover la canción": "Drag or tap to move through the song", "Actualizar": "Refresh", "Cerrar": "Close", "Cancelar": "Cancel",
    "⏭ Poner después de esta": "⏭ Play next", "▶ Sonar ya": "▶ Play now", "＋ Al final de la cola": "＋ Add to the end",
    "Poner después de esta": "Play next", "Sonar ya": "Play now", "Al final de la cola": "Add to the end",
    "Debajo de la canción que suena": "Under the song that's playing", "Los discos que giran alrededor": "The records spinning around",
    "Controles": "Controls", "TOCA": "TAP", "Género": "Genre", "Tempo": "Tempo", "Tonalidad": "Key", "¡Entendido!": "Got it!",
    "Escuchar aquí": "Listen here", "Modo letra": "Lyrics mode", "Modo noche": "Night mode", "Ya sonaron": "Already played",
    // themes menu (styles, colors, language)
    "El tocadiscos al centro, rodeado de discos": "The turntable in the middle, surrounded by records", "Fila": "Row", "Lista": "List",
    "Disco más grande y los demás en una fila abajo": "A bigger record and the rest in a row below",
    "Disco a la izquierda y los demás en columna a la derecha": "Record on the left and the rest in a column on the right",
    "Rosa y morado": "Pink and purple", "Océano": "Ocean", "Turquesa y azul": "Turquoise and blue", "Fuego": "Fire", "Naranja y rojo": "Orange and red",
    "Esmeralda": "Emerald", "Verde y aguamarina": "Green and aquamarine", "Al ritmo de la música": "To the beat",
    "El fondo cambia de color con cada canción y late con su tempo": "The background changes color with each song and pulses with its tempo",
    "Automático": "Automatic", "Según el idioma de este equipo": "Follows this device's language", "Español": "Español", "English": "English",
    "Estilo original": "Original style", "Estilo fila": "Row style", "Estilo lista": "List style", "Colores originales": "Original colors",
    // dynamic messages
    "Buscando discos con la misma vibra…": "Looking for records with the same vibe…", "Buscando la letra…": "Looking for the lyrics…",
    "No encontré la letra de esta canción.": "I couldn't find the lyrics for this song.", "No pude traer la letra. Reintentando…": "Couldn't get the lyrics. Retrying…",
    "Cargando género…": "Loading genre…", "Nada en esa dirección para esta canción.": "Nothing that way for this song.",
    "Sin sugerencias para esta canción todavía.": "No suggestions for this song yet.", "Reintentando sugerencias…": "Retrying suggestions…",
    "Nada de ese país en la radio de esta canción (todavía).": "Nothing from that country in this song's radio (yet).",
    "Reconectando con Pear Desktop…": "Reconnecting to Pear Desktop…", "Reconectando con VibeDeck…": "Reconnecting to VibeDeck…", "Reconectando con tu Sonos…": "Reconnecting to your Sonos…",
    "Dale «Permitir» en la ventana de Pear Desktop": "Press «Allow» in the Pear Desktop window", "Pear no dio permiso · se volverá a pedir": "Pear didn't allow it · it will ask again",
    "Sin WiFi · acércate a la red de la casa": "No Wi-Fi · get close to the home network", "✓ Conectado de nuevo": "✓ Connected again",
    "No se pudo mover la canción": "Couldn't move the song", "No hay más canciones en la cola.": "No more songs in the queue.",
    "La cola está vacía después de esta canción.": "The queue is empty after this song.", "YouTube Music no tiene cola ahora.": "YouTube Music has no queue right now.",
    "· YouTube Music no tiene cola": "· YouTube Music has no queue", "· Sonos no está usando su cola": "· Sonos isn't using its queue",
    "✓ Suena después de esta": "✓ Plays after this one", "¡Sonando ya! ▶": "Playing now! ▶",
    "🌎 Artistas de todos los países": "🌎 Artists from every country", "🌙 Modo noche": "🌙 Night mode", "Colores de vuelta": "Colors are back",
    "🔈 El sonido vuelve solo al PC": "🔈 Sound goes back to the PC only", "Este equipo no puede reproducir el sonido": "This device can't play the sound",
    "🔊 Sonando aquí. Baja el volumen del PC para no oírlo doble.": "🔊 Playing here. Turn the PC down to avoid hearing it twice.",
    "Auto-DJ: entra cuando se acabe la cola": "Auto-DJ: steps in when the queue runs out", "Auto-DJ: elige la siguiente de cada canción": "Auto-DJ: picks the next one after every song",
    "Escuchando las muestras de Deezer para estimar BPM y tonalidad. Se apaga solo cuando la siguiente canción ya tenga datos.": "Listening to Deezer's previews to estimate BPM and key. It turns itself off when the next song already has data.",
    "Estimar BPM y tonalidad escuchando la muestra de 30 s de Deezer": "Estimate BPM and key by listening to Deezer's 30 s preview",
    "Sin BPM ni tonalidad en Deezer ni GetSongBPM: VibeDeck escucha la muestra de 30 s y los estima solo (los valores salen con ~).": "No BPM or key in Deezer or GetSongBPM: VibeDeck listens to the 30 s preview and estimates them (the values show with ~).",
    "Sin BPM ni tonalidad en Deezer / GetSongBPM para esta canción": "No BPM or key in Deezer / GetSongBPM for this song",
    "Estimado escuchando la muestra de 30 s de Deezer (manual matching)": "Estimated from Deezer's 30 s preview (manual matching)",
    "Género: Deezer · Subgéneros: MusicBrainz": "Genre: Deezer · Sub-genres: MusicBrainz", "Género: Deezer": "Genre: Deezer",
    "Género del artista (GetSongBPM)": "Artist's genre (GetSongBPM)", "Subgéneros del artista (MusicBrainz)": "Artist's sub-genres (MusicBrainz)",
    // artist card
    "Buscando quién es…": "Looking up who this is…", "No encontré información sobre este artista en Wikipedia.": "I couldn't find information about this artist on Wikipedia.",
    "No se pudo consultar ahora. Intenta en un momento.": "Couldn't look it up right now. Try again in a moment.", "No hay reseña ni integrantes registrados todavía.": "No review or members listed yet.",
    "Integrantes": "Members", "Antes estuvieron": "Former members", "Reseña": "Review", "Banda": "Band", "Artista": "Artist",
    // server messages that come in English: Spanish screens get them in Spanish (see ES)
    // setup page
    "VibeDeck · Configuración": "VibeDeck · Settings", "· Configuración": "· Settings", "Volver": "Back", "Guardar": "Save",
    "Pear Desktop (YouTube Music)": "Pear Desktop (YouTube Music)", "Equipo con Pear": "Computer with Pear", "Puerto": "Port",
    "Si Pear corre en este mismo PC, deja 127.0.0.1. Las sugerencias salen de la radio de YouTube Music, sin llaves ni cuentas extra.": "If Pear runs on this same PC, leave 127.0.0.1. Suggestions come from YouTube Music's radio, with no extra keys or accounts.",
    "Las sugerencias usan el catálogo de TIDAL. Necesitas tus propias llaves de desarrollador (gratis, toma 2 minutos). No es tu contraseña de TIDAL.": "Suggestions use TIDAL's catalog. You need your own developer keys (free, takes 2 minutes). It's not your TIDAL password.",
    "País (código de 2 letras)": "Country (2-letter code)", "Zona (opcional)": "Zone (optional)", "IP de un parlante (opcional)": "A speaker's IP (optional)", "Sala": "Living room",
    "Normalmente VibeDeck encuentra tus parlantes solo. Si no los encuentra, escribe la IP de cualquiera de ellos (app de Sonos → Configuración → Sistema → Acerca de mi sistema).": "VibeDeck usually finds your speakers by itself. If it doesn't, type the IP of any of them (Sonos app → Settings → System → About My System).",
    "BPM y tonalidad (recomendado)": "BPM and key (recommended)", "API key de GetSongBPM": "GetSongBPM API key", "Activa la llave desde el correo y pégala aquí.": "Activate the key from the email and paste it here.",
    "Last.fm (opcional)": "Last.fm (optional)", "API key de Last.fm": "Last.fm API key",
    "Solo para sugerir cuando YouTube Music no da radio para la canción.": "Only to suggest when YouTube Music gives no radio for the song.",
    "Solo para sugerir cuando la canción no viene de TIDAL.": "Only to suggest when the song doesn't come from TIDAL.",
    "Rango del BPM en pantalla": "BPM range on screen", "Como viene": "As it comes", "90–180 (rápidos)": "90–180 (fast)",
    "Las bases de datos a veces dan el doble o la mitad del tempo que se siente. Con un rango, VibeDeck muestra cada BPM dentro de él, como hacen muchos programas de DJ. Solo cambia el número en pantalla: la vibra y el Auto-DJ ya cuentan mitad y doble tiempo como compatibles. Viene activado en 78–156 porque YouTube Music no entrega el código ISRC de las canciones: VibeDeck las busca por nombre en Deezer y GetSongBPM, y así llegan más tempos al doble o a la mitad (una balada de bluegrass a 172 en vez de 86).": "Databases sometimes give double or half the tempo you feel. With a range, VibeDeck shows every BPM inside it, as many DJ programs do. Only the number on screen changes: the vibe and Auto-DJ already count half and double time as compatible. It comes set to 78–156 because YouTube Music doesn't give the songs' ISRC code: VibeDeck looks them up by name in Deezer and GetSongBPM, so more tempos arrive doubled or halved (a bluegrass ballad at 172 instead of 86).",
    "Las bases de datos a veces dan el doble o la mitad del tempo que se siente. Con un rango, VibeDeck muestra cada BPM dentro de él, como hacen muchos programas de DJ. Solo cambia el número en pantalla: la vibra y el Auto-DJ ya cuentan mitad y doble tiempo como compatibles. Viene apagado porque con TIDAL las canciones se identifican por su código ISRC y los tempos llegan casi siempre bien.": "Databases sometimes give double or half the tempo you feel. With a range, VibeDeck shows every BPM inside it, as many DJ programs do. Only the number on screen changes: the vibe and Auto-DJ already count half and double time as compatible. It comes off because with TIDAL songs are identified by their ISRC code and tempos almost always arrive right.",
    "Manual matching automático": "Automatic manual matching",
    "Cuando una canción no tiene BPM ni tonalidad, VibeDeck escucha su muestra de 30 s y los estima solo (salen con ~).": "When a song has no BPM or key, VibeDeck listens to its 30 s preview and estimates them (they show with ~).",
    "Efectos visuales en esta pantalla": "Visual effects on this screen", "Completo": "Full", "Liviano": "Lite",
    "Completo: fondo con la carátula difuminada y todos los discos girando. Liviano: igual de bonito pero más simple, para TVs y equipos con poca potencia. En automático VibeDeck elige solo.": "Full: blurred cover in the background and every record spinning. Lite: just as nice but simpler, for TVs and low-power devices. On automatic VibeDeck chooses by itself.",
    "Se guarda solo en este dispositivo.": "Saved only on this device.", "Volver a medir este equipo": "Measure this device again",
    "¿Dónde suena la música?": "Where does the music play?", "YouTube Music aquí": "YouTube Music here", "Pear en un PC": "Pear on a PC",
    "Mejor ver la consola de un PC con VibeDeck": "Show a PC's VibeDeck console instead",
    "VibeDeck puede manejar la app de YouTube Music de este mismo celular o tablet, como un control remoto: suena por su parlante, audífonos o Bluetooth. O puede manejar Pear Desktop en un PC.": "VibeDeck can drive the YouTube Music app on this same phone or tablet, like a remote: it plays through its speaker, headphones or Bluetooth. Or it can drive Pear Desktop on a PC.",
    "Modo demo": "Demo mode", "Pruébalo sin parlantes ni cuentas, con música de mentiras.": "Try it with no speakers or accounts, with make-believe music.",
    "Ahora: completo (en el navegador).": "Now: full (in the browser).", "Ahora: liviano, porque este equipo es de 32 bits o tiene poca memoria.": "Now: lite, because this device is 32-bit or low on memory.",
    "Se medirá la próxima vez que abras la consola.": "It will be measured the next time you open the deck.", "Listo, se medirá al volver a la consola": "Done, it will be measured when you go back to the deck",
    "¡Listo! Abriendo VibeDeck…": "Done! Opening VibeDeck…", "Guardado. Faltan las llaves de TIDAL para tener sugerencias (o activa el modo demo).": "Saved. TIDAL keys are still missing for suggestions (or turn on demo mode).",
    "•••••• guardado (déjalo vacío para no cambiarlo)": "•••••• saved (leave it empty to keep it)",
  };

  // texts built with data: [regex on the whole text, English]
  const PAT = [
    [/^(.*)Solo artistas de (.+)$/, "$1Only artists from $2"],
    [/^✓ Agregada en el puesto (\d+)(.*)$/, "✓ Added at position $1$2"],
    [/^⚡ Auto-DJ agregó: (.*)$/, "⚡ Auto-DJ added: $1"],
    [/^No se pudo agregar: (.*)$/, "Couldn't add: $1"], [/^No se pudo cambiar Auto-DJ: (.*)$/, "Couldn't change Auto-DJ: $1"],
    [/^No se pudo: (.*)$/, "Couldn't: $1"], [/^No se pudo leer la cola \((.*)\)$/, "Couldn't read the queue ($1)"],
    [/^No se pudo guardar: (.*)$/, "Couldn't save: $1"], [/^No se pudo leer la configuración: (.*)$/, "Couldn't read the settings: $1"],
    [/^Ahora: (liviano|completo), la prueba midió (\d+) cuadros por segundo\.$/, (m, a, b) => `Now: ${a === "liviano" ? "lite" : "full"}, the test measured ${b} frames per second.`],
    [/^🎨 (.+) · cambia con cada canción y su tempo$/, (m, a) => `🎨 ${TXT[a] || a} · changes with each song and its tempo`],
    [/^🎨 (.+)$/, (m, a) => `🎨 ${TXT[a] || a}`],
    [/^Integrantes y datos: (.*)$/, "Members and data: $1"],
  ];
  // pieces inside longer texts (toasts, the queue line)
  const PART = [
    ["♥ Guardada en favoritas: ", "♥ Saved to favorites: "], [" favoritas al final de la cola", " favorites to the end of the queue"],
    ["No se pudo guardar: ", "Couldn't save it: "], ["No se pudo poner: ", "Couldn't play it: "],
    ["✓ Suena después de esta", "✓ Plays after this one"],
    [" · suena en ~", " · plays in ~"], [" por sonar", " to go"], ["· Auto-DJ eligió:", "· Auto-DJ picked:"],
    ["  ·  toca EN COLA para verla", "  ·  tap UP NEXT to see it"], ["· toca EN COLA para verla", "· tap UP NEXT to see it"],
    [" activa ", " active "], ["–hoy", "–today"], ["Banda · ", "Band · "], ["Artista · ", "Artist · "],
  ];
  // the few server messages written in English, for Spanish screens
  const ES = {
    "Play something in Pear Desktop to get suggestions.": "Pon algo a sonar en Pear Desktop para ver sugerencias.",
    "Play something in YouTube Music to get suggestions.": "Pon algo a sonar en YouTube Music para ver sugerencias.",
    "Configure TIDAL (or Last.fm) in config.json to get suggestions.": "Configura TIDAL (o Last.fm) en la configuración para ver sugerencias.",
    "Auto-DJ: no suggestion available for this song": "Auto-DJ: no hay sugerencias para esta canción",
    "Auto-DJ: nothing in the same kind of music for this song": "Auto-DJ: nada del mismo tipo de música para esta canción",
  };

  window.t = s => (LANG === "en" ? (TXT[s] || s) : (ES[s] || s));

  // never translate what comes from outside: song titles, artists, lyrics, zones, Wikipedia
  const NO = ".t,.a,#title,#sub,#lyrlines,#lyrnote,.bio,.mem,#artcard h2,#artcard .src,#genre,#lyrgenre,#room,#sart,.slabel,.qi,.notr";
  const norm = s => s.replace(/\s+/g, " ").trim();
  const skip = el => !el || (el.closest && el.closest(NO)) || /^(SCRIPT|STYLE|TEXTAREA|INPUT)$/.test(el.nodeName);

  function textFor(s){
    if (LANG !== "en") return ES[s];
    if (TXT[s]) return TXT[s];
    for (const [re, to] of PAT) if (re.test(s)) return s.replace(re, to);
    let out = s, hit = false;
    for (const [a, b] of PART) if (out.includes(a)){ out = out.split(a).join(b); hit = true; }
    return hit ? out : null;
  }
  function doText(n){
    const raw = n.nodeValue, s = norm(raw);
    if (!s || skip(n.parentElement)) return;
    const to = textFor(s);
    if (to && to !== s){ const lead = raw.match(/^\s*/)[0], tail = raw.match(/\s*$/)[0]; n.nodeValue = lead + to + tail; }
  }
  function doAttrs(el){
    if (skip(el) && el.nodeName !== "INPUT") return;
    for (const a of ["title", "aria-label", "placeholder"]){
      const v = el.getAttribute && el.getAttribute(a);
      if (v){ const to = textFor(norm(v)); if (to && to !== v) el.setAttribute(a, to); }
    }
  }
  function doEl(el){
    if (el.nodeType !== 1 || skip(el)) return;
    if (LANG === "en" && el.childElementCount && /^(P|H2|H4|LI|LABEL|SMALL|DIV)$/.test(el.nodeName)){
      const to = HTML[norm(el.innerHTML)];
      if (to){ el.innerHTML = to; }
    }
    doAttrs(el);
    for (const c of el.querySelectorAll("*")) doAttrs(c);
    if (LANG === "en"){
      for (const p of el.querySelectorAll("p,h2,h4,li,label,small,div")){
        if (!p.childElementCount || skip(p)) continue;
        const to = HTML[norm(p.innerHTML)];
        if (to) p.innerHTML = to;
      }
    }
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) doText(n);
  }
  let busy = false;
  const mo = new MutationObserver(list => {
    if (busy) return;
    busy = true;
    try {
      for (const m of list){
        if (m.type === "characterData") doText(m.target);
        else if (m.type === "attributes") doAttrs(m.target);
        else m.addedNodes.forEach(n => n.nodeType === 3 ? doText(n) : doEl(n));
      }
    } finally { busy = false; }
  });
  mo.observe(document.documentElement, {childList: true, subtree: true, characterData: true,
                                        attributes: true, attributeFilter: ["title", "aria-label", "placeholder"]});
  // anything already parsed before this ran
  if (document.body) doEl(document.body);
  document.addEventListener("DOMContentLoaded", () => { doEl(document.body); if (LANG === "en") document.title = TXT[document.title] || document.title; });

  // Temas → Idioma: each screen picks its own; the page reloads in the new language
  window.VDLangSet = v => {
    try { localStorage.setItem("vdLang", v); } catch(e){}
    location.reload();
  };
})();
