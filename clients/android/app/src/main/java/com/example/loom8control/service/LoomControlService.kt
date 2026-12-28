package com.example.loom8control.service

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.os.Binder
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import android.os.Process
import android.os.SystemClock
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import com.example.loom8control.MainActivity
import com.example.loom8control.R
import com.example.loom8control.engine.ActiveFm1Transport
import com.example.loom8control.engine.HandlerLoop
import com.example.loom8control.engine.BleConnectionState
import com.example.loom8control.engine.ConnectionState
import com.example.loom8control.engine.LinkStatus
import com.example.loom8control.engine.LoomConfigStore
import com.example.loom8control.engine.LoomControlEngine
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.engine.SharedPreferencesStore
import com.example.loom8control.midi.AndroidMidiSystem
import com.example.loom8control.midi.BleMidiClient
import com.example.loom8control.session.LoomSession

/**
 * Foreground Service keeping the APC Key 25 MK2 (USB MIDI) <-> FM-1 (USB MIDI or BLE MIDI)
 * bridge and TouchOSC v0.9 state machine alive even when the UI is backgrounded or screen is off.
 */
class LoomControlService : Service() {

    inner class LocalBinder : Binder() {
        val service: LoomControlService get() = this@LoomControlService
    }

    private val binder = LocalBinder()

    private lateinit var engineThread: HandlerThread

    /** The bridge itself, the same as on the iPhone. */
    lateinit var session: LoomSession
        private set

    private val mainHandler = Handler(Looper.getMainLooper())
    private var wakeLock: PowerManager.WakeLock? = null
    private var isForegroundStarted = false
    private val bridgeStopped: Boolean get() = session.isBridgeStopped()
    @Volatile
    private var lastNotificationText = ""
    @Volatile
    private var pendingNotificationText: String? = null
    private var lastNotificationPostMs = 0L

    private val notificationPostRunnable = Runnable {
        val text = pendingNotificationText ?: return@Runnable
        pendingNotificationText = null
        if (!isForegroundStarted || bridgeStopped) return@Runnable
        if (text == lastNotificationText) return@Runnable
        lastNotificationText = text
        lastNotificationPostMs = SystemClock.elapsedRealtime()
        val nm = getSystemService(NotificationManager::class.java)
        nm?.notify(NOTIFICATION_ID, buildNotification(text))
    }

    /** What Android does around the bridge: the foreground service, the notification and the wake lock. */
    private val host = object : LoomSession.Host {
        override fun keepRunning() = ensureForegroundStarted()
        override fun onLinksChanged(anyLinked: Boolean) = updateWakeLock(anyLinked)
        override fun onDashboardChanged(dashboard: LoomDashboardState) = refreshNotificationIfNeeded(dashboard)
    }

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()

