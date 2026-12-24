package io.github.latchdrift.vibedeckrebel

import android.app.SearchManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.media.AudioManager
import android.media.MediaMetadata
import android.media.session.MediaController
import android.media.session.MediaSessionManager
import android.media.session.PlaybackState
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.provider.MediaStore
import android.provider.Settings
import android.service.notification.NotificationListenerService
import android.util.Log
import androidx.core.app.NotificationManagerCompat
import org.json.JSONObject
import java.io.ByteArrayOutputStream

/**
 * Lets IsmaVibe drive the YouTube Music app on this same phone or tablet, the way
 * a remote control does, through Android's public media session API
 * (the same one used by Bluetooth headsets, Android Auto and smartwatches).
 *
 * Android only shares other apps' media sessions with apps the user has
 * allowed as a "notification listener" (Settings → Notification access).
 * IsmaVibe's listener reads no notifications: it exists only to unlock
 * MediaSessionManager.getActiveSessions().
 *
 * The Python server calls these functions through Chaquopy and gets
 * plain JSON back. Ideas taken from open-source remotes: KDE Connect's
 * MprisReceiver plugin (session discovery, position estimate) and
 * Google's Media Controller Test app (play-from-search / play-from-URI).
 */
object MediaBridge {
    private const val TAG = "IsmaVibe/Media"
    const val APP = "com.google.android.apps.youtube.music"

    private lateinit var app: Context
    private val main = Handler(Looper.getMainLooper())

    @JvmStatic
    fun init(ctx: Context) {
        app = ctx.applicationContext
    }

    // ---------------------------------------------------------- permission
    @JvmStatic
    fun hasAccess(): Boolean =
        ::app.isInitialized && NotificationManagerCompat.getEnabledListenerPackages(app).contains(app.packageName)

    /** Opens Android's "Notification access" screen so the user can allow IsmaVibe. */
    @JvmStatic
    fun openAccessSettings() {
        val i = Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try { app.startActivity(i) } catch (e: Exception) { Log.w(TAG, "no access settings screen", e) }
    }

    @JvmStatic
    fun appInstalled(): Boolean = try {
        app.packageManager.getPackageInfo(APP, 0); true
    } catch (e: Exception) { false }

    @JvmStatic
    fun openApp() {
        app.packageManager.getLaunchIntentForPackage(APP)?.let {
            it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            try { app.startActivity(it) } catch (e: Exception) { Log.w(TAG, "can't open YouTube Music", e) }
        }
    }

