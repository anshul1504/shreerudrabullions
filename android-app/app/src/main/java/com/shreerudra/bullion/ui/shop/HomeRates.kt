package com.shreerudra.bullion.ui.shop

import androidx.lifecycle.repeatOnLifecycle
import com.shreerudra.bullion.data.HomeProductSection
import android.net.Uri
import coil.compose.AsyncImage
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.basicMarquee
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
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
import androidx.compose.material.icons.outlined.AccountCircle
import androidx.compose.material.icons.outlined.SupportAgent
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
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
    val lifecycle = androidx.lifecycle.compose.LocalLifecycleOwner.current.lifecycle
    LaunchedEffect(lifecycle) {
        lifecycle.repeatOnLifecycle(androidx.lifecycle.Lifecycle.State.STARTED) {
            while (isActive) {
                val started = android.os.SystemClock.elapsedRealtime()
                try {
                    state.update(ApiClient.shop.liveRates(SessionStore.authHeader))
                } catch (cancelled: kotlinx.coroutines.CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    state.error = error.friendly("Live rates are unavailable right now.")
                }
                val interval = if (state.error.isBlank()) 1000L else 3000L
                delay((interval - (android.os.SystemClock.elapsedRealtime() - started)).coerceAtLeast(100L))
            }
        }
    }
    return state
}

