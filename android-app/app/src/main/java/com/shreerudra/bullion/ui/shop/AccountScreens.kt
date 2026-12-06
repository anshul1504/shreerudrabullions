package com.shreerudra.bullion.ui.shop

import android.net.Uri

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.filled.Logout
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Call
import androidx.compose.material.icons.filled.DeleteForever
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Policy
import androidx.compose.material.icons.filled.Receipt
import androidx.compose.material.icons.filled.ShowChart
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.outlined.SupportAgent
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.text.HtmlCompat
import androidx.navigation.NavHostController
import com.shreerudra.bullion.BuildConfig
import com.shreerudra.bullion.R
import com.shreerudra.bullion.data.AboutInfo
import com.shreerudra.bullion.data.Address
import com.shreerudra.bullion.data.ApiClient
import com.shreerudra.bullion.data.Booking
import com.shreerudra.bullion.data.ChatLink
import com.shreerudra.bullion.data.ChatRequest
import com.shreerudra.bullion.data.ContactInfo
import com.shreerudra.bullion.data.ContactRequest
import com.shreerudra.bullion.data.DeleteAccountRequest
import com.shreerudra.bullion.data.Order
import com.shreerudra.bullion.data.ProductItem
import com.shreerudra.bullion.data.SessionStore
import kotlinx.coroutines.launch

private val siteUrl: String get() = BuildConfig.API_BASE_URL.substringBefore("api/")

@Composable
fun AccountScreen(nav: NavHostController) {
    val context = LocalContext.current
    var confirmLogout by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Column(
            Modifier.fillMaxWidth().background(Sr.DarkGradient).padding(22.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Image(painterResource(R.drawable.app_logo), null, modifier = Modifier.size(58.dp).clip(CircleShape))
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    if (Auth.loggedIn) {
                        Text("Hello, ${Auth.userName}", style = serif(22, Color.White))
                        Text("+91 ${SessionStore.mobile}", style = sans(13, Color.White.copy(alpha = 0.7f)))
                    } else {
                        Text("Welcome", style = serif(24, Color.White))
                        Text("Login to book, order and track.", style = sans(13, Color.White.copy(alpha = 0.7f)))
                    }
                }
            }
            if (!Auth.loggedIn) {
                Spacer(Modifier.height(16.dp))
                GoldButton("Login / Create Account", Modifier.fillMaxWidth()) {
                    Auth.require("Login or create a free account.") {}
                }
            }
        }
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            PreferencesMenu()
            MenuGroup {
                MenuRow(Icons.Filled.ShoppingBag, "My Orders") { Auth.require("Login to see your orders.") { nav.navigate("orders") } }
                MenuRow(Icons.Filled.ShowChart, "Rate Bookings") { Auth.require("Login to see your bookings.") { nav.navigate("bookings") } }
                MenuRow(Icons.Filled.LocationOn, "Saved Addresses", last = true) { Auth.require("Login to manage addresses.") { nav.navigate("addresses") } }
            }
            MenuGroup {
                MenuRow(Icons.Outlined.SupportAgent, "Chat With Us") { nav.navigate("chat") }
                MenuRow(Icons.Filled.Call, "Contact & Support") { nav.navigate("contact") }
                MenuRow(Icons.Filled.Info, "About Us") { nav.navigate("about") }
                MenuRow(Icons.Filled.Policy, "Privacy Policy", last = true) { Links.open(context, "${siteUrl}privacy-policy/") }
            }
            if (Auth.loggedIn) {
                MenuGroup {
                    MenuRow(Icons.AutoMirrored.Filled.Logout, "Logout") { confirmLogout = true }
                }
                Text(
                    "Delete Account",
                    style = sans(12, Sr.Sell),
                    modifier = Modifier.align(Alignment.CenterHorizontally)
                        .clickable { nav.navigate("deleteAccount") }
                        .padding(horizontal = 16.dp, vertical = 10.dp),
                )
            }
            Text("Version ${BuildConfig.VERSION_NAME} · Developed by The Webfix", style = sans(11), modifier = Modifier.align(Alignment.CenterHorizontally))
        }
    }
    if (confirmLogout) {
        AlertDialog(
            onDismissRequest = { confirmLogout = false },
            title = { Text("Logout?", style = serif(22)) },
            text = { Text("You can keep browsing rates and products as a guest.", style = sans(14)) },
            confirmButton = { TextButton(onClick = { Auth.logout(); confirmLogout = false }) { Text("Logout", color = Sr.Sell) } },
            dismissButton = { TextButton(onClick = { confirmLogout = false }) { Text("Cancel", color = Sr.Black) } },
        )
    }
}

