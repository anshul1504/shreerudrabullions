package com.shreerudra.bullion.ui.shop

import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.Call
import androidx.compose.material.icons.filled.Chat
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Timer
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material.icons.filled.WorkspacePremium
import androidx.compose.material.icons.outlined.SupportAgent
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import com.shreerudra.bullion.R
import com.shreerudra.bullion.data.ApiClient
import com.shreerudra.bullion.data.BookRequest
import com.shreerudra.bullion.data.BookingQuote
import com.shreerudra.bullion.data.BookingSettings
import com.shreerudra.bullion.data.HomeInfo
import com.shreerudra.bullion.data.LiveRatesResponse
import com.shreerudra.bullion.data.QuoteRequest
import com.shreerudra.bullion.data.RateRow
import com.shreerudra.bullion.data.SessionStore
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

/** Polls live rates every 3 seconds while on screen and remembers which way each value moved. */
class RatesState {
    var data by mutableStateOf<LiveRatesResponse?>(null)
    var error by mutableStateOf("")
    val moves = mutableStateMapOf<String, Int>()
    private val last = mutableMapOf<String, Double>()

    fun update(response: LiveRatesResponse) {
        response.rows.forEach { row ->
            listOf("buy" to row.buy, "sell" to row.sell).forEach { (side, value) ->
                val key = "${row.key}:$side"
                val now = value.replace(",", "").toDoubleOrNull() ?: return@forEach
                val before = last[key]
                if (before != null && now != before) moves[key] = if (now > before) 1 else -1
                last[key] = now
            }
        }
        data = response
        error = ""
    }
}

@Composable
fun rememberLiveRates(): RatesState {
    val state = remember { RatesState() }
    LaunchedEffect(Unit) {
        while (isActive) {
            runCatching { ApiClient.shop.liveRates(SessionStore.authHeader) }
                .onSuccess(state::update)
                .onFailure { if (state.data == null) state.error = it.friendly("Live rates are unavailable right now.") }
            delay(3000)
        }
    }
    return state
}

private fun rateColor(move: Int?) = when (move) {
    1 -> Sr.Up
    -1 -> Sr.Down
    else -> Sr.Black
}

// ---------------------------------------------------------------- Home