        engineThread = HandlerThread("LoomControlEngine", Process.THREAD_PRIORITY_AUDIO).apply {
            start()
        }
        val handler = Handler(engineThread.looper)
        session = LoomSession(
            loop = HandlerLoop(handler),
            configStore = LoomConfigStore(SharedPreferencesStore(this)),
            usb = AndroidMidiSystem(this, handler),
            ble = { listener -> BleMidiClient(this, handler, listener) },
            host = host,
        )
        session.start()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP_BRIDGE -> {
                stopBridgeAndService()
                return START_NOT_STICKY
            }
            ACTION_START_BRIDGE -> {
                session.startOrRestartBridge()
                return START_STICKY
            }
        }
        if (!bridgeStopped) {
            ensureForegroundStarted()
        }
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder = binder

    override fun onDestroy() {
        mainHandler.removeCallbacks(notificationPostRunnable)
        val latch = java.util.concurrent.CountDownLatch(1)
        session.destroy { latch.countDown() }
        try {
            latch.await(500L, java.util.concurrent.TimeUnit.MILLISECONDS)
        } catch (_: InterruptedException) {
        }
        releaseWakeLock()
        engineThread.quitSafely()
        isForegroundStarted = false
        super.onDestroy()
    }

    fun ensureForegroundStarted() {
        if (bridgeStopped || isForegroundStarted) return
        if (!canStartConnectedDeviceFgs()) {
            Log.i(TAG, "Deferring connectedDevice FGS until Bluetooth permission or USB MIDI device is ready")
            return
        }
        val notification = buildNotification(notificationSummary(session.dashboardState.value, session.connectionState.value))
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                startForeground(
                    NOTIFICATION_ID,
                    notification,
                    ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE,
                )
            } else {
                startForeground(NOTIFICATION_ID, notification)
            }
            isForegroundStarted = true
            session.setRunningInBackground(true)
        } catch (e: Exception) {
            Log.w(TAG, "Unable to enter foreground service mode", e)
            session.setRunningInBackground(false, "Background service error: ${e.message}")
        }
    }

    /** Lets go of the FM-1 and the APC, and ends the service. */
    fun stopBridgeAndService() {
        session.stopBridge()
        releaseWakeLock()
        try {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } catch (_: Exception) {
        }
        isForegroundStarted = false
        stopSelf()
    }

    // -------------------------------------------------------------------------
    // Internals
    // -------------------------------------------------------------------------

    private fun canStartConnectedDeviceFgs(): Boolean {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE) return true
        val hasConnect = ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_CONNECT) ==
            PackageManager.PERMISSION_GRANTED
        val hasScan = ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_SCAN) ==
            PackageManager.PERMISSION_GRANTED
        val hasUsb = ::session.isInitialized && session.hasAnyUsbMidiConnected()
        return hasConnect || hasScan || hasUsb
    }

    private fun updateWakeLock(needed: Boolean) {
        if (needed) {
            if (wakeLock == null) {
                val pm = getSystemService(POWER_SERVICE) as? PowerManager
                wakeLock = pm?.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "LOOM8Control::MidiBridgeWakeLock")?.apply {
                    setReferenceCounted(false)
                }
            }
            if (wakeLock?.isHeld == false) {
                try {
                    wakeLock?.acquire(4 * 60 * 60 * 1000L) // 4h safety cap
                } catch (e: SecurityException) {
                    Log.w(TAG, "WakeLock acquire denied", e)
                }
            }
        } else {
            releaseWakeLock()
        }
    }

    private fun releaseWakeLock() {
        if (wakeLock?.isHeld == true) {
            try {
                wakeLock?.release()
            } catch (_: Exception) {
            }
        }
    }

    private fun createNotificationChannel() {
        val channel = NotificationChannel(
            CHANNEL_ID,
            getString(R.string.bridge_notification_channel_name),
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = getString(R.string.bridge_notification_channel_desc)
            setShowBadge(false)
        }
        val nm = getSystemService(NotificationManager::class.java)
        nm?.createNotificationChannel(channel)
    }

    private fun notificationSummary(dash: LoomDashboardState, conn: ConnectionState): String {
        val via = when (conn.activeFm1Transport) {
            ActiveFm1Transport.USB -> "USB"
            ActiveFm1Transport.BLUETOOTH -> "BLE"
            ActiveFm1Transport.NONE -> ""
        }
        val fm1 = when {
            dash.linkStatus == LinkStatus.LINKED ->
                "FM-1 $via · ${dash.headerTrackText} · ${dash.sceneText} · ${dash.bpmText}"
            conn.activeFm1Transport != ActiveFm1Transport.NONE -> "FM-1 $via syncing..."
            conn.bleState == BleConnectionState.CONNECTING -> "FM-1 BLE connecting..."
            else -> "FM-1 disconnected"
        }
        val apc = if (conn.apcConnected) "APC Key 25" else "No APC USB"
        return "$fm1  ·  $apc"
    }

    private fun refreshNotificationIfNeeded(dash: LoomDashboardState) {
        if (!isForegroundStarted || bridgeStopped) return
        val text = notificationSummary(dash, session.connectionState.value)
        if (text == lastNotificationText || text == pendingNotificationText) return
        pendingNotificationText = text
        val elapsed = SystemClock.elapsedRealtime() - lastNotificationPostMs
        val delay = if (elapsed >= 500L) 0L else (500L - elapsed)
        mainHandler.removeCallbacks(notificationPostRunnable)
        mainHandler.postDelayed(notificationPostRunnable, delay)
    }

    private fun buildNotification(contentText: String): Notification {
        val openIntent = Intent(this, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            this,
            0,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val stopIntent = Intent(this, LoomControlService::class.java).apply {
            action = ACTION_STOP_BRIDGE
        }
        val stopPi = PendingIntent.getService(
            this,
            1,
            stopIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notification_loom)
            .setContentTitle(getString(R.string.bridge_notification_title))
            .setContentText(contentText)
            .setOngoing(true)
            .setSilent(true)
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setContentIntent(openPi)
            .addAction(0, "Stop Bridge", stopPi)
            .build()
    }

    companion object {
        private const val TAG = "LoomControlService"
        private const val CHANNEL_ID = "loom8_midi_bridge"
        private const val NOTIFICATION_ID = 8001
        const val ACTION_START_BRIDGE = "com.example.loom8control.ACTION_START_BRIDGE"
        const val ACTION_STOP_BRIDGE = "com.example.loom8control.ACTION_STOP_BRIDGE"

        fun startServiceIntent(context: Context): Intent =
            Intent(context, LoomControlService::class.java)

        fun restartBridgeIntent(context: Context): Intent =
            Intent(context, LoomControlService::class.java).apply {
                action = ACTION_START_BRIDGE
            }
    }
}
