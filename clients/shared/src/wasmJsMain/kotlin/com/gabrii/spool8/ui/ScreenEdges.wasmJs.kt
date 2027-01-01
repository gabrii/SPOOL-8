package com.gabrii.spool8.ui

import androidx.compose.runtime.Composable
import androidx.compose.ui.unit.dp

/** The page stays clear of cameras and round corners by itself. */
@Composable
internal actual fun screenEdges(): ScreenEdges = ScreenEdges(left = 0.dp, right = 0.dp, corner = 0.dp)