@Composable
fun HomeScreen(nav: NavHostController) {
    val context = LocalContext.current
    val rates = rememberLiveRates()
    var home by remember { mutableStateOf<HomeInfo?>(null) }
    var booking by remember { mutableStateOf<Pair<RateRow, String>?>(null) }
    LaunchedEffect(Unit) {
        runCatching { ApiClient.shop.home(SessionStore.authHeader) }.onSuccess { home = it }
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        // Header
        Column(
            Modifier
                .fillMaxWidth()
                .background(Sr.Black)
                .statusBarsPadding()
                .padding(horizontal = 18.dp)
                .padding(top = 10.dp, bottom = 22.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Image(painterResource(R.drawable.app_logo), null, modifier = Modifier.size(42.dp).clip(CircleShape))
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Text("Shree Rudra", style = serif(21, Sr.Gold))
                    Text(
                        if (Auth.loggedIn) "Welcome, ${Auth.userName.substringBefore(' ')}" else "Bullion & Jewels · Jhabua",
                        style = sans(11, Color.White.copy(alpha = 0.7f)),
                    )
                }
                IconButton(onClick = { nav.navigate("chat") }) {
                    Icon(Icons.Outlined.SupportAgent, "Chat with us", tint = Sr.Gold)
                }
            }
            Spacer(Modifier.height(14.dp))
            Row(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(Color.White.copy(alpha = 0.08f))
                    .border(1.dp, Color.White.copy(alpha = 0.12f), RoundedCornerShape(14.dp))
                    .clickable { nav.openTab("shop?q=&metal=") }
                    .padding(horizontal = 14.dp, vertical = 13.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(Icons.Filled.Search, null, tint = Sr.Gold, modifier = Modifier.size(20.dp))
                Spacer(Modifier.width(10.dp))
                Text("Search rings, chains, coins...", style = sans(14, Color.White.copy(alpha = 0.6f)))
            }
        }

        // Hero with live rates
        Box(Modifier.fillMaxWidth().background(Sr.Black).padding(horizontal = 18.dp).padding(bottom = 20.dp)) {
            Column(
                Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(24.dp))
                    .background(Brush.linearGradient(listOf(Color(0xFF2E2416), Color(0xFF15120E))))
                    .border(1.dp, Sr.Gold.copy(alpha = 0.35f), RoundedCornerShape(24.dp))
                    .padding(18.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Eyebrow("Today's rates", Sr.Gold)
                        Text("Live Market", style = serif(24, Color.White))
                    }
                    LiveDot()
                }
                Spacer(Modifier.height(10.dp))
                val rows = rates.data?.rows.orEmpty().take(4)
                if (rows.isEmpty()) {
                    Text(rates.error.ifBlank { "Loading rates..." }, style = sans(13, Color.White.copy(alpha = 0.7f)), modifier = Modifier.padding(vertical = 16.dp))
                }
                rows.forEach { row ->
                    Row(
                        Modifier.fillMaxWidth().padding(vertical = 9.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text(row.label, style = sans(14, Color.White, FontWeight.Bold))
                            Text(row.unit, style = sans(11, Color.White.copy(alpha = 0.55f)))
                        }
                        val move = rates.moves["${row.key}:sell"]
                        val color by animateColorAsState(
                            when (move) { 1 -> Color(0xFF4ADE80); -1 -> Color(0xFFF87171); else -> Color.White }, label = "hero",
                        )
                        Text(rupees(row.sell), style = sans(17, color, FontWeight.Bold))
                    }
                }
                Spacer(Modifier.height(12.dp))
                GoldButton("Book At Live Rate", Modifier.fillMaxWidth(), icon = Icons.Filled.Bolt) { nav.openTab(Routes.RATES) }
            }
        }

        Column(Modifier.padding(horizontal = 18.dp)) {
            Spacer(Modifier.height(20.dp))
            // Trust row
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                TrustTile(Icons.Filled.Bolt, "Live rates", Modifier.weight(1f))
                TrustTile(Icons.Filled.Lock, "Rate lock", Modifier.weight(1f))
                TrustTile(Icons.Filled.Verified, "BIS hallmark", Modifier.weight(1f))
            }

            Spacer(Modifier.height(26.dp))
            SectionHeader("Quick shop", "Shop By Metal")
            Spacer(Modifier.height(12.dp))
        }
        Row(
            Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Chip("Gold", false) { nav.openTab("shop?q=&metal=gold") }
            Chip("Silver", false) { nav.openTab("shop?q=&metal=silver") }
            Chip("24K", false) { nav.openTab("shop?q=24K&metal=") }
            Chip("22K", false) { nav.openTab("shop?q=22K&metal=") }
            Chip("18K", false) { nav.openTab("shop?q=18K&metal=") }
            Chip("Coins", false) { nav.openTab("shop?q=coin&metal=") }
        }

        // Collections
        Spacer(Modifier.height(26.dp))
        SectionHeader("Collections", "Bullion & Jewellery", Modifier.padding(horizontal = 18.dp), action = "View all") { nav.openTab("shop?q=&metal=") }
        Spacer(Modifier.height(12.dp))
        val categories = home?.categories.orEmpty()
        LazyRow(
            contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item { CollectionCard("Gold Bullion", "Book at live rate", home?.sliders?.firstOrNull()?.image.orEmpty()) { nav.openTab(Routes.RATES) } }
            item { CollectionCard("Silver Bullion", "Peti, chorsa & kacchi", "") { nav.openTab(Routes.RATES) } }
            items(categories) { cat ->
                CollectionCard(cat.title, cat.subtitle.ifBlank { "Shop now" }, cat.image) { nav.openTab("shop?q=${cat.title}&metal=") }
            }
        }

        // New arrivals
        val products = home?.products.orEmpty()
        if (products.isNotEmpty()) {
            Spacer(Modifier.height(28.dp))
            SectionHeader("New arrivals", "Signature Pieces", Modifier.padding(horizontal = 18.dp), action = "Shop all") { nav.openTab("shop?q=&metal=") }
            Spacer(Modifier.height(12.dp))
            Column(Modifier.padding(horizontal = 18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                products.take(6).chunked(2).forEach { pair ->
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        pair.forEach { p ->
                            ProductTile(
                                title = p.title, category = p.category, price = p.price, oldPrice = p.old_price, image = p.image,
                                inStock = true, modifier = Modifier.weight(1f),
                                onAdd = { com.shreerudra.bullion.data.CartStore.add(p.slug) },
                            ) { nav.navigate("product/${p.slug}") }
                        }
                        if (pair.size == 1) Spacer(Modifier.weight(1f))
                    }
                }
            }
        }

        // Offer banner
        Spacer(Modifier.height(28.dp))
        Column(
            Modifier
                .padding(horizontal = 18.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(24.dp))
                .background(Sr.DarkGradient)
                .padding(22.dp),
        ) {
            Eyebrow("Bullion booking", Sr.Gold)
            Spacer(Modifier.height(6.dp))
            Text("Lock Today's Rate In One Tap", style = serif(24, Color.White))
            Spacer(Modifier.height(6.dp))
            Text("Choose Buy or Sell, enter grams, and our desk confirms it.", style = sans(13, Color.White.copy(alpha = 0.75f)))
            Spacer(Modifier.height(16.dp))
            GoldButton("Book Now", Modifier.width(170.dp)) { nav.openTab(Routes.RATES) }
        }

        // Why us
        Spacer(Modifier.height(28.dp))
        SectionHeader("Why choose us", "The Promise Of Purity", Modifier.padding(horizontal = 18.dp))
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            WhyRow(Icons.Filled.WorkspacePremium, "Fair live-rate pricing", "Prices follow the market, no hidden charges.")
            WhyRow(Icons.Filled.Verified, "Certified hallmark purity", "BIS hallmarked gold with purity on every piece.")
            WhyRow(Icons.Filled.CheckCircle, "Personal, safe dealing", "Every booking and order is confirmed by our desk.")
        }

        // Contact strip
        Spacer(Modifier.height(28.dp))
        Column(
            Modifier
                .padding(horizontal = 18.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(24.dp))
                .background(Sr.GoldSoft)
                .padding(20.dp),
        ) {
            Text("Need help?", style = serif(22))
            Text(home?.address?.ifBlank { null } ?: "Talk to our bullion desk", style = sans(13))
            if (!home?.weekday_time.isNullOrBlank()) {
                Text("${home?.weekday_label}: ${home?.weekday_time}", style = sans(12))
            }
            Spacer(Modifier.height(14.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                DarkButton("Call", Modifier.weight(1f), icon = Icons.Filled.Call) {
                    home?.phone?.takeIf { it.isNotBlank() }?.let { Links.dial(context, it) }
                }
                DarkButton("Chat", Modifier.weight(1f), icon = Icons.Filled.Chat) { nav.navigate("chat") }
            }
            Spacer(Modifier.height(10.dp))
            Text(
                "About us",
                style = sans(13, Sr.GoldDeep, FontWeight.Bold),
                modifier = Modifier.clickable { nav.navigate("about") }.padding(vertical = 6.dp),
            )
        }
        Spacer(Modifier.height(30.dp))
    }

    booking?.let { (row, side) -> BookingSheet(row, side, rates) { booking = null } }
}

