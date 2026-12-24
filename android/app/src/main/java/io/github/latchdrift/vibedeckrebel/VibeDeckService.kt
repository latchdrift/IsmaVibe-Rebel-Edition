package io.github.latchdrift.vibedeckrebel

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.wifi.WifiManager
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform

/**
 * Runs the IsmaVibe Python server in the background so the deck and
 * Auto-DJ keep working with the screen off. Shown as an ongoing
 * notification with a Stop action.
 */
class VibeDeckService : Service() {

    private var serverThread: Thread? = null
    private var multicastLock: WifiManager.MulticastLock? = null
    private var wakeLock: PowerManager.WakeLock? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }
        MediaBridge.init(this)
        startInForeground()
        acquireLocks()
        startServer()
        return START_STICKY
    }

    private fun startInForeground() {
        val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL, getString(R.string.notif_channel), NotificationManager.IMPORTANCE_LOW)
            )
        }
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val stop = PendingIntent.getService(
            this, 1, Intent(this, VibeDeckService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val notification: Notification = NotificationCompat.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(getString(R.string.notif_title))
            .setContentText(getString(R.string.notif_text))
            .setContentIntent(open)
            .addAction(0, getString(R.string.notif_stop), stop)
            .setOngoing(true)
            .build()
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
            ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE else 0
        ServiceCompat.startForeground(this, NOTIF_ID, notification, type)
    }

    private fun acquireLocks() {
        if (multicastLock == null) {
            val wifi = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
            multicastLock = wifi.createMulticastLock("vibedeck-rebel").apply {
                setReferenceCounted(false); acquire()
            }
        }
        if (wakeLock == null) {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "vibedeckrebel:server").apply {
                setReferenceCounted(false); acquire()
            }
        }
    }

    private fun startServer() {
        if (serverThread?.isAlive == true) return
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        val dir = filesDir.absolutePath
        serverThread = Thread({
            try {
                Python.getInstance().getModule("vibedeck_android").callAttr("serve", dir)
            } catch (t: Throwable) {
                Log.e(TAG, "IsmaVibe server stopped", t)
            }
        }, "vibedeck-server").apply { isDaemon = true; start() }
    }

    override fun onDestroy() {
        try {
            if (Python.isStarted()) Python.getInstance().getModule("vibedeck_android").callAttr("stop")
        } catch (t: Throwable) {
            Log.w(TAG, "stop failed", t)
        }
        multicastLock?.let { if (it.isHeld) it.release() }
        wakeLock?.let { if (it.isHeld) it.release() }
        multicastLock = null
        wakeLock = null
        super.onDestroy()
    }

    companion object {
        const val TAG = "IsmaVibe"
        const val CHANNEL = "vibedeck"
        const val NOTIF_ID = 42
        const val ACTION_STOP = "io.github.latchdrift.vibedeckrebel.STOP"
    }
}
