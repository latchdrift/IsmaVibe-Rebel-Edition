package io.github.latchdrift.vibedeckrebel

import android.Manifest
import android.annotation.SuppressLint
import android.app.ActivityManager
import android.app.UiModeManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Color
import android.net.Uri
import android.net.wifi.WifiManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import org.json.JSONArray
import org.json.JSONObject
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.InetAddress
import java.net.SocketTimeoutException
import java.net.URL

/**
 * IsmaVibe Rebel Edition console for TVs, tablets and phones.
 *
 * The music runs in Pear Desktop on a PC, next to the IsmaVibe server. This app
 * finds that PC on the home Wi-Fi (one UDP broadcast, port 47800), remembers it
 * and shows its console full screen. If the PC can't be found, it asks for the
 * address once.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var web: WebView
    private val handler = Handler(Looper.getMainLooper())
    private var pageReady = false
    private var onDeck = false
    @Volatile private var searching = false     // one connect/scan at a time
    private var found: List<Pair<String, String>> = emptyList()   // (http://ip:port/, name)

    private val prefs by lazy { getSharedPreferences("vd", Context.MODE_PRIVATE) }
    private var server: String?
        get() = prefs.getString("server", null)
        set(v) = prefs.edit().putString("server", v).apply()

    // "pc": show the console of a PC running IsmaVibe + Pear (the original way)
    // "device": run IsmaVibe here and drive the YouTube Music app on this phone/tablet
    private var mode: String
        get() = prefs.getString("mode", "pc") ?: "pc"
        set(v) = prefs.edit().putString("mode", v).apply()

    private val isTv by lazy {
        (getSystemService(UI_MODE_SERVICE) as UiModeManager).currentModeType == Configuration.UI_MODE_TYPE_TELEVISION
    }
    // "lite" for 32-bit systems, low-RAM devices or few cores; otherwise "probe"
    // and the deck measures its own frame rate once and picks full or lite.
    private val fxHint by lazy {
        val am = getSystemService(ACTIVITY_SERVICE) as ActivityManager
        val mem = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
        val is64 = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        val cores = Runtime.getRuntime().availableProcessors()
        if (!is64 || am.isLowRamDevice || mem.totalMem < 2_500_000_000L || cores < 4) "lite" else "probe"
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        MediaBridge.init(this)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        goImmersive()
        web = newWebView()
        setContentView(web)
        start()

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (!onDeck) { moveTaskToBack(true); return }
                web.evaluateJavascript("(window.vdBack && window.vdBack()) ? 'y' : 'n'") { r ->
                    if (r?.contains("y") == true) return@evaluateJavascript
                    if (web.url?.contains("/setup") == true && web.canGoBack()) web.goBack() else moveTaskToBack(true)
                }
            }
        })
    }

    /** On this device: start the server inside the app and open its console. */
    private fun startDevice() {
        if (searching) return
        searching = true
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        ContextCompat.startForegroundService(this, Intent(this, VibeDeckService::class.java))
        status(tr("Iniciando IsmaVibe en este dispositivo…", "Starting IsmaVibe on this device…"), "")
        background {
            var ok = false
            val until = System.currentTimeMillis() + 40_000   // the first start unpacks Python
            while (!ok && System.currentTimeMillis() < until && !isFinishing) {
                ok = answers(LOCAL)
                if (!ok) Thread.sleep(500)
            }
            searching = false
            handler.post {
                if (ok) openDeck(LOCAL)
                else showPicker(tr("IsmaVibe no arrancó en este dispositivo. Intenta otra vez.", "IsmaVibe didn't start on this device. Try again."))
            }
        }
    }

    /** Saved PC first; if it doesn't answer, look for it on the network. */
    private fun start() {
        if (mode == "device") { startDevice(); return }
        val saved = server
        if (saved == null) { scan(); return }
        if (searching) return
        searching = true
        status(tr("Conectando con tu PC…", "Connecting to your PC…"), saved.removePrefix("http://").trimEnd('/'))
        background {
            var ok = false
            val until = System.currentTimeMillis() + 8_000
            while (!ok && System.currentTimeMillis() < until && !isFinishing) {
                ok = answers(saved)
                if (!ok) Thread.sleep(700)
            }
            searching = false
            handler.post { if (ok) openDeck(saved) else scan() }
        }
    }

    // ------------------------------------------------------------- finding the PC
    private fun scan() {
        if (searching) return
        searching = true
        status(tr("Buscando IsmaVibe en tu red…", "Looking for IsmaVibe on your network…"), "")
        background {
            val list = discover()
            searching = false
            handler.post {
                found = list
                when {
                    list.size == 1 -> { server = list[0].first; openDeck(list[0].first) }
                    else -> showPicker(if (list.isEmpty()) tr("No encontré un PC con IsmaVibe en esta red.", "I couldn't find a PC running IsmaVibe on this network.") else "")
                }
            }
        }
    }

    /** One broadcast, every IsmaVibe on the Wi-Fi answers "VIBEDECK <port> <name>". */
    private fun discover(): List<Pair<String, String>> {
        val out = LinkedHashMap<String, String>()
        val wifi = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        val lock = wifi.createMulticastLock("vibedeck").apply { setReferenceCounted(false) }
        try {
            lock.acquire()
            DatagramSocket().use { s ->
                s.broadcast = true
                s.soTimeout = 600
                val ask = "VIBEDECK?".toByteArray()
                val until = System.currentTimeMillis() + 2_500
                var sent = 0L
                while (System.currentTimeMillis() < until) {
                    if (System.currentTimeMillis() - sent > 800) {        // ask a few times: UDP can get lost
                        for (addr in broadcastAddresses()) {
                            try { s.send(DatagramPacket(ask, ask.size, addr, 47800)) } catch (_: Exception) {}
                        }
                        sent = System.currentTimeMillis()
                    }
                    try {
                        val buf = ByteArray(128)
                        val p = DatagramPacket(buf, buf.size)
                        s.receive(p)
                        val parts = String(p.data, 0, p.length).trim().split(" ", limit = 3)
                        if (parts.size >= 2 && parts[0] == "VIBEDECK") {
                            val port = parts[1].toIntOrNull() ?: continue
                            val ip = p.address.hostAddress ?: continue
                            out["http://$ip:$port/"] = parts.getOrElse(2) { ip }
                        }
                    } catch (_: SocketTimeoutException) {
                    }
                }
            }
        } catch (_: Exception) {
        } finally {
            try { lock.release() } catch (_: Exception) {}
        }
        return out.map { it.key to it.value }
    }

    private fun broadcastAddresses(): List<InetAddress> {
        val list = mutableListOf(InetAddress.getByName("255.255.255.255"))
        try {
            @Suppress("DEPRECATION")
            val dhcp = (applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager).dhcpInfo
            if (dhcp != null && dhcp.ipAddress != 0) {
                val b = (dhcp.ipAddress and dhcp.netmask) or dhcp.netmask.inv()
                val bytes = ByteArray(4) { i -> (b shr (i * 8) and 0xFF).toByte() }
                list += InetAddress.getByAddress(bytes)
            }
        } catch (_: Exception) {}
        return list
    }

    private fun answers(base: String): Boolean = try {
        (URL(base + "api/config").openConnection() as HttpURLConnection).run {
            connectTimeout = 1200; readTimeout = 2000
            val ok = responseCode == 200
            disconnect(); ok
        }
    } catch (_: Exception) { false }

    private fun normalize(host: String, port: String): String? {
        var h = host.trim().removePrefix("http://").removePrefix("https://").trimEnd('/')
        if (h.isEmpty()) return null
        var p = port.trim().ifEmpty { "5000" }
        if (h.contains(":")) { p = h.substringAfter(":"); h = h.substringBefore(":") }
        if (p.toIntOrNull() == null) return null
        return "http://$h:$p/"
    }

    // ------------------------------------------------------------- pages
    private fun openDeck(base: String) {
        onDeck = true
        pageReady = false
        web.loadUrl(base + "?hint=" + fxHint + (if (isTv) "&tv=1" else ""))
    }

    // the TV's own screens follow the device's language, like the deck: Spanish or English
    private fun tr(es: String, en: String) = if (java.util.Locale.getDefault().language == "es") es else en

    private fun status(title: String, detail: String) {
        onDeck = false
        page("""<div class="box"><div class="logo">Isma<b>Vibe</b><small>REBEL EDITION FOR YM</small></div>
            <p class="big">${esc(title)}</p><p>${esc(detail)}</p><div class="dots"><i></i><i></i><i></i></div></div>""")
    }

    private fun showPicker(note: String) {
        onDeck = false
        val items = JSONArray()
        found.forEach { items.put(JSONObject().put("url", it.first).put("name", it.second)) }
        val last = server?.removePrefix("http://")?.trimEnd('/') ?: ""
        page("""
          <div class="box">
            <div class="logo">Isma<b>Vibe</b><small>REBEL EDITION FOR YM</small></div>
            <p class="big">${tr("¿Dónde corre IsmaVibe?", "Where is IsmaVibe running?")}</p>
            <p>${esc(note)} ${tr("Abre IsmaVibe en el PC que tiene Pear Desktop (scripts\\start-windows.bat) y vuelve a buscar, o escribe la dirección que muestra su ventana (\"From the tablet\").",
                                 "Open IsmaVibe on the PC that has Pear Desktop (scripts\\start-windows.bat) and search again, or type the address its window shows (\"From the tablet\").")}</p>
            <div id="list"></div>
            <div class="row"><input id="host" placeholder="192.168.1.90:5000" value="${esc(last)}" inputmode="url">
              <button id="go" onclick="VD.connect(document.getElementById('host').value, '')">${tr("Conectar", "Connect")}</button></div>
            <button id="again" onclick="VD.scan()">${tr("Buscar otra vez", "Search again")}</button>
            <p style="margin-top:22px">${tr("¿Sin PC? Con YouTube Music Premium, IsmaVibe puede manejar la app de YouTube Music de este mismo celular o tablet.",
                                         "No PC? With YouTube Music Premium, IsmaVibe can drive the YouTube Music app on this same phone or tablet.")}</p>
            <button id="here" onclick="VD.useDevice()">📱 ${tr("Usar YouTube Music aquí", "Use YouTube Music here")}</button>
            <p id="err" class="err"></p>
          </div>
          <script>
            const items = $items;
            const l = document.getElementById('list');
            items.forEach((it, i) => {
              const b = document.createElement('button');
              b.className = 'pc'; b.textContent = it.name + '  ·  ' + it.url.replace('http://','').replace(/\/$/,'');
              b.onclick = () => VD.pick(i);
              l.appendChild(b);
            });
            (l.querySelector('button') || document.getElementById('host')).focus();
          </script>""")
    }

    private fun page(body: String) {
        pageReady = false
        web.loadDataWithBaseURL("https://vibedeck.local/", """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
            <style>
              body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#0B0B10;
                   color:#b9b9c8;font-family:system-ui,sans-serif}
              .box{max-width:560px;padding:28px;text-align:center}
              .logo{font-weight:800;font-size:34px;color:#fff;display:inline-flex;flex-direction:column;align-items:flex-end;line-height:1}
              .logo b{background:linear-gradient(90deg,#FF3D7F,#9b5cff);-webkit-background-clip:text;color:transparent}
              .logo small{font-size:11px;letter-spacing:1px;color:#e9e6f5;margin-top:5px}
              .big{font-size:20px;color:#fff;margin:26px 0 8px}
              p{font-size:15px;line-height:1.45}
              button,input{font:inherit;font-size:17px;border-radius:12px;border:1px solid #2c2c38;background:#17171f;color:#fff;padding:12px 16px}
              button:focus,input:focus{outline:3px solid #FF3D7F;outline-offset:2px}
              .pc{display:block;width:100%;margin:8px 0;text-align:left}
              .row{display:flex;gap:10px;margin:16px 0 10px}
              .row input{flex:1;min-width:0}
              #go{background:linear-gradient(90deg,#FF3D7F,#9b5cff);border:0}
              .err{color:#ff7a9c;min-height:1em}
              .dots i{display:inline-block;width:9px;height:9px;margin:0 4px;border-radius:50%;background:#FF3D7F;animation:b 1.2s infinite}
              .dots i:nth-child(2){animation-delay:.2s}.dots i:nth-child(3){animation-delay:.4s}
              @keyframes b{0%,80%,100%{opacity:.25}40%{opacity:1}}
            </style></head><body>$body</body></html>""", "text/html", "utf-8", null)
    }

    private fun esc(s: String) = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;")

    /** Called from the picker page. */
    inner class Bridge {
        @JavascriptInterface fun useDevice() = handler.post { mode = "device"; startDevice() }.let { }
        @JavascriptInterface fun usePC() = handler.post {
            mode = "pc"
            stopService(Intent(this@MainActivity, VibeDeckService::class.java))
            scan()
        }.let { }
        @JavascriptInterface fun scan() = handler.post { this@MainActivity.scan() }.let { }
        @JavascriptInterface fun pick(i: Int) = handler.post {
            found.getOrNull(i)?.let { server = it.first; openDeck(it.first) }
        }.let { }
        @JavascriptInterface fun connect(host: String, port: String) {
            val base = normalize(host, port)
            if (base == null) { jsError(tr("Escribe la dirección como 192.168.1.90:5000", "Type the address like 192.168.1.90:5000")); return }
            handler.post { status(tr("Conectando con tu PC…", "Connecting to your PC…"), base.removePrefix("http://").trimEnd('/')) }
            background {
                if (answers(base)) handler.post { server = base; openDeck(base) }
                else handler.post { showPicker(tr("No respondió $base.", "$base didn't answer.")) }
            }
        }
    }

    private fun jsError(msg: String) = handler.post {
        web.evaluateJavascript("document.getElementById('err').textContent=" + JSONObject.quote(msg), null)
    }

    // ------------------------------------------------------------- webview
    @SuppressLint("SetJavaScriptEnabled", "JavascriptInterface")
    private fun newWebView() = WebView(this).apply {
        setBackgroundColor(Color.parseColor("#0B0B10"))
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.mediaPlaybackRequiresUserGesture = false   // "Escuchar aquí" resumes by itself when the TV app opens
        addJavascriptInterface(Bridge(), "VD")
        webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, req: WebResourceRequest): Boolean {
                val url = req.url
                val home = server?.let { Uri.parse(it) }
                // the PC's own pages stay inside; anything else opens in the browser
                if (home != null && url.host == home.host && url.port == home.port) return false
                if (url.host == "vibedeck.local") return false
                if (url.host == "127.0.0.1" || url.host == "localhost") return false   // the server inside the app
                try { startActivity(Intent(Intent.ACTION_VIEW, url)) } catch (_: Exception) {}
                return true
            }

            override fun onReceivedError(view: WebView, req: WebResourceRequest, err: WebResourceError) {
                // the PC went away (IsmaVibe closed, PC asleep): look for it again, never Android's error page
                if (req.isForMainFrame && onDeck) handler.post { start() }
            }

            override fun onPageFinished(view: WebView, url: String) {
                pageReady = true
            }

            override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
                rebuildWebView()        // renderer crashed or was killed (low memory on TVs): start a fresh one
                return true
            }
        }
    }

    private fun rebuildWebView() {
        val old = web
        web = newWebView()
        setContentView(web)
        (old.parent as? android.view.ViewGroup)?.removeView(old)
        old.destroy()
        start()
    }

    // Watchdog: on weak TVs the page's renderer can freeze (no spinning, remote
    // ignored). Every 10 s check the page still answers; if not, start a fresh one.
    private val watchdog = object : Runnable {
        override fun run() {
            if (pageReady && onDeck && !isFinishing) {
                var answered = false
                web.evaluateJavascript("1") { answered = true }
                handler.postDelayed({ if (!answered && pageReady && onDeck && !isFinishing) rebuildWebView() }, 4000)
            }
            handler.postDelayed(this, 10_000)
        }
    }

    private fun background(block: () -> Unit) {
        Thread { try { block() } catch (_: Exception) { searching = false } }.start()
    }

    override fun onResume() {
        super.onResume()
        handler.removeCallbacks(watchdog)
        handler.postDelayed(watchdog, 1500)
    }

    override fun onPause() {
        handler.removeCallbacks(watchdog)
        super.onPause()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) goImmersive()
    }

    private fun goImmersive() {
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        web.destroy()
        super.onDestroy()
    }

    companion object {
        const val LOCAL = "http://127.0.0.1:5000/"
    }
}