@Composable
fun LiveDot() {
    Row(
        Modifier.clip(RoundedCornerShape(50)).background(Color(0x334ADE80)).padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(7.dp).clip(CircleShape).background(Color(0xFF4ADE80)))
        Spacer(Modifier.width(6.dp))
        Text("LIVE", style = sans(11, Color(0xFF4ADE80), FontWeight.Bold))
    }
}

@Composable
private fun TrustTile(icon: ImageVector, label: String, modifier: Modifier) {
    Column(
        modifier.clip(RoundedCornerShape(16.dp)).background(Color.White).border(1.dp, Sr.Line, RoundedCornerShape(16.dp)).padding(12.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Icon(icon, null, tint = Sr.GoldDeep, modifier = Modifier.size(22.dp))
        Spacer(Modifier.height(6.dp))
        Text(label, style = sans(12, Sr.Black, FontWeight.Bold))
    }
}

@Composable
private fun CollectionCard(title: String, subtitle: String, image: String, onClick: () -> Unit) {
    Box(
        Modifier
            .width(170.dp)
            .height(210.dp)
            .clip(RoundedCornerShape(22.dp))
            .background(Sr.DarkGradient)
            .clickable(onClick = onClick),
    ) {
        if (image.isNotBlank()) RemoteImage(image, Modifier.fillMaxSize())
        Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xE6080706)))))
        Column(Modifier.align(Alignment.BottomStart).padding(14.dp)) {
            Text(subtitle.uppercase(), style = sans(10, Sr.Gold, FontWeight.Bold), maxLines = 1)
            Text(title, style = serif(20, Color.White), maxLines = 2)
        }
        Box(
            Modifier.align(Alignment.TopEnd).padding(12.dp).size(32.dp).clip(CircleShape).background(Sr.Gold),
            contentAlignment = Alignment.Center,
        ) {
            Icon(Icons.AutoMirrored.Filled.ArrowForward, null, tint = Sr.Black, modifier = Modifier.size(16.dp))
        }
    }
}