@Composable
private fun MenuGroup(content: @Composable () -> Unit) {
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(Sr.Surface)) { content() }
}

@Composable
private fun MenuRow(icon: ImageVector, label: String, color: Color = Sr.Black, last: Boolean = false, onClick: () -> Unit) {
    Column {
        Row(
            Modifier.fillMaxWidth().clickable(onClick = onClick).padding(horizontal = 16.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconCircle(icon, size = 38, dark = false)
            Spacer(Modifier.width(12.dp))
            Text(label, style = sans(14, color, FontWeight.Medium), modifier = Modifier.weight(1f))
            Icon(Icons.AutoMirrored.Filled.KeyboardArrowRight, null, tint = Sr.Text)
        }
        if (!last) Box(Modifier.fillMaxWidth().padding(start = 66.dp).height(1.dp).background(Sr.Line))
    }
}

@Composable
private fun <T> LoadList(
    title: String,
    nav: NavHostController,
    load: suspend () -> List<T>,
    empty: @Composable () -> Unit,
    row: @Composable (T, reload: () -> Unit) -> Unit,
) {
    var items by remember { mutableStateOf<List<T>?>(null) }
    var error by remember { mutableStateOf("") }
    var version by remember { mutableStateOf(0) }
    LaunchedEffect(version) {
        error = ""
        runCatching { load() }
            .onSuccess { items = it; error = "" }
            .onFailure { error = it.friendly() }
    }
    Column(Modifier.fillMaxSize()) {
        TopBar(title, onBack = { nav.popBackStack() })
        val list = items
        when {
            error.isNotBlank() -> Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                ErrorBox(error)
                LineButton("Try again", Modifier.fillMaxWidth()) { version++ }
            }
            list == null -> Loading()
            list.isEmpty() -> empty()
            else -> LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                items(list) { row(it) { version++ } }
            }
        }
    }
}

@Composable
fun OrdersScreen(nav: NavHostController) {
    LoadList<Order>(
        "My Orders", nav,
        load = { ApiClient.shop.orders(SessionStore.authorization).orders },
        empty = { EmptyState(Icons.Filled.ShoppingBag, "No orders yet", "Your jewellery and bullion orders will show here.", "Start Shopping") { nav.openTab("shop?q=&metal=") } },
    ) { o, _ ->
        Card(Modifier.clickable { nav.navigate("order/${o.id}") }) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(o.number, style = sans(18, Sr.Black, FontWeight.SemiBold))
                    Text("${o.item_count} item(s) · ${o.fulfilment_label}", style = sans(12))
                }
                StatusPill(o.status_label, o.status)
            }
            Spacer(Modifier.height(8.dp))
            Row {
                Text("Payment: ${o.payment_status_label}", style = sans(12), modifier = Modifier.weight(1f))
                Text(rupees(o.total), style = sans(15, Sr.Black, FontWeight.Bold))
            }
        }
    }
}

