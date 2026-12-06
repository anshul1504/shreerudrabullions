package com.shreerudra.bullion.ui.shop

import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp

@Composable
fun PreferencesMenu() {
    val context = LocalContext.current
    var themeMenu by remember { mutableStateOf(false) }
    var languageMenu by remember { mutableStateOf(false) }
    Card(padding = 8) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
            Box(Modifier.weight(1f)) {
                TextButton(onClick = { themeMenu = true }, modifier = Modifier.fillMaxWidth()) {
                    Icon(when (Appearance.mode) { "light" -> Icons.Outlined.LightMode; "dark" -> Icons.Outlined.DarkMode; else -> Icons.Outlined.SettingsBrightness }, null, tint = Sr.GoldDeep)
                    Spacer(Modifier.width(8.dp))
                    Text(when (Appearance.mode) { "light" -> "Light"; "dark" -> "Dark"; else -> "System" }, style = sans(13, Sr.Black))
                    Icon(Icons.Outlined.ExpandMore, null, tint = Sr.Text, modifier = Modifier.size(18.dp))
                }
                DropdownMenu(expanded = themeMenu, onDismissRequest = { themeMenu = false }) {
                    listOf(Triple("system", "System", Icons.Outlined.SettingsBrightness), Triple("light", "Light", Icons.Outlined.LightMode), Triple("dark", "Dark", Icons.Outlined.DarkMode)).forEach { (mode, label, icon) ->
                        DropdownMenuItem(text = { Text(label, style = sans(14, Sr.Black)) },
                            leadingIcon = { Icon(icon, null, tint = Sr.GoldDeep) },
                            trailingIcon = { if (Appearance.mode == mode) Icon(Icons.Outlined.Check, null, tint = Sr.GoldDeep) },
                            onClick = { Appearance.setMode(context, mode); themeMenu = false })
                    }
                }
            }
            Box(Modifier.weight(1f)) {
                TextButton(onClick = { languageMenu = true }, modifier = Modifier.fillMaxWidth()) {
                    Icon(Icons.Outlined.Translate, null, tint = Sr.GoldDeep)
                    Spacer(Modifier.width(8.dp))
                    Text(if (UiLanguage.hindi) "हिन्दी" else "English", style = sans(13, Sr.Black))
                    Icon(Icons.Outlined.ExpandMore, null, tint = Sr.Text, modifier = Modifier.size(18.dp))
                }
                DropdownMenu(expanded = languageMenu, onDismissRequest = { languageMenu = false }) {
                    listOf(false to "English", true to "हिन्दी").forEach { (hindi, label) ->
                        DropdownMenuItem(text = { Text(label, style = sans(14, Sr.Black)) },
                            trailingIcon = { if (UiLanguage.hindi == hindi) Icon(Icons.Outlined.Check, null, tint = Sr.GoldDeep) },
                            onClick = { UiLanguage.setHindi(context, hindi); languageMenu = false })
                    }
                }
            }
        }
    }
}