@Composable
private fun WhyRow(icon: ImageVector, title: String, body: String) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(Color.White).padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconCircle(icon)
        Spacer(Modifier.width(12.dp))
        Column {
            Text(title, style = sans(15, Sr.Black, FontWeight.Bold))
            Text(body, style = sans(12))
        }
    }
}

// ---------------------------------------------------------------- Live rates

@Composable
fun RatesScreen() {
    val rates = rememberLiveRates()
    var booking by remember { mutableStateOf<Pair<RateRow, String>?>(null) }
    val data = rates.data

    LazyColumn(Modifier.fillMaxSize(), contentPadding = androidx.compose.foundation.layout.PaddingValues(bottom = 24.dp)) {
        item {
            Column(
                Modifier.fillMaxWidth().background(Sr.Black).statusBarsPadding().padding(18.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Eyebrow("Live market desk", Sr.Gold)
                        Text("Bullion Rates", style = serif(28, Color.White))
                    }
                    LiveDot()
                }
                Spacer(Modifier.height(6.dp))
                Text("Updated ${data?.rate_updated.orEmpty().ifBlank { "-" }}", style = sans(12, Color.White.copy(alpha = 0.6f)))
                Spacer(Modifier.height(14.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    MarketTile("USD/INR", data?.market_summary?.usd_inr.orEmpty(), Modifier.weight(1f))
                    MarketTile("Gold $", data?.market_summary?.gold_usd.orEmpty(), Modifier.weight(1f))
                    MarketTile("Silver $", data?.market_summary?.silver_usd.orEmpty(), Modifier.weight(1f))
                }
            }
        }
        if (data == null) {
            item { if (rates.error.isNotBlank()) ErrorBox(rates.error, Modifier.padding(18.dp)) else Loading() }
        }
        items(data?.rows.orEmpty(), key = { it.key }) { row ->
            RateCard(row, rates) { side -> Auth.require("Login or create a free account to book ${row.label}.") { booking = row to side } }
        }
        item {
            Text(
                "Rates are indicative. Bookings are confirmed by the bullion desk.",
                style = sans(12),
                modifier = Modifier.padding(horizontal = 18.dp, vertical = 10.dp),
            )
        }
    }
    booking?.let { (row, side) -> BookingSheet(row, side, rates) { booking = null } }
}

@Composable
private fun MarketTile(label: String, value: String, modifier: Modifier) {
    Column(modifier.clip(RoundedCornerShape(14.dp)).background(Color.White.copy(alpha = 0.07f)).padding(10.dp)) {
        Text(label, style = sans(11, Color.White.copy(alpha = 0.6f)))
        Text(value.ifBlank { "-" }, style = sans(14, Sr.Gold, FontWeight.Bold), maxLines = 1)
    }
}