@Composable
fun BookingsScreen(nav: NavHostController) {
    val scope = rememberCoroutineScope()
    LoadList<Booking>(
        "Rate Bookings", nav,
        load = { ApiClient.shop.bookings(SessionStore.authorization).bookings },
        empty = { EmptyState(Icons.Filled.ShowChart, "No bookings yet", "Book gold or silver at the live rate.", "Go To Live Rates") { nav.openTab(Routes.RATES) } },
    ) { b, reload ->
        Card {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    b.side_label.uppercase(),
                    style = sans(11, Color.White, FontWeight.Bold),
                    modifier = Modifier.clip(RoundedCornerShape(50)).background(if (b.side == "buy") Sr.Buy else Sr.Sell).padding(horizontal = 10.dp, vertical = 3.dp),
                )
                Spacer(Modifier.width(8.dp))
                Text(b.rate_label, style = serif(17), modifier = Modifier.weight(1f))
                StatusPill(b.status_label, b.status)
            }
            Spacer(Modifier.height(10.dp))
            Row {
                Fig("Quantity", grams(b.quantity_grams), Modifier.weight(1f))
                Fig("Rate / ${b.unit}", ratePrice(b.rate), Modifier.weight(1f))
                Fig("Amount", rupees(b.amount).replace(",", ""), Modifier.weight(1f))
            }
            if (b.admin_note.isNotBlank()) Text(b.admin_note, style = sans(12, Sr.Black), modifier = Modifier.padding(top = 8.dp))
            if (b.status == "pending") {
                Text(
                    "Cancel booking",
                    style = sans(13, Sr.Sell, FontWeight.Bold),
                    modifier = Modifier.padding(top = 8.dp).clickable {
                        scope.launch { runCatching { ApiClient.shop.cancelBooking(SessionStore.authorization, b.id) }; reload() }
                    },
                )
            }
        }
    }
}

@Composable
private fun Fig(label: String, value: String, modifier: Modifier) {
    Column(modifier) {
        Text(label.uppercase(), style = sans(10, Sr.Text, FontWeight.Bold))
        Text(value, style = sans(14, Sr.Black, FontWeight.Bold))
    }
}

@Composable
fun AddressesScreen(nav: NavHostController) {
    val scope = rememberCoroutineScope()
    LoadList<Address>(
        "Saved Addresses", nav,
        load = { ApiClient.shop.addresses(SessionStore.authorization).addresses },
        empty = { EmptyState(Icons.Filled.LocationOn, "No saved addresses", "Addresses you use at checkout are saved here.") },
    ) { a, reload ->
        Card {
            Text(a.name, style = serif(17))
            Text(a.phone, style = sans(13, Sr.Black))
            Text(listOf(a.line1, a.line2, a.city, a.state, a.pincode).filter { it.isNotBlank() }.joinToString(", "), style = sans(13))
            Text(
                "Delete",
                style = sans(13, Sr.Sell, FontWeight.Bold),
                modifier = Modifier.padding(top = 8.dp).clickable {
                    scope.launch { runCatching { ApiClient.shop.deleteAddress(SessionStore.authorization, a.id) }; reload() }
                },
            )
        }
    }
}

// ---------------------------------------------------------------- About / contact

