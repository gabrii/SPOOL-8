package com.example.loom8control

import androidx.activity.ComponentActivity
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import com.example.loom8control.engine.ActiveFm1Transport
import com.example.loom8control.engine.LinkStatus
import com.example.loom8control.engine.LoomDashboardState
import com.example.loom8control.engine.OptionsUi
import com.example.loom8control.protocol.LcpConstants
import com.example.loom8control.ui.LoomDashboardScreen
import com.example.loom8control.ui.theme.LOOM8ControlTheme
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

/** Android's way back closes what is open, and only then the app. (For a screen wider than high, as the app always has it.) */
class BackTest {
    @get:Rule
    val rule = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun backClosesThePickerThenTheApp() {
        val state = LoomDashboardState(
            linkStatus = LinkStatus.LINKED,
            headerEngineText = "KICK",
            options = OptionsUi(LcpConstants.ROW_ENGINE, 0, listOf("KICK", "SNARE", "CLAP")),
        )
        rule.setContent {
            LOOM8ControlTheme {
                LoomDashboardScreen(state, ActiveFm1Transport.USB, onOpenDevices = {}, onOpenSettings = {}, onOpenGuide = {})
            }
        }
        rule.onNodeWithText("KICK").performClick()
        rule.onNodeWithText("CLAP").assertIsDisplayed()
        back()
        rule.onNodeWithText("CLAP").assertDoesNotExist()
        assertFalse(rule.activity.isFinishing)
        back()
        assertTrue(rule.activity.isFinishing)
    }

    private fun back() {
        rule.runOnUiThread { rule.activity.onBackPressedDispatcher.onBackPressed() }
        rule.waitForIdle()
    }
}
