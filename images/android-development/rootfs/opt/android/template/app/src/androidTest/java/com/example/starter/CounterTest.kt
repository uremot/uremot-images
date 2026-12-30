package com.example.starter

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import org.junit.Rule
import org.junit.Test

class CounterTest {
    @get:Rule val compose = createAndroidComposeRule<MainActivity>()

    @Test
    fun incrementAndReset() {
        val activity = compose.activity
        val reset = compose.onNodeWithText(activity.getString(R.string.reset))
        reset.assertIsNotEnabled()
        compose.onNodeWithText(activity.getString(R.string.add)).performClick()
        compose.onNodeWithText(activity.getString(R.string.count, 1)).assertIsDisplayed()
        reset.performClick()
        compose.onNodeWithText(activity.getString(R.string.count, 0)).assertIsDisplayed()
    }
}