@Composable
fun AboutScreen(nav: NavHostController) {
    var about by remember { mutableStateOf<AboutInfo?>(null) }
    LaunchedEffect(Unit) { runCatching { ApiClient.shop.about(SessionStore.authHeader) }.onSuccess { about = it } }
    Column(Modifier.fillMaxSize()) {
        TopBar("About Us", onBack = { nav.popBackStack() })
        val a = about ?: run { Loading(); return@Column }
        Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            Box(Modifier.fillMaxWidth().height(220.dp).clip(RoundedCornerShape(16.dp))) {
                RemoteImage(a.who_image.ifBlank { a.header_background }, Modifier.fillMaxSize())
                Box(Modifier.fillMaxSize().background(androidx.compose.ui.graphics.Brush.verticalGradient(listOf(Color.Transparent, Color(0xE6080706)))))
                Column(Modifier.align(Alignment.BottomStart).padding(18.dp)) {
                    Eyebrow(a.who_subtitle.ifBlank { "Who we are" }, Sr.Gold)
                    Text(a.who_title.ifBlank { "Shree Rudra Bullion & Jewels" }, style = serif(24, Color.White))
                }
            }
            Text(html(a.who_description), style = sans(15))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                listOf("Live" to "Rates every 3s", "999" to "Pure gold & silver", "100%" to "Transparent").forEach { (big, small) ->
                    Column(Modifier.weight(1f).clip(RoundedCornerShape(16.dp)).background(Sr.Surface).padding(12.dp)) {
                        Text(big, style = sans(22, Sr.Black, FontWeight.SemiBold))
                        Text(small, style = sans(11))
                    }
                }
            }
            listOf(Triple(Icons.Filled.Lock, a.mission_title.ifBlank { "Our Mission" }, a.mission_text), Triple(Icons.Filled.Info, a.vision_title.ifBlank { "Our Vision" }, a.vision_text))
                .forEach { (icon, title, body) ->
                    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(Sr.DarkGradient).padding(20.dp)) {
                        IconCircle(icon, dark = false)
                        Spacer(Modifier.height(10.dp))
                        Text(title, style = serif(22, Color.White))
                        Spacer(Modifier.height(6.dp))
                        Text(html(body), style = sans(14, Color.White.copy(alpha = 0.8f)))
                    }
                }
        }
    }
}

private fun html(value: String) = HtmlCompat.fromHtml(value, HtmlCompat.FROM_HTML_MODE_COMPACT).toString().trim()