@Composable
private fun RateCard(row: RateRow, rates: RatesState, onBook: (String) -> Unit) {
    Column(
        Modifier
            .padding(horizontal = 18.dp, vertical = 6.dp)
            .fillMaxWidth()
            .clip(RoundedCornerShape(20.dp))
            .background(Color.White)
            .border(1.dp, Sr.Line, RoundedCornerShape(20.dp))
            .padding(16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(10.dp).clip(CircleShape).background(if (row.label.contains("SILVER", true)) Color(0xFF9AA3A8) else Sr.Gold))
            Spacer(Modifier.width(10.dp))
            Text(row.label, style = serif(18), modifier = Modifier.weight(1f))
            Text(row.unit, style = sans(12, Sr.Text, FontWeight.Bold))
        }
        Spacer(Modifier.height(12.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            listOf("buy" to row.buy, "sell" to row.sell).forEach { (side, value) ->
                val move = rates.moves["${row.key}:$side"]
                val bg by animateColorAsState(
                    when (move) { 1 -> Color(0xFFE7F6EE); -1 -> Color(0xFFFDECEA); else -> Sr.Cream }, label = "bg",
                )
                Column(Modifier.weight(1f).clip(RoundedCornerShape(14.dp)).background(bg).padding(12.dp)) {
                    Text(side.uppercase(), style = sans(11, Sr.Text, FontWeight.Bold))
                    Text(if (value.isBlank()) "-" else value, style = sans(20, rateColor(move), FontWeight.Bold))
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            SideButton("Buy", Sr.Buy, Modifier.weight(1f)) { onBook("buy") }
            SideButton("Sell", Sr.Sell, Modifier.weight(1f)) { onBook("sell") }
        }
    }
}

@Composable
private fun SideButton(text: String, color: Color, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier.height(44.dp).clip(RoundedCornerShape(50)).background(color).clickable(onClick = onClick),
        contentAlignment = Alignment.Center,
    ) { Text(text, style = sans(14, Color.White, FontWeight.Bold)) }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BookingSheet(row: RateRow, initialSide: String, rates: RatesState, onClose: () -> Unit) {
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val scope = rememberCoroutineScope()
    val toaster = LocalToaster.current
    var side by remember { mutableStateOf(initialSide) }
    var qty by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    var settings by remember { mutableStateOf<BookingSettings?>(null) }
    var quote by remember { mutableStateOf<BookingQuote?>(null) }
    var secondsLeft by remember { mutableStateOf(0) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var done by remember { mutableStateOf("") }

    val live = rates.data?.rows?.firstOrNull { it.key == row.key } ?: row
    val liveRate = if (side == "buy") live.sell else live.buy
    val unitGrams = if (row.unit.contains("KG", true)) 1000.0 else 10.0
    val isSilver = row.label.contains("SILVER", true)

    LaunchedEffect(Unit) { runCatching { ApiClient.shop.bookingSettings() }.onSuccess { settings = it } }
    LaunchedEffect(quote) {
        val q = quote ?: return@LaunchedEffect
        secondsLeft = q.expires_in
        while (secondsLeft > 0) {
            delay(1000)
            secondsLeft -= 1
        }
        if (quote == q) {
            quote = null
            error = "The locked rate expired. Please lock the latest rate again."
        }
    }

    ModalBottomSheet(onDismissRequest = onClose, sheetState = sheet, containerColor = Color.White) {
        Column(
            Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).imePadding().padding(horizontal = 22.dp).padding(bottom = 28.dp),
        ) {
            if (done.isNotBlank()) {
                Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
                    IconCircle(Icons.Filled.CheckCircle, size = 72, dark = false)
                    Spacer(Modifier.height(14.dp))
                    Text("Booking received", style = serif(26))
                    Spacer(Modifier.height(6.dp))
                    Text(done, style = sans(14), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                    Spacer(Modifier.height(18.dp))
                    GoldButton("Done", Modifier.fillMaxWidth()) { onClose() }
                }
                return@Column
            }
            Eyebrow("Book at live rate")
            Text("${if (side == "buy") "Buy" else "Sell"} ${row.label}", style = serif(26))
            Spacer(Modifier.height(14.dp))
            Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(50)).background(Sr.Cream).padding(4.dp)) {
                listOf("buy" to Sr.Buy, "sell" to Sr.Sell).forEach { (s, color) ->
                    val allowed = settings?.let { if (s == "buy") it.allow_buy else it.allow_sell } ?: true
                    Box(
                        Modifier
                            .weight(1f)
                            .clip(RoundedCornerShape(50))
                            .background(if (side == s) color else Color.Transparent)
                            .clickable(enabled = allowed && quote == null) { side = s; error = "" }
                            .padding(vertical = 10.dp),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            s.replaceFirstChar { it.uppercase() },
                            style = sans(14, if (side == s) Color.White else if (allowed) Sr.Text else Sr.Line, FontWeight.Bold),
                        )
                    }
                }
            }
            Spacer(Modifier.height(14.dp))
            if (error.isNotBlank()) {
                ErrorBox(error)
                Spacer(Modifier.height(10.dp))
            }
            settings?.takeIf { !it.is_enabled }?.let {
                ErrorBox(it.closed_message)
                Spacer(Modifier.height(10.dp))
            }

            val q = quote
            if (q == null) {
                Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(Sr.GoldSoft).padding(16.dp)) {
                    Text("LIVE ${side.uppercase()} RATE", style = sans(11, Sr.Text, FontWeight.Bold))
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(if (liveRate.isBlank()) "Closed" else rupees(liveRate), style = serif(28))
                        Spacer(Modifier.width(8.dp))
                        Text("per ${row.unit}", style = sans(13), modifier = Modifier.padding(bottom = 4.dp))
                    }
                }
                Spacer(Modifier.height(14.dp))
                SrField(qty, { qty = it.filter { c -> c.isDigit() || c == '.' }.take(9) }, "Quantity (grams)", keyboard = KeyboardType.Decimal)
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.horizontalScroll(rememberScrollState())) {
                    (if (isSilver) listOf(500, 1000, 5000) else listOf(1, 10, 50, 100)).forEach { g ->
                        Chip(grams(g.toString()), qty == g.toString()) { qty = g.toString() }
                    }
                }
                val limits = if (isSilver) settings?.silver else settings?.gold
                if (limits != null && limits.min_grams.isNotBlank()) {
                    Spacer(Modifier.height(6.dp))
                    Text("Min ${grams(limits.min_grams.trimEnd('0').trimEnd('.'))} · Max ${grams(limits.max_grams.trimEnd('0').trimEnd('.'))}", style = sans(12))
                }
                val estimate = (qty.toDoubleOrNull() ?: 0.0) * (liveRate.replace(",", "").toDoubleOrNull() ?: 0.0) / unitGrams
                Spacer(Modifier.height(12.dp))
                Row(Modifier.fillMaxWidth()) {
                    Text("Estimated amount", style = sans(14), modifier = Modifier.weight(1f))
                    Text(if (estimate > 0) rupees("%.2f".format(estimate)) else "-", style = sans(16, Sr.Black, FontWeight.Bold))
                }
                Spacer(Modifier.height(16.dp))
                GoldButton("Lock Rate", Modifier.fillMaxWidth(), loading = loading, icon = Icons.Filled.Lock) {
                    if ((qty.toDoubleOrNull() ?: 0.0) <= 0) { error = "Enter the quantity in grams."; return@GoldButton }
                    error = ""
                    loading = true
                    scope.launch {
                        runCatching { ApiClient.shop.quote(SessionStore.authorization, QuoteRequest(row.key, side, qty)) }
                            .onSuccess { quote = it }
                            .onFailure {
                                if (it.isUnauthorized) { Auth.logout(); onClose(); Auth.require("Please login again to book.") {} }
                                else error = it.friendly("Could not lock the rate.")
                            }
                        loading = false
                    }
                }
            } else {
                Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).border(1.dp, Sr.Line, RoundedCornerShape(16.dp))) {
                    Row(
                        Modifier.fillMaxWidth().background(Sr.Black).padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Icon(Icons.Filled.Timer, null, tint = Sr.Gold, modifier = Modifier.size(18.dp))
                        Spacer(Modifier.width(8.dp))
                        Text("Rate locked for ", style = sans(13, Color.White))
                        Text("${secondsLeft}s", style = sans(13, Sr.Gold, FontWeight.Bold))
                    }
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        SummaryLine("Product", q.rate_label)
                        SummaryLine("Type", if (q.side == "buy") "Buy" else "Sell")
                        SummaryLine("Quantity", grams(q.quantity_grams))
                        SummaryLine("Rate", "${rupees(q.rate)} / ${q.unit}")
                        SummaryLine("Total", rupees(q.amount), bold = true)
                    }
                }
                Spacer(Modifier.height(12.dp))
                SrField(note, { note = it.take(500) }, "Note for the desk (optional)", singleLine = false)
                Spacer(Modifier.height(16.dp))
                GoldButton("Confirm Booking", Modifier.fillMaxWidth(), loading = loading) {
                    loading = true
                    scope.launch {
                        runCatching { ApiClient.shop.book(SessionStore.authorization, BookRequest(q.quote_token, note.trim())) }
                            .onSuccess {
                                done = it.message + (it.booking?.let { b -> " Booking #${b.id}." } ?: "")
                                quote = null
                            }
                            .onFailure { error = it.friendly("Could not place the booking.") }
                        loading = false
                    }
                }
                Text(
                    "Change quantity",
                    style = sans(13, Sr.Text),
                    modifier = Modifier.align(Alignment.CenterHorizontally).clickable { quote = null }.padding(12.dp),
                )
                Text("Your booking is a request. The desk confirms it and you will be notified.", style = sans(12))
            }
        }
    }
}

@Composable
fun SummaryLine(label: String, value: String, bold: Boolean = false) {
    Row(Modifier.fillMaxWidth()) {
        Text(label, style = sans(if (bold) 16 else 14), modifier = Modifier.weight(1f))
        Text(value, style = sans(if (bold) 18 else 14, Sr.Black, FontWeight.Bold))
    }
}
