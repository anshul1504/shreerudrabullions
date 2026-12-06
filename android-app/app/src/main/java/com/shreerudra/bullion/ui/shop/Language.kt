package com.shreerudra.bullion.ui.shop

import android.content.Context
import android.content.res.Configuration
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.material3.MaterialTheme
import com.shreerudra.bullion.R
import java.util.Locale

object UiLanguage {
    var hindi by mutableStateOf(false)
        private set
    private var translations: Map<String, String> = emptyMap()
    fun load(context: Context) {
        hindi = context.getSharedPreferences("appearance", Context.MODE_PRIVATE).getString("language", "en") == "hi"
        fun labels(language: String): Array<String> {
            val config = Configuration(context.resources.configuration).apply { setLocale(Locale(language)) }
            return context.createConfigurationContext(config).resources.getStringArray(R.array.ui_labels)
        }
        translations = labels("en").zip(labels("hi")).toMap()
    }
    fun setHindi(context: Context, value: Boolean) {
        hindi = value
        context.getSharedPreferences("appearance", Context.MODE_PRIVATE).edit().putString("language", if (value) "hi" else "en").apply()
    }
    fun text(value: String): String {
        if (!hindi) return value
        translations[value]?.let { return it }
        translations.entries.firstOrNull { it.key.equals(value, ignoreCase = true) }?.let { return it.value }
        if (value.startsWith("✓ ")) return "✓ " + text(value.removePrefix("✓ "))
        listOf("Welcome, " to "स्वागत है, ", "Hello, " to "नमस्ते, ", "Updated " to "अपडेट ", "Tracking: " to "ट्रैकिंग: ", "Payment: " to "भुगतान: ", "Qty " to "मात्रा ").forEach { (en, hi) ->
            if (value.startsWith(en)) return hi + value.removePrefix(en)
        }
        Regex("(\\d+) products").matchEntire(value)?.let { return "${it.groupValues[1]} उत्पाद" }
        Regex("(\\d+) items").matchEntire(value)?.let { return "${it.groupValues[1]} उत्पाद" }
        return value // Product names and admin-authored content retain their original wording.
    }
}

/** Localized display text; route keys, API values and user input remain unchanged. */
@Composable
fun Text(
    text: String,
    modifier: Modifier = Modifier,
    color: Color = Color.Unspecified,
    textAlign: TextAlign? = null,
    overflow: TextOverflow = TextOverflow.Clip,
    maxLines: Int = Int.MAX_VALUE,
    style: TextStyle = MaterialTheme.typography.bodyLarge,
) {
    val translated = UiLanguage.text(text)
    androidx.compose.material3.Text(translated, modifier = modifier, color = color,
        textAlign = textAlign, overflow = overflow, maxLines = maxLines,
        style = if (translated.any { it in '\u0900'..'\u097F' }) style.copy(fontFamily = androidx.compose.ui.text.font.FontFamily.Default) else style)
}
