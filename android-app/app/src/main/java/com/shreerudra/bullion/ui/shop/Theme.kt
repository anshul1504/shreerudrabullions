package com.shreerudra.bullion.ui.shop

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil.compose.AsyncImage
import com.shreerudra.bullion.R
import retrofit2.HttpException
import java.text.NumberFormat
import java.util.Locale

object Sr {
    val Black = Color(0xFF121110)
    val Ink = Color(0xFF1E1A14)
    val Gold = Color(0xFFC9A04E)
    val GoldDeep = Color(0xFFB8862F)
    val GoldSoft = Color(0xFFF6EEDC)
    val Cream = Color(0xFFF7F2E8)
    val Surface = Color(0xFFFFFFFF)
    val Text = Color(0xFF5F5A50)
    val Line = Color(0x1A121110)
    val Buy = Color(0xFF0F7A4A)
    val Sell = Color(0xFFB42318)
    val Up = Color(0xFF0F7A4A)
    val Down = Color(0xFFB42318)
    val GoldGradient = Brush.linearGradient(listOf(Color(0xFFD4AF63), Color(0xFFA97A26)))
    val DarkGradient = Brush.linearGradient(listOf(Color(0xFF121110), Color(0xFF2E2416)))

    val Sans = FontFamily(
        Font(R.font.poppins_regular, FontWeight.Normal),
        Font(R.font.poppins_bold, FontWeight.Bold),
        Font(R.font.poppins_extrabold, FontWeight.ExtraBold),
    )
    val Serif = FontFamily.Serif
}

fun serif(size: Int, color: Color = Sr.Black, weight: FontWeight = FontWeight.Medium) =
    TextStyle(fontFamily = Sr.Serif, fontSize = size.sp, fontWeight = weight, color = color, lineHeight = (size * 1.2).sp)

fun sans(size: Int, color: Color = Sr.Text, weight: FontWeight = FontWeight.Normal) =
    TextStyle(fontFamily = Sr.Sans, fontSize = size.sp, fontWeight = weight, color = color, lineHeight = (size * 1.45).sp)

private val inr = NumberFormat.getNumberInstance(Locale("en", "IN")).apply { maximumFractionDigits = 0 }

/** "145230.50" -> "₹ 1,45,231". Values that already contain commas are kept as they are. */
fun rupees(value: String?): String {
    val raw = value.orEmpty().replace(",", "").trim()
    val number = raw.toDoubleOrNull() ?: return if (value.isNullOrBlank()) "-" else "₹ $value"
    return "₹ " + inr.format(number)
}

fun grams(value: String): String {
    val n = value.toDoubleOrNull() ?: return value
    return if (n >= 1000 && n % 1000 == 0.0) "${(n / 1000).toInt()} kg" else "${if (n % 1 == 0.0) n.toInt().toString() else n.toString()} g"
}

fun Throwable.friendly(fallback: String = "Something went wrong. Please try again."): String {
    if (this is HttpException) {
        val body = runCatching { response()?.errorBody()?.string().orEmpty() }.getOrDefault("")
        val detail = Regex("\"detail\"\\s*:\\s*\"([^\"]+)\"").find(body)?.groupValues?.get(1)
            ?: Regex("\"[a-z_]+\"\\s*:\\s*\\[\\s*\"([^\"]+)\"").find(body)?.groupValues?.get(1)
        return detail ?: fallback
    }
    if (this is java.io.IOException) return "Could not reach the server. Check your internet connection."
    return fallback
}

val Throwable.isUnauthorized: Boolean get() = (this as? HttpException)?.code() == 401

@Composable
fun Eyebrow(text: String, color: Color = Sr.GoldDeep) {
    Text(text.uppercase(), style = sans(11, color, FontWeight.Bold).copy(letterSpacing = 1.2.sp))
}

@Composable
fun SectionHeader(eyebrow: String, title: String, modifier: Modifier = Modifier, action: String? = null, onAction: () -> Unit = {}) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.Bottom) {
        Column(Modifier.weight(1f)) {
            Eyebrow(eyebrow)
            Spacer(Modifier.height(4.dp))
            Text(title, style = serif(24))
        }
        if (action != null) {
            Text(action, style = sans(13, Sr.GoldDeep, FontWeight.Bold), modifier = Modifier.clickable(onClick = onAction).padding(4.dp))
        }
    }
}

@Composable
fun GoldButton(text: String, modifier: Modifier = Modifier, loading: Boolean = false, enabled: Boolean = true, icon: ImageVector? = null, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        enabled = enabled && !loading,
        modifier = modifier.height(52.dp),
        shape = RoundedCornerShape(14.dp),
        contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Color.Transparent, disabledContainerColor = Color.Transparent),
    ) {
        Box(
            Modifier
                .fillMaxWidth()
                .height(52.dp)
                .background(if (enabled) Sr.GoldGradient else Brush.linearGradient(listOf(Color(0xFFD9CBB0), Color(0xFFD9CBB0)))),
            contentAlignment = Alignment.Center,
        ) {
            if (loading) {
                CircularProgressIndicator(color = Color.White, strokeWidth = 2.dp, modifier = Modifier.size(22.dp))
            } else {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    if (icon != null) {
                        Icon(icon, null, tint = Color.White, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                    }
                    Text(text, style = sans(15, Color.White, FontWeight.Bold))
                }
            }
        }
    }
}

