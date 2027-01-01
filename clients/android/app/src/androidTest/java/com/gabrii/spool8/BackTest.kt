package com.gabrii.spool8

import androidx.activity.ComponentActivity
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import com.gabrii.spool8.engine.ActiveFm1Transport
import com.gabrii.spool8.engine.LinkStatus
import com.gabrii.spool8.engine.SpoolDashboardState
import com.gabrii.spool8.engine.OptionsUi
import com.gabrii.spool8.protocol.LcpConstants
import com.gabrii.spool8.ui.SpoolDashboardScreen
import com.gabrii.spool8.ui.theme.Spool8Theme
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
        val state = SpoolDashboardState(
            linkStatus = LinkStatus.LINKED,
            headerEngineText = "KICK",
            options = OptionsUi(LcpConstants.ROW_ENGINE, 0, listOf("KICK", "SNARE", "CLAP")),
        )
        rule.setContent {
            Spool8Theme {
                SpoolDashboardScreen(state, ActiveFm1Transport.USB, onOpenDevices = {}, onOpenSettings = {}, onOpenGuide = {})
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