fun ratePrice(value: String): String = if (value.isBlank()) "—" else "₹ ${value.replace(",", "")}"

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

    Column(Modifier.fillMaxSize().background(Sr.Surface)) {
        Row(
            Modifier.fillMaxWidth().background(Sr.Surface).padding(horizontal = 16.dp, vertical = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Image(painterResource(R.drawable.app_logo), "Shree Rudra", modifier = Modifier.size(40.dp).clip(CircleShape))
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Text("Shree Rudra", style = sans(20, Sr.Black, FontWeight.SemiBold), maxLines = 1, overflow = TextOverflow.Ellipsis)
                Text("Bullion & Jewels · Jhabua", style = sans(10, Sr.Text), maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.width(6.dp))
            IconButton(onClick = { nav.navigate("chat") }, modifier = Modifier.size(44.dp)) {
                Icon(Icons.Outlined.SupportAgent, UiLanguage.text("Chat With Us"), tint = Sr.GoldDeep, modifier = Modifier.size(23.dp))
            }
            IconButton(onClick = { nav.openTab(Routes.ACCOUNT) }, modifier = Modifier.size(44.dp)) {
                Icon(Icons.Outlined.AccountCircle, UiLanguage.text("Account"), tint = Sr.Black, modifier = Modifier.size(23.dp))
            }
        }
        Box(Modifier.fillMaxWidth().height(1.dp).background(Sr.Line))
        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState())) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 12.dp)
                    .clip(RoundedCornerShape(12.dp)).background(Sr.Cream)
                    .border(1.dp, Sr.Line, RoundedCornerShape(12.dp))
                    .clickable { nav.openTab("shop?q=&metal=") }
                    .padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(Icons.Filled.Search, null, tint = Sr.GoldDeep, modifier = Modifier.size(20.dp))
                Spacer(Modifier.width(10.dp))
                Text("Search bullion & jewellery", style = sans(13, Sr.Text), maxLines = 1, overflow = TextOverflow.Ellipsis)
            }

        // Editorial storefront hero, using the admin's campaign artwork.
        Box(Modifier.fillMaxWidth().background(Sr.Surface).padding(horizontal = 18.dp).padding(bottom = 16.dp).height(220.dp).clip(RoundedCornerShape(18.dp))) {
            val campaign = home?.sliders?.firstOrNull { it.image.isNotBlank() }
            if (campaign != null) AsyncImage(
                model = campaign.image, contentDescription = null,
                placeholder = painterResource(R.drawable.auth_bullion_bg),
                error = painterResource(R.drawable.auth_bullion_bg),
                contentScale = androidx.compose.ui.layout.ContentScale.Crop, modifier = Modifier.fillMaxSize(),
            )
            else Image(painterResource(R.drawable.auth_bullion_bg), null, contentScale = androidx.compose.ui.layout.ContentScale.Crop, modifier = Modifier.fillMaxSize())
            Box(Modifier.fillMaxSize().background(Brush.horizontalGradient(listOf(Color(0xEB121110), Color(0x33121110)))))
            Column(Modifier.align(Alignment.CenterStart).padding(18.dp)) {
                Eyebrow("BULLION & FINE JEWELLERY", Sr.Gold)
                Spacer(Modifier.height(8.dp))
                Text(campaign?.title?.ifBlank { null } ?: "Precious metals.\nTimeless elegance.", style = serif(26, Color.White).copy(lineHeight = 32.sp), maxLines = 2)
                Spacer(Modifier.height(8.dp))
                Text("Discover our collection. Book bullion at live rates.", style = sans(13, Color.White.copy(alpha = 0.88f)))
                Spacer(Modifier.height(16.dp))
                GoldButton("Explore Collection", Modifier.width(210.dp), icon = Icons.AutoMirrored.Filled.ArrowForward) { nav.openTab("shop?q=&metal=") }
            }
        }

        // Compact market overview keeps both main rates visible above shopping content.
        Column(
            Modifier.padding(horizontal = 18.dp).fillMaxWidth()
                .clip(RoundedCornerShape(16.dp)).background(Sr.Surface)
                .border(1.dp, Sr.Line, RoundedCornerShape(16.dp)).padding(16.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Live Market", style = sans(18, Sr.Black, FontWeight.SemiBold), modifier = Modifier.weight(1f))
                LiveDot(rates.data != null && rates.error.isBlank())
            }
            Spacer(Modifier.height(16.dp))
            val previewRows = rates.data?.rows.orEmpty().filter { it.key == "gold_rtgs" || it.key == "silver_rtgs" }
                .ifEmpty { rates.data?.rows.orEmpty().take(2) }
            if (previewRows.isEmpty()) {
                Text(rates.error.ifBlank { if (rates.data == null) "Loading rates..." else "Rates are currently unavailable" }, style = sans(13), modifier = Modifier.padding(vertical = 12.dp))
            } else {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    previewRows.forEachIndexed { index, row ->
                        if (index > 0) Box(Modifier.width(1.dp).height(62.dp).background(Sr.Line))
                        Column(Modifier.weight(1f)) {
                            Text(row.label, style = sans(11, Sr.Text, FontWeight.Medium), maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Spacer(Modifier.height(5.dp))
                            val move = rates.moves["${row.key}:sell"]
                            Text(ratePrice(row.sell), style = sans(21, when (move) { 1 -> Sr.Up; -1 -> Sr.Down; else -> Sr.Black }, FontWeight.SemiBold), maxLines = 1)
                            Text(row.unit, style = sans(11))
                        }
                    }
                }
            }
            Spacer(Modifier.height(12.dp))
            Box(Modifier.fillMaxWidth().height(1.dp).background(Sr.Line))
            androidx.compose.material3.TextButton(onClick = { nav.openTab(Routes.RATES) }, modifier = Modifier.fillMaxWidth()) {
                Text("View Live Rates", style = sans(13, Sr.GoldDeep, FontWeight.SemiBold))
                Spacer(Modifier.weight(1f))
                Icon(Icons.AutoMirrored.Filled.ArrowForward, null, tint = Sr.GoldDeep, modifier = Modifier.size(18.dp))
            }
        }

        Column(Modifier.padding(horizontal = 18.dp)) {
            Spacer(Modifier.height(20.dp))
            // Trust row
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                TrustTile(Icons.Filled.Bolt, "Live rates", Modifier.weight(1f))
                TrustTile(Icons.Filled.Lock, "Rate lock", Modifier.weight(1f))
                TrustTile(Icons.Filled.Verified, "Desk support", Modifier.weight(1f))
            }

            Spacer(Modifier.height(24.dp))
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
        Spacer(Modifier.height(24.dp))
        SectionHeader("Collections", "Bullion & Jewellery", Modifier.padding(horizontal = 18.dp), action = "View all") { nav.openTab("shop?q=&metal=") }
        Spacer(Modifier.height(12.dp))
        val categories = home?.categories.orEmpty()
        LazyRow(
            contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item { CollectionCard("Gold Bullion", "Book at live rate", home?.sliders?.firstOrNull()?.image.orEmpty()) { nav.openTab(Routes.RATES) } }
            item { CollectionCard("Silver Bullion", "Peti, chorsa & kacchi", categories.firstOrNull { it.title.contains("silver", true) }?.image.orEmpty()) { nav.openTab(Routes.RATES) } }
            items(categories) { cat ->
                CollectionCard(cat.title, cat.subtitle.ifBlank { "Shop now" }, cat.image) { nav.openTab("shop?q=${Uri.encode(cat.title)}&metal=") }
            }
        }

        val productSections = home?.product_sections.orEmpty().filter { it.products.orEmpty().isNotEmpty() }
            .ifEmpty {
                home?.products.orEmpty().takeIf { it.isNotEmpty() }?.let {
                    listOf(HomeProductSection(key = "new_arrivals", title = "New Arrivals", subtitle = "Fresh from our collection", products = it))
                }.orEmpty()
            }
        productSections.forEach { section ->
            Spacer(Modifier.height(24.dp))
            HomeProductShelf(section, nav)
        }

        // Offer banner
        Spacer(Modifier.height(24.dp))
        Column(
            Modifier
                .padding(horizontal = 18.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(16.dp))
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

        // Clear steps keep new visitors comfortable with rate booking.
        Spacer(Modifier.height(24.dp))
        SectionHeader("Simple & personal", "Your Booking Journey", Modifier.padding(horizontal = 18.dp))
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            listOf(
                "01" to ("Choose your metal" to "Compare the live Buy and Sell rates."),
                "02" to ("Lock your rate" to "Enter the quantity and review your quote."),
                "03" to ("Desk confirmation" to "Track the request in Account → Rate Bookings."),
            ).forEach { (number, copy) ->
                Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Sr.Cream).padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(number, style = sans(27, Sr.GoldDeep, FontWeight.SemiBold), modifier = Modifier.width(48.dp))
                    Column {
                        Text(copy.first, style = sans(14, Sr.Black, FontWeight.Bold))
                        Text(copy.second, style = sans(12))
                    }
                }
            }
        }

        // Only testimonials actually supplied by the admin.
        val testimonials = home?.testimonials.orEmpty().filter { it.message.isNotBlank() }
        if (testimonials.isNotEmpty()) {
            Spacer(Modifier.height(24.dp))
            SectionHeader("From our customers", "Words Of Trust", Modifier.padding(horizontal = 18.dp))
            Spacer(Modifier.height(12.dp))
            LazyRow(contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 18.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                items(testimonials) { review ->
                    Column(Modifier.width(280.dp).clip(RoundedCornerShape(18.dp)).background(Sr.Surface).padding(20.dp)) {
                        Text("“", style = serif(36, Sr.GoldDeep))
                        Text(review.message, style = sans(13, Sr.Black), maxLines = 6, overflow = TextOverflow.Ellipsis)
                        Spacer(Modifier.height(14.dp))
                        Text(review.name, style = sans(13, Sr.Black, FontWeight.Bold))
                        if (review.role.isNotBlank()) Text(review.role, style = sans(11))
                    }
                }
            }
        }

        // Why us
        Spacer(Modifier.height(24.dp))
        SectionHeader("Why choose us", "The Promise Of Purity", Modifier.padding(horizontal = 18.dp))
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            WhyRow(Icons.Filled.WorkspacePremium, "Transparent rate display", "Compare current Buy and Sell prices before booking.")
            WhyRow(Icons.Filled.Verified, "Product details", "Review weight, purity and availability before ordering.")
            WhyRow(Icons.Filled.CheckCircle, "Personal, safe dealing", "Every booking and order is confirmed by our desk.")
        }

        // Contact strip
        Spacer(Modifier.height(24.dp))
        Column(
            Modifier
                .padding(horizontal = 18.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(16.dp))
                .background(Sr.GoldSoft)
                .padding(20.dp),
        ) {
            Text("Need help?", style = serif(22))
            Text(home?.address?.ifBlank { null } ?: "Talk to our bullion desk", style = sans(13))
            if (!home?.weekday_time.isNullOrBlank()) {
                Text("${home?.weekday_label}: ${home?.weekday_time}", style = sans(12))
            }
            Spacer(Modifier.height(14.dp))
            TradingContacts(home?.booking_phone_numbers.orEmpty(), home?.help_phone_numbers.orEmpty())
            Spacer(Modifier.height(12.dp))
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

    }
    booking?.let { (row, side) -> BookingSheet(row, side, rates) { booking = null } }
}