@Composable
fun DarkButton(text: String, modifier: Modifier = Modifier, icon: ImageVector? = null, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        modifier = modifier.height(52.dp),
        shape = RoundedCornerShape(14.dp),
        colors = ButtonDefaults.buttonColors(containerColor = Sr.Black, contentColor = Sr.Gold),
    ) {
        if (icon != null) {
            Icon(icon, null, modifier = Modifier.size(18.dp))
            Spacer(Modifier.width(8.dp))
        }
        Text(text, style = sans(15, Sr.Gold, FontWeight.Bold))
    }
}

@Composable
fun LineButton(text: String, modifier: Modifier = Modifier, color: Color = Sr.Black, onClick: () -> Unit) {
    OutlinedButton(
        onClick = onClick,
        modifier = modifier.height(52.dp),
        shape = RoundedCornerShape(14.dp),
        border = BorderStroke(1.dp, color.copy(alpha = 0.4f)),
    ) {
        Text(text, style = sans(15, color, FontWeight.Bold))
    }
}

@Composable
fun SrField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    password: Boolean = false,
    keyboard: KeyboardType = KeyboardType.Text,
    singleLine: Boolean = true,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label, style = sans(13)) },
        singleLine = singleLine,
        visualTransformation = if (password) PasswordVisualTransformation() else VisualTransformation.None,
        keyboardOptions = KeyboardOptions(keyboardType = if (password) KeyboardType.Password else keyboard),
        textStyle = sans(15, Sr.Black),
        shape = RoundedCornerShape(14.dp),
        colors = OutlinedTextFieldDefaults.colors(
            focusedBorderColor = Sr.GoldDeep,
            unfocusedBorderColor = Sr.Line,
            focusedLabelColor = Sr.GoldDeep,
            cursorColor = Sr.GoldDeep,
            unfocusedContainerColor = Sr.Cream,
            focusedContainerColor = Color.White,
        ),
        modifier = modifier.fillMaxWidth(),
    )
}

@Composable
fun Chip(text: String, selected: Boolean, onClick: () -> Unit) {
    Box(
        Modifier
            .clip(RoundedCornerShape(50))
            .background(if (selected) Sr.Black else Color.White)
            .border(1.dp, if (selected) Sr.Black else Sr.Line, RoundedCornerShape(50))
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 9.dp),
    ) {
        Text(text, style = sans(13, if (selected) Sr.Gold else Sr.Black, FontWeight.Bold))
    }
}

@Composable
fun RemoteImage(url: String, modifier: Modifier = Modifier, contentScale: ContentScale = ContentScale.Crop) {
    if (url.isBlank()) {
        Box(modifier.background(Sr.GoldSoft), contentAlignment = Alignment.Center) {
            Text("SRB", style = serif(18, Sr.GoldDeep))
        }
    } else {
        AsyncImage(model = url, contentDescription = null, contentScale = contentScale, modifier = modifier.background(Sr.Cream))
    }
}

@Composable
fun IconCircle(icon: ImageVector, modifier: Modifier = Modifier, dark: Boolean = true, size: Int = 44) {
    Box(
        modifier
            .size(size.dp)
            .clip(CircleShape)
            .background(if (dark) Sr.Black else Sr.GoldSoft),
        contentAlignment = Alignment.Center,
    ) {
        Icon(icon, null, tint = if (dark) Sr.Gold else Sr.GoldDeep, modifier = Modifier.size((size * 0.45).dp))
    }
}

@Composable
fun StatusPill(label: String, status: String) {
    val (bg, fg) = when (status) {
        "confirmed", "delivered", "paid" -> Color(0xFFE7F6EE) to Sr.Buy
        "rejected", "cancelled", "failed", "refunded" -> Color(0xFFFDECEA) to Sr.Sell
        "packed", "shipped", "ready" -> Color(0xFFE8F1FB) to Color(0xFF1D5FA8)
        else -> Color(0xFFFFF4DB) to Color(0xFF9A6700)
    }
    Text(
        label,
        style = sans(12, fg, FontWeight.Bold),
        modifier = Modifier.clip(RoundedCornerShape(50)).background(bg).padding(horizontal = 12.dp, vertical = 5.dp),
    )
}

@Composable
fun Card(modifier: Modifier = Modifier, padding: Int = 18, color: Color = Color.White, content: @Composable () -> Unit) {
    Column(
        modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(20.dp))
            .background(color)
            .border(1.dp, Sr.Line, RoundedCornerShape(20.dp))
            .padding(padding.dp),
        verticalArrangement = Arrangement.spacedBy(0.dp),
    ) { content() }
}

@Composable
fun Loading(modifier: Modifier = Modifier) {
    Box(modifier.fillMaxWidth().padding(40.dp), contentAlignment = Alignment.Center) {
        CircularProgressIndicator(color = Sr.GoldDeep, strokeWidth = 2.5.dp)
    }
}

@Composable
fun EmptyState(icon: ImageVector, title: String, body: String, action: String? = null, onAction: () -> Unit = {}) {
    Column(
        Modifier.fillMaxWidth().padding(vertical = 40.dp, horizontal = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        IconCircle(icon, size = 64, dark = false)
        Spacer(Modifier.height(16.dp))
        Text(title, style = serif(22))
        Spacer(Modifier.height(6.dp))
        Text(body, style = sans(14), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
        if (action != null) {
            Spacer(Modifier.height(18.dp))
            GoldButton(action, Modifier.width(220.dp), onClick = onAction)
        }
    }
}

@Composable
fun ErrorBox(text: String, modifier: Modifier = Modifier) {
    Text(
        text,
        style = sans(13, Sr.Sell),
        modifier = modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(Color(0xFFFDECEA)).padding(12.dp),
    )
}
