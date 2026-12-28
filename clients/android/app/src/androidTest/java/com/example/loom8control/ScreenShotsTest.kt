package com.example.loom8control

import android.graphics.Bitmap
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import androidx.test.platform.app.InstrumentationRegistry
import com.example.loom8control.ui.DevicesStoppedPreview
import com.example.loom8control.ui.DevicesTabPreview
import com.example.loom8control.ui.LoomDashboardBlueprintPreview
import com.example.loom8control.ui.LoomDashboardBwPreview
import com.example.loom8control.ui.LoomDashboardTapeDeckPreview
import com.example.loom8control.ui.LoomGuideOverlay
import com.example.loom8control.ui.MenuScreenPreview
import com.example.loom8control.ui.PickerSliderPreview
import com.example.loom8control.ui.SettingsTabPreview
import com.example.loom8control.ui.theme.LOOM8ControlTheme
import java.io.File
import org.junit.Rule
import org.junit.Test

/**
 * The app's screens, with made-up states, saved as PNGs in the app's files (`shots/`): to compare one build with another.
 * Always the same size and density, whatever the device; the clock is stopped, so that an animation is always at the same place.
 */
class ScreenShotsTest {
    @get:Rule
    val rule = createComposeRule()

    private fun shot(name: String, content: @Composable () -> Unit) {
        rule.mainClock.autoAdvance = false
        rule.setContent {
            CompositionLocalProvider(LocalDensity provides Density(2f, 1f)) {
                Box(Modifier.requiredSize(915.dp, 412.dp).background(Color.Black).testTag("shot")) { content() }
            }
        }
        rule.mainClock.advanceTimeBy(2_000L)
        val dir = File(InstrumentationRegistry.getInstrumentation().targetContext.filesDir, "shots").apply { mkdirs() }
        val image = rule.onNodeWithTag("shot").captureToImage().asAndroidBitmap()
        File(dir, "$name.png").outputStream().use { image.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    @Test fun dashboardBw() = shot("dashboard-bw") { LoomDashboardBwPreview() }
    @Test fun dashboardTape() = shot("dashboard-tape") { LoomDashboardTapeDeckPreview() }
    @Test fun dashboardBlueprint() = shot("dashboard-blueprint") { LoomDashboardBlueprintPreview() }
    @Test fun devices() = shot("devices") { DevicesTabPreview() }
    @Test fun devicesStopped() = shot("devices-stopped") { DevicesStoppedPreview() }
    @Test fun settings() = shot("settings") { SettingsTabPreview() }
    @Test fun menu() = shot("menu") { MenuScreenPreview() }
    @Test fun picker() = shot("picker") { PickerSliderPreview() }

    @Test fun guideFirst() = shot("guide-0") { LOOM8ControlTheme { LoomGuideOverlay(themeIx = 2, onDismiss = {}) } }

    @Test fun guideThird() = shot("guide-2") {
        LOOM8ControlTheme { LoomGuideOverlay(themeIx = 0, initialTabIndex = 2, initialActionIndex = 1, onDismiss = {}) }
    }
}