@Composable
private fun HomeProductShelf(section: HomeProductSection, nav: NavHostController) {
    SectionHeader(section.subtitle, section.title, Modifier.padding(horizontal = 18.dp), action = "View all") {
        nav.openTab("shop?q=${Uri.encode(section.query)}&metal=${Uri.encode(section.metal)}")
    }
    Spacer(Modifier.height(12.dp))
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val tileWidth = (maxWidth * 0.43f).coerceIn(156.dp, 210.dp)
        LazyRow(
            contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 18.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            items(section.products, key = { it.id }) { product ->
                ProductTile(
                    title = product.title, category = product.category, price = product.price,
                    oldPrice = product.old_price, image = product.image, inStock = product.is_in_stock,
                    modifier = Modifier.width(tileWidth),
                    onAdd = { com.shreerudra.bullion.data.CartStore.add(product.slug) },
                ) { nav.navigate("product/${product.slug}") }
            }
        }
    }
}

@Composable
fun LiveDot(active: Boolean = true) {
    val statusColor = if (active) { if (Appearance.dark) Color(0xFF4ADE80) else Color(0xFF147D4E) } else { if (Appearance.dark) Color(0xFFF87171) else Color(0xFFB42318) }
    Row(
        Modifier.clip(RoundedCornerShape(50)).background(statusColor.copy(alpha = 0.12f)).padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(7.dp).clip(CircleShape).background(statusColor))
        Spacer(Modifier.width(6.dp))
        Text(if (active) "LIVE" else "OFFLINE", style = sans(11, statusColor, FontWeight.SemiBold))
    }
}