@Composable
fun ContactScreen(nav: NavHostController) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val toaster = LocalToaster.current
    var info by remember { mutableStateOf<ContactInfo?>(null) }
    var message by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var sending by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    LaunchedEffect(Unit) { runCatching { ApiClient.shop.contact(SessionStore.authHeader) }.onSuccess { info = it } }
    Column(Modifier.fillMaxSize()) {
        TopBar("Contact & Support", onBack = { nav.popBackStack() })
        Column(Modifier.verticalScroll(rememberScrollState()).imePadding().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            val phones = info?.footer_phone_numbers.orEmpty().ifEmpty { listOfNotNull(info?.phone?.takeIf { it.isNotBlank() }) }
            if (info?.booking_phone_numbers.orEmpty().isNotEmpty() || info?.help_phone_numbers.orEmpty().isNotEmpty()) {
                Card { TradingContacts(info?.booking_phone_numbers.orEmpty(), info?.help_phone_numbers.orEmpty()) }
            } else phones.forEach { phone ->
                Card(Modifier.clickable { Links.dial(context, phone) }) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconCircle(Icons.Filled.Call)
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text("Call the desk", style = sans(12))
                            Text(phone, style = sans(16, Sr.Black, FontWeight.Bold))
                        }
                    }
                }
            }
            phones.firstOrNull()?.let { phone ->
                GoldButton("Chat on WhatsApp", Modifier.fillMaxWidth()) { Links.whatsapp(context, phone, "Hello, I need help with Shree Rudra Bullion.") }
            }
            if (!info?.address.isNullOrBlank()) {
                Card {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        IconCircle(Icons.Filled.LocationOn)
                        Spacer(Modifier.width(12.dp))
                        Text(info?.address.orEmpty(), style = sans(14, Sr.Black))
                    }
                }
            }
            Card {
                Text("Send us a message", style = serif(19))
                Spacer(Modifier.height(10.dp))
                if (error.isNotBlank()) { ErrorBox(error); Spacer(Modifier.height(8.dp)) }
                SrField(email, { email = it }, "Email (optional)")
                Spacer(Modifier.height(8.dp))
                SrField(message, { message = it }, "How can we help?", singleLine = false)
                Spacer(Modifier.height(12.dp))
                GoldButton("Send", Modifier.fillMaxWidth(), loading = sending) {
                    if (message.isBlank()) { error = "Write your message."; return@GoldButton }
                    Auth.require("Login to send a message to the desk.") {
                        sending = true
                        scope.launch {
                            runCatching {
                                ApiClient.service.submitContact(
                                    SessionStore.authorization,
                                    ContactRequest(SessionStore.userName, email.ifBlank { "noreply@shreerudrabullion.com" }, SessionStore.mobile, message = message.trim()),
                                )
                            }.onSuccess {
                                message = ""; error = ""
                                toaster.show("Message sent. We will get back to you soon.")
                            }.onFailure { error = it.friendly("Could not send the message.") }
                            sending = false
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------- Chat

private data class ChatMessage(
    val fromUser: Boolean,
    val text: String,
    val links: List<ChatLink> = emptyList(),
    val products: List<ProductItem> = emptyList(),
)

@Composable
fun ChatScreen(nav: NavHostController) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val messages = remember {
        mutableStateListOf(ChatMessage(false, "Namaste! I am the Shree Rudra assistant. Ask me about today's rates, booking, orders, timings or products."))
    }
    var suggestions by remember { mutableStateOf(listOf("Gold rate today", "How to book?", "My order status", "Store timings")) }
    var input by remember { mutableStateOf("") }
    var typing by remember { mutableStateOf(false) }
    val listState = rememberLazyListState()

    LaunchedEffect(messages.size, typing) {
        if (messages.isNotEmpty()) listState.animateScrollToItem(messages.lastIndex + if (typing) 1 else 0)
    }

    fun send(text: String) {
        val clean = text.trim()
        if (clean.isBlank() || typing) return
        messages += ChatMessage(true, clean)
        input = ""
        typing = true
        scope.launch {
            runCatching { ApiClient.shop.chat(SessionStore.authHeader, ChatRequest(clean)) }
                .onSuccess {
                    messages += ChatMessage(false, it.reply, it.links, it.products)
                    if (it.suggestions.isNotEmpty()) suggestions = it.suggestions
                }
                .onFailure { messages += ChatMessage(false, it.friendly("I could not reach the desk right now. Please try again.")) }
            typing = false
        }
    }

    fun openLink(url: String) {
        when {
            url.startsWith("app://rates") -> nav.openTab(Routes.RATES)
            url.startsWith("app://shop") -> nav.openTab("shop?q=${url.substringAfter("q=", "")}&metal=")
            url.startsWith("app://orders") -> Auth.require("Login to see your orders.") { nav.navigate("orders") }
            url.startsWith("app://bookings") -> Auth.require("Login to see your bookings.") { nav.navigate("bookings") }
            url.startsWith("app://contact") -> nav.navigate("contact")
            url.startsWith("app://product/") -> nav.navigate("product/${url.removePrefix("app://product/")}")
            url.startsWith("/bullion-rates") -> nav.openTab(Routes.RATES)
            url.startsWith("/account/#bookings") -> Auth.require("Login to see your bookings.") { nav.navigate("bookings") }
            url.startsWith("/account") -> nav.openTab(Routes.ACCOUNT)
            url.startsWith("/category") || url.startsWith("/shop") -> {
                val query = Uri.parse(url).getQueryParameter("q").orEmpty()
                nav.openTab("shop?q=${Uri.encode(query)}&metal=")
            }
            url.startsWith("/product/") -> nav.navigate("product/${url.removePrefix("/product/").trimEnd('/')}")
            url.startsWith("/orders/") -> url.removePrefix("/orders/").trimEnd('/').toIntOrNull()?.let { id ->
                Auth.require("Login to see your order.") { nav.navigate("order/$id?placed=false") }
            }
            url.startsWith("/cart") -> nav.openTab(Routes.CART)
            url.startsWith("/contact") -> nav.navigate("contact")
            url.startsWith("/") -> Links.open(context, siteUrl + url.removePrefix("/"))
            else -> Links.open(context, url)
        }
    }

    Column(Modifier.fillMaxSize().imePadding()) {
        TopBar("Chat With Us", onBack = { nav.popBackStack() })
        LazyColumn(
            Modifier.weight(1f),
            state = listState,
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            items(messages) { m ->
                Column(Modifier.fillMaxWidth(), horizontalAlignment = if (m.fromUser) Alignment.End else Alignment.Start) {
                    Text(
                        m.text,
                        style = sans(14, if (m.fromUser) Color.White else Sr.Black),
                        modifier = Modifier
                            .widthIn(max = 300.dp)
                            .clip(RoundedCornerShape(18.dp))
                            .background(if (m.fromUser) Sr.Night else Sr.Surface)
                            .padding(horizontal = 14.dp, vertical = 10.dp),
                    )
                    m.products.forEach { p ->
                        Row(
                            Modifier.padding(top = 6.dp).widthIn(max = 300.dp).clip(RoundedCornerShape(14.dp)).background(Sr.Surface)
                                .clickable { nav.navigate("product/${p.slug}") }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RemoteImage(p.image, Modifier.size(44.dp).clip(RoundedCornerShape(10.dp)))
                            Spacer(Modifier.width(10.dp))
                            Column(Modifier.weight(1f)) {
                                Text(p.title, style = sans(13, Sr.Black, FontWeight.Bold), maxLines = 1)
                                Text(rupees(p.price), style = sans(12, Sr.GoldDeep, FontWeight.Bold))
                            }
                        }
                    }
                    m.links.forEach { link ->
                        Text(
                            link.label,
                            style = sans(13, Sr.GoldDeep, FontWeight.Bold),
                            modifier = Modifier.padding(top = 6.dp).clip(RoundedCornerShape(50)).background(Sr.GoldSoft)
                                .clickable { openLink(link.url) }.padding(horizontal = 14.dp, vertical = 7.dp),
                        )
                    }
                }
            }
            if (typing) item { Text("Typing...", style = sans(13)) }
        }
        LazyRow(contentPadding = PaddingValues(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            items(suggestions) { s -> Chip(s, false) { send(s) } }
        }
        Row(
            Modifier.fillMaxWidth().background(Sr.Surface).padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(Modifier.weight(1f).clip(RoundedCornerShape(50)).background(Sr.Cream).padding(horizontal = 16.dp, vertical = 12.dp)) {
                if (input.isEmpty()) Text("Type your question...", style = sans(14))
                BasicTextField(input, { input = it.take(500) }, textStyle = sans(15, Sr.Black), singleLine = true, modifier = Modifier.fillMaxWidth())
            }
            Spacer(Modifier.width(8.dp))
            Box(
                Modifier.size(46.dp).clip(CircleShape).background(Sr.GoldGradient).clickable { send(input) },
                contentAlignment = Alignment.Center,
            ) { Icon(Icons.AutoMirrored.Filled.Send, "Send", tint = Color.White) }
        }
    }
}

// ---------------------------------------------------------------- Delete account

@Composable
fun DeleteAccountScreen(nav: NavHostController) {
    val scope = rememberCoroutineScope()
    var password by remember { mutableStateOf("") }
    var error by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxSize()) {
        TopBar("Delete Account", onBack = { nav.popBackStack() })
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Card {
                Text("This permanently deletes your account.", style = serif(19))
                Spacer(Modifier.height(6.dp))
                Text("Your login and saved details are removed. Enter your password to confirm.", style = sans(14))
            }
            if (error.isNotBlank()) ErrorBox(error)
            SrField(password, { password = it }, "Current password", password = true)
            LineButton("Delete My Account", Modifier.fillMaxWidth(), color = Sr.Sell) {
                if (password.isBlank()) { error = "Enter your password."; return@LineButton }
                loading = true
                scope.launch {
                    runCatching { ApiClient.service.deleteAccount(SessionStore.authorization, DeleteAccountRequest(password)) }
                        .onSuccess {
                            Auth.logout()
                            nav.openTab(Routes.HOME)
                        }
                        .onFailure { error = it.friendly("Could not delete the account.") }
                    loading = false
                }
            }
        }
    }
}
