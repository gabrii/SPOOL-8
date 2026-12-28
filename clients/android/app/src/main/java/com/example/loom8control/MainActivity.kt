package com.example.loom8control

import android.Manifest
import android.content.ComponentName
import android.content.Intent
import android.content.ServiceConnection
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.os.IBinder
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import com.example.loom8control.service.LoomControlService
import com.example.loom8control.ui.ControlCenterTab
import com.example.loom8control.ui.LoomApp
import com.example.loom8control.ui.LoomAppState

class MainActivity : ComponentActivity() {

    private var boundService by mutableStateOf<LoomControlService?>(null)
    private var isBound = false
    private val app = LoomAppState()
    private var hasBtPermissions by mutableStateOf(false)

    private val serviceConnection = object : ServiceConnection {
        override fun onServiceConnected(name: ComponentName?, service: IBinder?) {
            val local = (service as? LoomControlService.LocalBinder)?.service ?: return
            boundService = local
            isBound = true
            local.session.setUiVisible(true)
            if (hasBtPermissions && !local.session.isBridgeStopped()) {
                local.ensureForegroundStarted()
            }
        }

        override fun onServiceDisconnected(name: ComponentName?) {
            boundService = null
            isBound = false
        }
    }

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions(),
    ) {
        hasBtPermissions = checkBluetoothPermissions()
        if (hasBtPermissions) {
            if (boundService?.session?.isBridgeStopped() != true) {
                startBridgeService(restart = false)
                boundService?.ensureForegroundStarted()
            }
            if (app.activeOverlayTab == ControlCenterTab.DEVICES) {
                boundService?.session?.startBleScan()
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
        )
        configureImmersiveBars()

        hasBtPermissions = checkBluetoothPermissions()
        if (!hasBtPermissions) {
            requestRequiredPermissions()
        } else {
            startBridgeService(restart = false)
        }

        setContent {
            LoomApp(
                svc = boundService?.session,
                app = app,
                hasBtPermissions = hasBtPermissions,
                onRequestPermissions = ::requestRequiredPermissions,
                onStartBridge = ::startOrRestartBridgeFromUi,
                onStopBridge = { boundService?.stopBridgeAndService() },
                onKeepScreenOn = { on ->
                    if (on) {
                        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                    } else {
                        window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                    }
                },
            )
        }
    }

    override fun onStart() {
        super.onStart()
        hasBtPermissions = checkBluetoothPermissions()
        bindToBridgeService()
        boundService?.session?.setUiVisible(true)
    }

    override fun onStop() {
        boundService?.session?.setUiVisible(false)
        if (isBound) {
            unbindService(serviceConnection)
            isBound = false
            boundService = null
        }
        super.onStop()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) {
            configureImmersiveBars()
        }
    }

    private fun configureImmersiveBars() {
        val controller = WindowCompat.getInsetsController(window, window.decorView)
        controller.systemBarsBehavior =
            WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        controller.hide(WindowInsetsCompat.Type.systemBars())
    }

    private fun startOrRestartBridgeFromUi() {
        startBridgeService(restart = true)
        bindToBridgeService()
        boundService?.session?.startOrRestartBridge()
    }

    private fun startBridgeService(restart: Boolean) {
        val intent = if (restart) {
            LoomControlService.restartBridgeIntent(this)
        } else {
            LoomControlService.startServiceIntent(this)
        }
        try {
            ContextCompat.startForegroundService(this, intent)
        } catch (_: Exception) {
            startService(intent)
        }
    }

    private fun bindToBridgeService() {
        if (isBound) return
        val intent = Intent(this, LoomControlService::class.java)
        bindService(intent, serviceConnection, BIND_AUTO_CREATE)
    }

    private fun checkBluetoothPermissions(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_SCAN) ==
                PackageManager.PERMISSION_GRANTED &&
                ContextCompat.checkSelfPermission(this, Manifest.permission.BLUETOOTH_CONNECT) ==
                PackageManager.PERMISSION_GRANTED
        } else {
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED
        }
    }

    private fun requestRequiredPermissions() {
        val perms = buildList {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                add(Manifest.permission.BLUETOOTH_SCAN)
                add(Manifest.permission.BLUETOOTH_CONNECT)
            } else {
                add(Manifest.permission.ACCESS_FINE_LOCATION)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                add(Manifest.permission.POST_NOTIFICATIONS)
            }
        }
        permissionLauncher.launch(perms.toTypedArray())
    }
}