@Composable
private fun TrustTile(icon: ImageVector, label: String, modifier: Modifier) {
    Column(
        modifier.padding(horizontal = 4.dp, vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Icon(icon, null, tint = Sr.GoldDeep, modifier = Modifier.size(22.dp))
        Spacer(Modifier.height(6.dp))
        Text(label, style = sans(11, Sr.Black, FontWeight.SemiBold), textAlign = TextAlign.Center, maxLines = 2)
    }
}

@Composable
private fun CollectionCard(title: String, subtitle: String, image: String, onClick: () -> Unit) {
    Box(
        Modifier
            .width(164.dp)
            .height(184.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(Sr.DarkGradient)
            .clickable(onClick = onClick),
    ) {
        if (image.isNotBlank()) RemoteImage(image, Modifier.fillMaxSize())
        else Icon(Icons.Filled.WorkspacePremium, null, tint = Sr.Gold.copy(alpha = 0.35f),
            modifier = Modifier.align(Alignment.TopStart).padding(20.dp).size(64.dp))
        Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Transparent, Color(0xE6080706)))))
        Column(Modifier.align(Alignment.BottomStart).padding(14.dp)) {
            Text(subtitle.uppercase(), style = sans(10, Sr.Gold, FontWeight.Bold), maxLines = 1)
            Text(title, style = sans(17, Color.White, FontWeight.SemiBold), maxLines = 2)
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
        Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(Sr.Surface).padding(14.dp),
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

@OptIn(ExperimentalFoundationApi::class, ExperimentalMaterial3Api::class)
@Composable
fun RatesScreen() {
    val rates = rememberLiveRates()
    var showContacts by remember { mutableStateOf(false) }
    var booking by remember { mutableStateOf<Pair<RateRow, String>?>(null) }
    val data = rates.data
    val marble = !Appearance.dark
    val panel = if (marble) Color.White.copy(alpha = 0.78f) else Sr.Surface
    Box(Modifier.fillMaxSize().background(Sr.Surface)) {
    if (marble) {
        Image(
            painterResource(R.drawable.rates_marble_bg),
            contentDescription = null,
            contentScale = ContentScale.Crop,
            modifier = Modifier.matchParentSize(),
        )
    }
    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 10.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Live Rates", style = serif(26, Sr.Black, FontWeight.SemiBold), modifier = Modifier.weight(1f))
                LiveDot(rates.data != null && rates.error.isBlank())
                IconButton(onClick = { showContacts = true }, modifier = Modifier.size(40.dp)) {
                    Icon(Icons.Filled.Call, UiLanguage.text("Booking & Help"), tint = Sr.GoldDeep, modifier = Modifier.size(20.dp))
                }
            }
            Text("Updated ${data?.rate_updated.orEmpty().substringAfterLast(" ").ifBlank { "-" }}", style = sans(10, RateMuted), maxLines = 1)
            Spacer(Modifier.height(8.dp))
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(6.dp)).background(panel).border(1.dp, RateGridLine, RoundedCornerShape(6.dp)).padding(horizontal = 6.dp, vertical = 7.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                MarketTile("USD / INR", data?.market_summary?.usd_inr.orEmpty(), Modifier.weight(1f))
                Box(Modifier.width(1.dp).height(28.dp).background(RateGridLine))
                MarketTile("GOLD · USD", data?.market_summary?.gold_usd.orEmpty(), Modifier.weight(1f))
                Box(Modifier.width(1.dp).height(28.dp).background(RateGridLine))
                MarketTile("SILVER · USD", data?.market_summary?.silver_usd.orEmpty(), Modifier.weight(1f))
            }
        }
        RateMarquee(data?.marquee_top.orEmpty())
        Spacer(Modifier.height(8.dp))
        BoxWithConstraints(Modifier.weight(1f).fillMaxWidth().padding(horizontal = 10.dp)) {
            // Cap row height for a small catalogue; compress only when all rates need the space.
            val rows = data?.rows.orEmpty()
            val tableHeight = minOf(maxHeight, 40.dp + 80.dp * rows.size.coerceAtLeast(1))
            Column(Modifier.fillMaxWidth().height(tableHeight).clip(RoundedCornerShape(6.dp)).border(1.dp, RateGridLine, RoundedCornerShape(6.dp))) {
            Row(Modifier.fillMaxWidth().background(Sr.Night).rateTableLines().padding(vertical = 9.dp)) {
                Text("PRODUCT / UNIT", style = sans(10, Sr.Gold, FontWeight.SemiBold), modifier = Modifier.weight(0.46f).padding(start = 9.dp))
                Text("BUY", style = sans(11, Sr.Gold, FontWeight.SemiBold), textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
                Text("SELL", style = sans(11, Sr.Gold, FontWeight.SemiBold), textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
            }
            if (data == null) {
                if (rates.error.isNotBlank()) ErrorBox(rates.error, Modifier.padding(12.dp)) else Loading()
            }
            if (data != null && rows.isEmpty()) {
                Box(Modifier.fillMaxWidth().weight(1f), contentAlignment = Alignment.Center) {
                    Text("No rates available right now", style = sans(12, RateMuted))
                }
            }
            rows.forEachIndexed { index, row ->
                val rowColor = when {
                    !marble -> if (index % 2 == 0) Sr.Surface else Sr.Cream
                    index % 2 == 0 -> Color.White.copy(alpha = 0.82f)
                    else -> Color(0xFFFBF6EC).copy(alpha = 0.74f)
                }
                CompactRateRow(row, rates, Modifier.weight(1f).background(rowColor)) { side ->
                    Auth.require("Login or create a free account to book ${row.label}.") { booking = row to side }
                }
            }
        }
        }
        Column(Modifier.fillMaxWidth().padding(horizontal = 10.dp).padding(top = 8.dp)
            .clip(RoundedCornerShape(6.dp)).background(panel).border(1.dp, RateGridLine, RoundedCornerShape(6.dp))) {
            Row(Modifier.fillMaxWidth().background(if (marble) Color(0xFFFBF6EC).copy(alpha = 0.85f) else Sr.Cream).rateTableLines().padding(vertical = 5.dp)) {
                Text("FUTURES", style = sans(10, Sr.Text, FontWeight.SemiBold), modifier = Modifier.weight(0.46f).padding(start = 8.dp))
                Text("BUY", style = sans(10, Sr.Text, FontWeight.SemiBold), textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
                Text("SELL", style = sans(10, Sr.Text, FontWeight.SemiBold), textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
            }
            val futures = data?.market_base_rates
            FutureRateRow("Gold Future", "10 GM", futures?.gold_buy.orEmpty(), futures?.gold_sell.orEmpty())
            FutureRateRow("Silver Future", "1 KG", futures?.silver_buy.orEmpty(), futures?.silver_sell.orEmpty())
        }
        if (!data?.marquee_bottom.isNullOrBlank()) {
            Spacer(Modifier.height(6.dp))
            RateMarquee(data?.marquee_bottom.orEmpty())
        }
        Text(data?.booking_notice?.takeIf { it.isNotBlank() } ?: "Tap a Buy / Sell rate to book. Desk confirmation required.",
            style = sans(9, RateMuted), textAlign = TextAlign.Center,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 10.dp, vertical = 7.dp))
    }
    }
    booking?.let { (row, side) -> BookingSheet(row, side, rates) { booking = null } }
    if (showContacts) {
        androidx.compose.material3.ModalBottomSheet(onDismissRequest = { showContacts = false }, containerColor = Sr.Surface) {
            Column(Modifier.fillMaxWidth().padding(20.dp)) {
                Text("Booking & Help", style = sans(20, Sr.Black, FontWeight.SemiBold))
                Spacer(Modifier.height(16.dp))
                TradingContacts(data?.booking_phone_numbers.orEmpty(), data?.help_phone_numbers.orEmpty())
                Spacer(Modifier.height(20.dp))
            }
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun RateMarquee(text: String) {
    if (text.isBlank()) return
    Box(Modifier.fillMaxWidth().background(Sr.Night).heightIn(min = 40.dp).padding(horizontal = 16.dp, vertical = 9.dp), contentAlignment = Alignment.CenterStart) {
        Text(text, style = sans(14, Color(0xFFE9CC91), FontWeight.SemiBold), maxLines = 1,
            modifier = Modifier.basicMarquee(iterations = Int.MAX_VALUE, velocity = 24.dp))
    }
}

private val RateGridLine get() = if (Appearance.dark) Color(0xFF383838) else Color(0xFFD9C79F)
private val RateMuted get() = Sr.Text

/** Shared boundaries keep the header and every rate cell in the same grid. */
private fun Modifier.rateTableLines(): Modifier = drawBehind {
    val stroke = 1.dp.toPx()
    drawLine(RateGridLine, Offset(0f, size.height), Offset(size.width, size.height), stroke)
    listOf(0.46f, 0.73f).forEach { fraction ->
        val x = size.width * fraction
        drawLine(RateGridLine, Offset(x, 0f), Offset(x, size.height), stroke)
    }
}

@Composable
private fun FutureRateRow(label: String, unit: String, buy: String, sell: String) {
    Row(Modifier.fillMaxWidth().rateTableLines().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(0.46f).padding(horizontal = 8.dp)) {
            Text(label, style = sans(11, Sr.Black, FontWeight.SemiBold), maxLines = 1)
            Text(unit, style = sans(9, Sr.Text), maxLines = 1)
        }
        Text(ratePrice(buy), style = sans(13, Sr.Black, FontWeight.SemiBold), maxLines = 1, textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
        Text(ratePrice(sell), style = sans(13, Sr.Black, FontWeight.SemiBold), maxLines = 1, textAlign = TextAlign.Center, modifier = Modifier.weight(0.27f))
    }
}

@Composable
fun TradingContacts(booking: List<String>, help: List<String>) {
    val context = LocalContext.current
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        listOf("Booking" to booking, "Help" to help).forEach { (label, numbers) ->
            if (numbers.isNotEmpty()) {
                Text(label, style = sans(12, Sr.Text, FontWeight.Medium))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    numbers.forEach { number ->
                        Row(Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).clickable { Links.dial(context, number) }.padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Filled.Call, null, tint = Sr.GoldDeep, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text(number, style = sans(14, Sr.Black, FontWeight.SemiBold), maxLines = 1)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun MarketTile(label: String, value: String, modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(label, style = sans(9, RateMuted, FontWeight.Medium), maxLines = 1)
        Spacer(Modifier.height(3.dp))
        Text(value.replace(",", "").ifBlank { "-" }, style = sans(16, Sr.GoldDeep, FontWeight.SemiBold), maxLines = 1)
    }
}

@Composable
private fun CompactRateRow(row: RateRow, rates: RatesState, modifier: Modifier, onBook: (String) -> Unit) {
    Row(modifier.fillMaxWidth().rateTableLines(), verticalAlignment = Alignment.CenterVertically) {
        BoxWithConstraints(Modifier.weight(0.46f).padding(horizontal = 8.dp)) {
            val compact = maxHeight < 48.dp
            Column {
                Text(row.label, style = sans(if (compact) 10 else 12, Sr.Black, FontWeight.SemiBold).copy(lineHeight = if (compact) 12.sp else 16.sp), maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(row.unit, style = sans(if (compact) 8 else 10, RateMuted).copy(lineHeight = if (compact) 10.sp else 14.sp), maxLines = 1)
            }
        }
        listOf("buy" to row.buy, "sell" to row.sell).forEach { (side, value) ->
            val move = rates.moves["${row.key}:$side"]
            val bookingOpen = rates.data?.let { if (side == "buy") it.buy_booking_open else it.sell_booking_open } ?: false
            BoxWithConstraints(
                Modifier.weight(0.27f).fillMaxSize()
                    .semantics { contentDescription = "${side.replaceFirstChar { it.uppercase() }} ${row.label}, ${value.ifBlank { "unavailable" }}" }
                    .clickable(enabled = bookingOpen, role = Role.Button, onClickLabel = "Book ${row.label}") { onBook(side) },
                contentAlignment = Alignment.Center,
            ) {
                val compact = maxHeight < 48.dp || maxWidth < 90.dp
                val movementColor = when (move) { 1 -> Color(0xFF15803D); -1 -> Color(0xFFB91C1C); else -> Color.Transparent }
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(value.replace(",", "").ifBlank { "-" }, style = sans(if (compact) 14 else 17, if (move == null || move == 0) Sr.Black else Color.White, FontWeight.SemiBold).copy(lineHeight = if (compact) 18.sp else 24.sp),
                        maxLines = 1, modifier = Modifier.clip(RoundedCornerShape(3.dp)).background(movementColor).padding(horizontal = 4.dp, vertical = if (compact) 1.dp else 2.dp))
                    Text(if (!bookingOpen) "CLOSED" else when (move) { 1 -> "▲ UP"; -1 -> "▼ DOWN"; else -> "—" },
                        style = sans(if (compact) 8 else 9, when (move) { 1 -> Color(0xFF15803D); -1 -> Color(0xFFB91C1C); else -> RateMuted }, FontWeight.Medium).copy(lineHeight = if (compact) 10.sp else 12.sp), maxLines = 1)
                }
            }
        }
    }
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

    ModalBottomSheet(onDismissRequest = onClose, sheetState = sheet, containerColor = Sr.Surface) {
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
                        Text(if (liveRate.isBlank()) "Closed" else ratePrice(liveRate), style = sans(28, Sr.Black, FontWeight.SemiBold))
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
                    Text(if (estimate > 0) rupees("%.2f".format(estimate)).replace(",", "") else "-", style = sans(16, Sr.Black, FontWeight.Bold))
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
                        Modifier.fillMaxWidth().background(Sr.Night).padding(12.dp),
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
                        SummaryLine("Rate", "${ratePrice(q.rate)} / ${q.unit}")
                        SummaryLine("Total", rupees(q.amount).replace(",", ""), bold = true)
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