    /** Brings IsmaVibe back to the front (after a link opened YouTube Music). */
    @JvmStatic
    fun showDeck() {
        val i = Intent(app, MainActivity::class.java)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_REORDER_TO_FRONT)
        try { app.startActivity(i) } catch (e: Exception) { Log.d(TAG, "can't return to the deck", e) }
    }

    // ------------------------------------------------------------ sessions
    private fun sessions(): List<MediaController> {
        if (!hasAccess()) return emptyList()
        return try {
            val msm = app.getSystemService(Context.MEDIA_SESSION_SERVICE) as MediaSessionManager
            msm.getActiveSessions(ComponentName(app, MediaListener::class.java))
        } catch (e: SecurityException) {
            emptyList()
        }
    }

    /** YouTube Music's session if it has one, otherwise whatever is playing (any player app). */
    private fun controller(): MediaController? {
        val all = sessions()
        return all.firstOrNull { it.packageName == APP }
            ?: all.firstOrNull { it.playbackState?.state == PlaybackState.STATE_PLAYING }
            ?: all.firstOrNull()
    }

    private fun audio() = app.getSystemService(Context.AUDIO_SERVICE) as AudioManager

    /** Where the song is now: Android only reports the position at the last
     *  change, so add the time since then (as every remote does). */
    private fun position(ps: PlaybackState?): Long {
        if (ps == null) return 0
        var pos = ps.position
        if (ps.state == PlaybackState.STATE_PLAYING && ps.lastPositionUpdateTime > 0) {
            pos += ((SystemClock.elapsedRealtime() - ps.lastPositionUpdateTime) * ps.playbackSpeed).toLong()
        }
        return maxOf(0L, pos)
    }

    private fun stateName(s: Int?): String = when (s) {
        PlaybackState.STATE_PLAYING, PlaybackState.STATE_BUFFERING,
        PlaybackState.STATE_CONNECTING, PlaybackState.STATE_FAST_FORWARDING,
        PlaybackState.STATE_REWINDING, PlaybackState.STATE_SKIPPING_TO_NEXT,
        PlaybackState.STATE_SKIPPING_TO_PREVIOUS,
        PlaybackState.STATE_SKIPPING_TO_QUEUE_ITEM -> if (s == PlaybackState.STATE_PLAYING) "PLAYING" else "TRANSITIONING"
        PlaybackState.STATE_PAUSED -> "PAUSED_PLAYBACK"
        else -> "STOPPED"
    }

    private fun artUri(md: MediaMetadata?): String {
        if (md == null) return ""
        for (k in listOf(MediaMetadata.METADATA_KEY_ALBUM_ART_URI, MediaMetadata.METADATA_KEY_ART_URI,
                         MediaMetadata.METADATA_KEY_DISPLAY_ICON_URI)) {
            val v = md.getString(k)
            if (!v.isNullOrBlank() && (v.startsWith("http://") || v.startsWith("https://"))) return v
        }
        return ""
    }

    // The cover, when the player shares it as a picture instead of a link.
    // Made once per song (a small JPEG), served by the deck at /api/localart.
    @Volatile private var artKey = ""
    @Volatile private var artJpeg: ByteArray? = null

    private fun localArt(md: MediaMetadata?, key: String): String {
        if (md == null || key.isBlank()) return ""
        if (key == artKey) return if (artJpeg != null) key.hashCode().toUInt().toString(16) else ""
        val bmp: Bitmap? = md.getBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART)
            ?: md.getBitmap(MediaMetadata.METADATA_KEY_ART)
            ?: md.getBitmap(MediaMetadata.METADATA_KEY_DISPLAY_ICON)
        artKey = key
        artJpeg = null
        if (bmp == null) return ""
        return try {
            val side = maxOf(bmp.width, bmp.height)
            val small = if (side > 600) Bitmap.createScaledBitmap(
                bmp, bmp.width * 600 / side, bmp.height * 600 / side, true) else bmp
            val out = ByteArrayOutputStream()
            small.compress(Bitmap.CompressFormat.JPEG, 85, out)
            artJpeg = out.toByteArray()
            key.hashCode().toUInt().toString(16)
        } catch (e: Exception) {
            Log.d(TAG, "cover not readable", e); ""
        }
    }

    @JvmStatic
    fun artBytes(): ByteArray? = artJpeg

    /** Everything the deck needs, as JSON. Cheap: one binder call per field. */
    @JvmStatic
    fun state(): String {
        val o = JSONObject()
        o.put("access", hasAccess())
        o.put("app_installed", appInstalled())
        val am = audio()
        val max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        o.put("volume", am.getStreamVolume(AudioManager.STREAM_MUSIC) * 100 / max)
        val c = controller() ?: return o.put("state", "STOPPED").toString()
        val md = c.metadata
        val ps = c.playbackState
        o.put("package", c.packageName)
        o.put("state", stateName(ps?.state))
        o.put("title", md?.getString(MediaMetadata.METADATA_KEY_TITLE) ?: md?.getString(MediaMetadata.METADATA_KEY_DISPLAY_TITLE) ?: "")
        o.put("artist", md?.getString(MediaMetadata.METADATA_KEY_ARTIST) ?: md?.getString(MediaMetadata.METADATA_KEY_ALBUM_ARTIST) ?: "")
        o.put("album", md?.getString(MediaMetadata.METADATA_KEY_ALBUM) ?: "")
        o.put("media_id", md?.getString(MediaMetadata.METADATA_KEY_MEDIA_ID) ?: "")
        val art = artUri(md)
        o.put("art", art)
        if (art.isEmpty()) {
            val key = (md?.getString(MediaMetadata.METADATA_KEY_TITLE) ?: "") + "|" +
                (md?.getString(MediaMetadata.METADATA_KEY_ARTIST) ?: "") + "|" +
                (md?.getString(MediaMetadata.METADATA_KEY_ALBUM) ?: "")
            o.put("art_local", localArt(md, key))
        }
        o.put("duration_ms", md?.getLong(MediaMetadata.METADATA_KEY_DURATION) ?: 0L)
        o.put("position_ms", position(ps))
        o.put("actions", ps?.actions ?: 0L)
        return o.toString()
    }

    // ------------------------------------------------------------ controls
    @JvmStatic
    fun command(action: String, value: Double): Boolean {
        if (action == "volume") {
            val am = audio()
            val max = am.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            am.setStreamVolume(AudioManager.STREAM_MUSIC, (value.coerceIn(0.0, 100.0) * max / 100.0).toInt(), 0)
            return true
        }
        val c = controller() ?: return false
        val t = c.transportControls
        when (action) {
            "play" -> t.play()
            "pause" -> t.pause()
            "toggle" -> if (c.playbackState?.state == PlaybackState.STATE_PLAYING) t.pause() else t.play()
            "next" -> t.skipToNext()
            "previous" -> t.skipToPrevious()
            "seek" -> t.seekTo((value * 1000).toLong().coerceAtLeast(0))
            else -> return false
        }
        return true
    }

    // ------------------------------------------- play one particular track
    /**
     * Asks YouTube Music to start one song (its videoId). There is no public
     * "play this id" call for another app, so IsmaVibe tries the standard ways
     * one at a time; the Python side checks which one really changed the song
     * and remembers it. Returns false when the method can't even be sent.
     *
     *   media_id playFromMediaId(<id as YouTube Music writes it>), once learned
     *   search   playFromSearch("title artist") with title/artist extras
     *   link     opens music.youtube.com/watch?v=<id> in YouTube Music, comes back
     *   uri_web  playFromUri(https://music.youtube.com/watch?v=<id>)
     *   intent   the Google Assistant "play from search" intent
     */
    @JvmStatic
    fun playTrack(method: String, id: String, title: String, artist: String, album: String): Boolean {
        val c = controller()
        val actions = c?.playbackState?.actions ?: 0L
        val query = "$title $artist".trim()
        val url = "https://music.youtube.com/watch?v=$id"
        return try {
            when (method) {
                "media_id" -> {
                    // id already written the way YouTube Music writes its own media ids
                    if (c == null || c.packageName != APP || actions and PlaybackState.ACTION_PLAY_FROM_MEDIA_ID == 0L) return false
                    c.transportControls.playFromMediaId(id, Bundle())
                    true
                }
                "search" -> {
                    if (c == null || c.packageName != APP || actions and PlaybackState.ACTION_PLAY_FROM_SEARCH == 0L) return false
                    c.transportControls.playFromSearch(query, searchExtras(title, artist, album))
                    true
                }
                "uri_web" -> {
                    if (c == null || c.packageName != APP || actions and PlaybackState.ACTION_PLAY_FROM_URI == 0L) return false
                    c.transportControls.playFromUri(Uri.parse(url), Bundle())
                    true
                }
                "link" -> {
                    val i = Intent(Intent.ACTION_VIEW, Uri.parse(url))
                        .setPackage(APP)
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    try { app.startActivity(i) } catch (e: android.content.ActivityNotFoundException) { return false }
                    main.postDelayed({ showDeck() }, 3500)
                    true
                }
                "intent" -> {
                    val i = Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH)
                        .setPackage(APP)
                        .putExtra(SearchManager.QUERY, query)
                        .putExtras(searchExtras(title, artist, album))
                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    try { app.startActivity(i) } catch (e: android.content.ActivityNotFoundException) { return false }
                    main.postDelayed({ showDeck() }, 3500)
                    true
                }
                else -> false
            }
        } catch (e: Exception) {
            Log.w(TAG, "playTrack $method failed", e)
            false
        }
    }

    /** What this YouTube Music version offers to other apps (shown at /api/diag). */
    @JvmStatic
    fun diag(): String {
        val o = JSONObject()
        val c = controller()
        o.put("package", c?.packageName ?: "")
        val a = c?.playbackState?.actions ?: 0L
        val names = mapOf(
            "PLAY_FROM_URI" to PlaybackState.ACTION_PLAY_FROM_URI,
            "PLAY_FROM_SEARCH" to PlaybackState.ACTION_PLAY_FROM_SEARCH,
            "PLAY_FROM_MEDIA_ID" to PlaybackState.ACTION_PLAY_FROM_MEDIA_ID,
            "PREPARE_FROM_URI" to PlaybackState.ACTION_PREPARE_FROM_URI,
            "SKIP_TO_QUEUE_ITEM" to PlaybackState.ACTION_SKIP_TO_QUEUE_ITEM,
            "SKIP_TO_NEXT" to PlaybackState.ACTION_SKIP_TO_NEXT,
            "SEEK_TO" to PlaybackState.ACTION_SEEK_TO)
        o.put("actions", org.json.JSONArray(names.filter { a and it.value != 0L }.keys.toList()))
        o.put("queue_items", c?.queue?.size ?: -1)
        val pm = app.packageManager
        fun can(i: Intent) = try { pm.queryIntentActivities(i.setPackage(APP), 0).isNotEmpty() } catch (e: Exception) { false }
        o.put("opens_music_link", can(Intent(Intent.ACTION_VIEW, Uri.parse("https://music.youtube.com/watch?v=dQw4w9WgXcQ"))))
        o.put("play_from_search_intent", can(Intent(MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH)))
        o.put("browser_service", try {
            pm.queryIntentServices(Intent("android.media.browse.MediaBrowserService").setPackage(APP), 0).isNotEmpty()
        } catch (e: Exception) { false })
        return o.toString()
    }

    private fun searchExtras(title: String, artist: String, album: String) = Bundle().apply {
        putString(MediaStore.EXTRA_MEDIA_FOCUS, MediaStore.Audio.Media.ENTRY_CONTENT_TYPE)
        putString(MediaStore.EXTRA_MEDIA_TITLE, title)
        putString(MediaStore.EXTRA_MEDIA_ARTIST, artist)
        if (album.isNotBlank()) putString(MediaStore.EXTRA_MEDIA_ALBUM, album)
    }
}

/** Only here so Android shares media sessions with IsmaVibe. Reads nothing. */
class MediaListener : NotificationListenerService()
