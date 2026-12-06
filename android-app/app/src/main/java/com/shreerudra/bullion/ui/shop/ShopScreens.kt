package com.shreerudra.bullion.ui.shop

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.AddShoppingCart
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.LocalShipping
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.Storefront
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material3.Icon
import androidx.compose.material3.TextButton
import androidx.compose.material3.IconButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.core.text.HtmlCompat
import androidx.navigation.NavHostController
import com.shreerudra.bullion.data.Address
import com.shreerudra.bullion.data.AddressInput
import com.shreerudra.bullion.data.RazorpayPayments
import com.shreerudra.bullion.data.ApiClient
import com.shreerudra.bullion.data.CartRequest
import com.shreerudra.bullion.data.CartStore
import com.shreerudra.bullion.data.Order
import com.shreerudra.bullion.data.OrderRequest
import com.shreerudra.bullion.data.PricedCart
import com.shreerudra.bullion.data.ProductDetail
import com.shreerudra.bullion.data.ProductItem
import com.shreerudra.bullion.data.SessionStore
import kotlinx.coroutines.launch

object Links {
    fun dial(context: Context, phone: String) =
        runCatching { context.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:$phone"))) }

    fun open(context: Context, url: String) =
        runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }

    fun whatsapp(context: Context, phone: String, text: String) =
        open(context, "https://wa.me/${phone.filter(Char::isDigit).let { if (it.length == 10) "91$it" else it }}?text=${Uri.encode(text)}")
}

// ---------------------------------------------------------------- Product tile

@Composable
fun ProductTile(
    title: String,
    category: String,
    price: String,
    oldPrice: String,
    image: String,
    inStock: Boolean,
    modifier: Modifier = Modifier,
    badge: String = "",
    onAdd: (() -> Unit)? = null,
    onClick: () -> Unit,
) {
    val toaster = LocalToaster.current
    val scope = rememberCoroutineScope()
    Column(
        modifier
            .clip(RoundedCornerShape(16.dp))
            .border(1.dp, Sr.Line, RoundedCornerShape(16.dp))
            .background(Sr.Surface)
            .clickable(onClick = onClick),
    ) {
        Box {
            RemoteImage(image, Modifier.fillMaxWidth().aspectRatio(1f))
            if (badge.isNotBlank()) {
                Text(
                    badge,
                    style = sans(11, Sr.Black, FontWeight.Bold),
                    modifier = Modifier.padding(10.dp).clip(RoundedCornerShape(50)).background(Sr.Surface).padding(horizontal = 10.dp, vertical = 3.dp),
                )
            }
            if (!inStock) {
                Text(
                    "Out of stock",
                    style = sans(11, Color.White, FontWeight.Bold),
                    modifier = Modifier.align(Alignment.TopEnd).padding(10.dp).clip(RoundedCornerShape(50)).background(Sr.Sell).padding(horizontal = 10.dp, vertical = 3.dp),
                )
            }
        }
        Column(Modifier.padding(12.dp)) {
            Text(category.uppercase(), style = sans(10, Sr.Text, FontWeight.Medium), maxLines = 1)
            Text(title, style = sans(14, Sr.Black, FontWeight.SemiBold), maxLines = 2, overflow = TextOverflow.Ellipsis, modifier = Modifier.heightIn(min = 42.dp))
            Spacer(Modifier.height(6.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(rupees(price), style = sans(16, Sr.Black, FontWeight.SemiBold))
                    if (oldPrice.isNotBlank()) {
                        Text(rupees(oldPrice), style = sans(11, Sr.Text).copy(textDecoration = TextDecoration.LineThrough))
                    }
                }
                if (onAdd != null && inStock) {
                    Box(
                        Modifier.size(40.dp).clip(RoundedCornerShape(12.dp)).background(Sr.Night).clickable {
                            onAdd()
                            scope.launch { toaster.show("$title added to cart") }
                        },
                        contentAlignment = Alignment.Center,
                    ) {
                        Icon(Icons.Filled.AddShoppingCart, "Add to cart", tint = Sr.Gold, modifier = Modifier.size(18.dp))
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------- Shop

private val sorts = listOf("new" to "Newest", "low" to "Price ↑", "high" to "Price ↓")

@Composable
fun ShopScreen(nav: NavHostController, initialQuery: String, initialMetal: String) {
    var all by remember { mutableStateOf<List<ProductItem>?>(null) }
    var error by remember { mutableStateOf("") }
    var query by remember(initialQuery) { mutableStateOf(initialQuery) }
    var metal by remember(initialMetal) { mutableStateOf(initialMetal) }
    var sort by remember { mutableStateOf("new") }
    var inStockOnly by remember { mutableStateOf(false) }

    var reload by remember { mutableStateOf(0) }
    LaunchedEffect(reload) {
        error = ""
        all = null
        runCatching { ApiClient.shop.products(SessionStore.authHeader) }
            .onSuccess { all = it.products }
            .onFailure { error = it.friendly("Products are unavailable right now.") }
    }

    val words = query.trim().lowercase().split(" ").filter { it.isNotBlank() }
    val shown = all.orEmpty()
        .filter { p -> metal.isBlank() || p.metal_type == metal }
        .filter { p -> !inStockOnly || p.is_in_stock }
        .filter { p ->
            val hay = "${p.title} ${p.category} ${p.subcategory} ${p.purity} ${p.metal_type}".lowercase()
            words.all { hay.contains(it) }
        }
        .let { list ->
            when (sort) {
                "low" -> list.sortedBy { it.price.toDoubleOrNull() ?: 0.0 }
                "high" -> list.sortedByDescending { it.price.toDoubleOrNull() ?: 0.0 }
                else -> list
            }
        }

    Column(Modifier.fillMaxSize()) {
        Column(Modifier.fillMaxWidth().background(Sr.Surface).padding(16.dp)) {
            Text("Shop", style = serif(28))
            Spacer(Modifier.height(10.dp))
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Sr.Cream).padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(Icons.Filled.Search, null, tint = Sr.GoldDeep)
                Spacer(Modifier.width(10.dp))
                Box(Modifier.weight(1f)) {
                    if (query.isEmpty()) Text("Search rings, chains, coins...", style = sans(14))
                    BasicTextField(query, { query = it }, singleLine = true, textStyle = sans(15, Sr.Black), modifier = Modifier.fillMaxWidth())
                }
                if (query.isNotEmpty()) {
                    IconButton(onClick = { query = "" }) { Icon(Icons.Filled.Close, "Clear search", tint = Sr.Text) }
                }
            }
            Spacer(Modifier.height(10.dp))
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Chip("All", metal.isBlank()) { metal = "" }
                Chip("Gold", metal == "gold") { metal = if (metal == "gold") "" else "gold" }
                Chip("Silver", metal == "silver") { metal = if (metal == "silver") "" else "silver" }
                Chip("Diamond", metal == "diamond") { metal = if (metal == "diamond") "" else "diamond" }
                Chip("In stock", inStockOnly) { inStockOnly = !inStockOnly }
            }
        }
        LazyVerticalGrid(
            GridCells.Fixed(2),
            contentPadding = PaddingValues(14.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            modifier = Modifier.fillMaxSize(),
        ) {
            item(span = { GridItemSpan(2) }) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("${shown.size} products", style = sans(13, Sr.Black, FontWeight.Bold), modifier = Modifier.weight(1f))
                    sorts.forEach { (key, label) ->
                        TextButton(onClick = { sort = key }, contentPadding = PaddingValues(horizontal = 6.dp)) {
                            Text(label, style = sans(12, if (sort == key) Sr.GoldDeep else Sr.Text, FontWeight.SemiBold))
                        }
                    }
                }
            }
            when {
                all == null && error.isBlank() -> item(span = { GridItemSpan(2) }) { Loading() }
                error.isNotBlank() -> item(span = { GridItemSpan(2) }) {
                    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        ErrorBox(error)
                        LineButton("Try again", Modifier.fillMaxWidth()) { reload++ }
                    }
                }
                shown.isEmpty() -> item(span = { GridItemSpan(2) }) {
                    EmptyState(Icons.Filled.Search, "No products found", "Try another search or remove a filter.", "Clear filters") {
                        query = ""; metal = ""; inStockOnly = false
                    }
                }
            }
            items(shown, key = { it.id }) { p ->
                ProductTile(
                    p.title, p.category, p.price, p.old_price, p.image, p.is_in_stock,
                    badge = p.purity, onAdd = { CartStore.add(p.slug) },
                ) { nav.navigate("product/${p.slug}") }
            }
        }
    }
}

// ---------------------------------------------------------------- Product

@Composable
fun ProductScreen(nav: NavHostController, slug: String) {
    val context = LocalContext.current
    val toaster = LocalToaster.current
    val scope = rememberCoroutineScope()
    var product by remember { mutableStateOf<ProductDetail?>(null) }
    var error by remember { mutableStateOf("") }
    var qty by remember { mutableIntStateOf(1) }
    var reload by remember { mutableIntStateOf(0) }
    var supportPhone by remember { mutableStateOf("") }
    var showImage by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        runCatching { ApiClient.shop.contact(SessionStore.authHeader) }.onSuccess { supportPhone = it.phone }
    }
    LaunchedEffect(slug, reload) {
        error = ""
        product = null
        qty = 1
        runCatching { ApiClient.shop.product(SessionStore.authHeader, slug) }
            .onSuccess { product = it }
            .onFailure { error = it.friendly("This product is not available.") }
    }

    Column(Modifier.fillMaxSize().background(Sr.Surface)) {
        TopBar("Product details", onBack = { nav.popBackStack() }) {
            IconButton(onClick = { nav.openTab(Routes.CART) }) { Icon(Icons.Filled.ShoppingBag, "Cart", tint = Sr.Black) }
        }
        val p = product
        if (p == null) {
            if (error.isNotBlank()) Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                ErrorBox(error)
                LineButton("Try again", Modifier.fillMaxWidth()) { reload++ }
            } else Loading()
            return@Column
        }
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
            val images = p.images.ifEmpty { listOf("") }
            val pager = rememberPagerState { images.size }
            Box {
                HorizontalPager(pager) { page ->
                    RemoteImage(images[page], Modifier.fillMaxWidth().aspectRatio(1f).clickable { showImage = true }, contentScale = ContentScale.Fit)
                }
                if (images.size > 1) {
                    Row(Modifier.align(Alignment.BottomCenter).padding(12.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        images.indices.forEach { i ->
                            Box(Modifier.size(if (i == pager.currentPage) 18.dp else 7.dp, 7.dp).clip(CircleShape).background(if (i == pager.currentPage) Sr.Black else Color.White))
                        }
                    }
                }
            }
            if (showImage && images[pager.currentPage].isNotBlank()) {
                Dialog(onDismissRequest = { showImage = false }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
                    Box(Modifier.fillMaxSize().background(Sr.Night)) {
                        RemoteImage(images[pager.currentPage], Modifier.fillMaxSize(), contentScale = ContentScale.Fit)
                        IconButton(onClick = { showImage = false }, modifier = Modifier.align(Alignment.TopEnd).padding(12.dp).background(Sr.Surface, CircleShape)) {
                            Icon(Icons.Filled.Close, "Close enlarged image", tint = Sr.Black)
                        }
                    }
                }
            }
            Column(Modifier.padding(18.dp)) {
                Eyebrow(listOf(p.category, p.subcategory).filter { it.isNotBlank() }.joinToString(" · "))
                Spacer(Modifier.height(4.dp))
                Text(p.title, style = serif(26))
                Spacer(Modifier.height(10.dp))
                Row(verticalAlignment = Alignment.Bottom) {
                    Text(rupees(p.price), style = sans(28, Sr.Black, FontWeight.SemiBold))
                    if (p.old_price.isNotBlank()) {
                        Spacer(Modifier.width(10.dp))
                        Text(rupees(p.old_price), style = sans(14).copy(textDecoration = TextDecoration.LineThrough), modifier = Modifier.padding(bottom = 4.dp))
                    }
                }
                Text("GST and delivery charges are calculated at checkout.", style = sans(12))
                Spacer(Modifier.height(8.dp))
                Text(if (p.is_in_stock) "Available to order" else "Out of stock", style = sans(13, if (p.is_in_stock) Sr.Buy else Sr.Sell, FontWeight.Bold))
                Spacer(Modifier.height(16.dp))
                val specs = listOfNotNull(
                    "Metal" to p.metal_type.replaceFirstChar { it.uppercase() },
                    p.purity.takeIf { it.isNotBlank() }?.let { "Purity" to it },
                    (p.weight_grams.takeIf { it.isNotBlank() }
                        ?: p.weight.toBigDecimalOrNull()?.multiply(java.math.BigDecimal("1000"))?.stripTrailingZeros()?.toPlainString())
                        ?.let { "Weight" to "${it.toBigDecimalOrNull()?.stripTrailingZeros()?.toPlainString() ?: it} g" },
                    p.making_charges.takeIf { it.isNotBlank() }?.let { "Making" to rupees(it) },
                    p.hallmark.takeIf { it.isNotBlank() }?.let { "Certification" to it },
                )
                specs.chunked(2).forEach { pair ->
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.padding(bottom = 10.dp)) {
                        pair.forEach { (k, v) ->
                            Column(Modifier.weight(1f).clip(RoundedCornerShape(14.dp)).background(Sr.Cream).padding(12.dp)) {
                                Text(k.uppercase(), style = sans(10, Sr.Text, FontWeight.Bold))
                                Text(v, style = sans(14, Sr.Black, FontWeight.Bold))
                            }
                        }
                        if (pair.size == 1) Spacer(Modifier.weight(1f))
                    }
                }
                Spacer(Modifier.height(8.dp))
                InfoRow(Icons.Filled.Verified, "Review product specifications before ordering")
                InfoRow(Icons.Filled.LocalShipping, "Secure delivery or pickup from our store")
                val description = HtmlCompat.fromHtml(p.description, HtmlCompat.FROM_HTML_MODE_COMPACT).toString().trim()
                if (description.isNotBlank()) {
                    Spacer(Modifier.height(16.dp))
                    Text("Description", style = serif(20))
                    Spacer(Modifier.height(6.dp))
                    Text(description, style = sans(14))
                }
                if (p.shipping_details.isNotBlank()) {
                    Spacer(Modifier.height(16.dp))
                    Text("Delivery & collection", style = serif(20))
                    Spacer(Modifier.height(6.dp))
                    Text(HtmlCompat.fromHtml(p.shipping_details, HtmlCompat.FROM_HTML_MODE_COMPACT).toString().trim(), style = sans(14))
                }
                Spacer(Modifier.height(16.dp))
                if (supportPhone.isNotBlank()) Text(
                    "Questions? Ask on WhatsApp",
                    style = sans(14, Sr.GoldDeep, FontWeight.Bold),
                    modifier = Modifier.clickable { Links.whatsapp(context, supportPhone, "Hello, I am interested in ${p.title}") }.padding(vertical = 6.dp),
                )
            }
        }
        if (p.is_in_stock && p.max_quantity > 0) {
            Column(Modifier.fillMaxWidth().background(Sr.Surface).border(1.dp, Sr.Line).padding(horizontal = 16.dp, vertical = 10.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("Quantity", style = sans(12, Sr.Text), modifier = Modifier.weight(1f))
                    QtyStepper(qty, max = p.max_quantity.coerceAtMost(CartStore.MAX_QTY), onChange = { qty = it })
                }
                Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    DarkButton("Add to cart", Modifier.weight(1f), icon = Icons.Filled.AddShoppingCart) {
                        CartStore.add(p.slug, qty)
                        scope.launch { toaster.show("${p.title} added to cart") }
                    }
                    GoldButton("Buy now", Modifier.weight(1f)) {
                        Auth.require("Login to checkout securely.") {
                            CartStore.add(p.slug, qty)
                            nav.navigate("checkout")
                        }
                    }
                }
            }
        } else {
            Text("Contact our desk for availability and alternatives.", style = sans(13), modifier = Modifier.padding(16.dp))
        }
    }
}

@Composable
private fun InfoRow(icon: androidx.compose.ui.graphics.vector.ImageVector, text: String) {
    Row(Modifier.padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(icon, null, tint = Sr.GoldDeep, modifier = Modifier.size(18.dp))
        Spacer(Modifier.width(8.dp))
        Text(text, style = sans(13))
    }
}

@Composable
fun QtyStepper(value: Int, max: Int = CartStore.MAX_QTY, onChange: (Int) -> Unit) {
    Row(
        Modifier.clip(RoundedCornerShape(50)).border(1.dp, Sr.Line, RoundedCornerShape(50)),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        IconButton(onClick = { if (value > 1) onChange(value - 1) }, modifier = Modifier.size(38.dp)) { Icon(Icons.Filled.Remove, "Less", tint = Sr.Black) }
        Text("$value", style = sans(15, Sr.Black, FontWeight.Bold), modifier = Modifier.width(22.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
        IconButton(onClick = { if (value < max) onChange(value + 1) }, modifier = Modifier.size(38.dp)) { Icon(Icons.Filled.Add, "More", tint = Sr.Black) }
    }
}

// ---------------------------------------------------------------- Cart

@Composable
fun CartScreen(nav: NavHostController) {
    val cart by CartStore.items.collectAsState()
    var priced by remember { mutableStateOf<PricedCart?>(null) }
    var error by remember { mutableStateOf("") }
    var couponInput by remember { mutableStateOf(CartStore.coupon) }
    var refresh by remember { mutableIntStateOf(0) }
    var pricing by remember { mutableStateOf(false) }

    LaunchedEffect(cart, refresh) {
        if (cart.isEmpty()) { priced = null; error = ""; pricing = false; return@LaunchedEffect }
        pricing = true
        error = ""
        try {
            priced = ApiClient.shop.priceCart(CartRequest(cart, CartStore.coupon))
        } catch (cancelled: kotlinx.coroutines.CancellationException) {
            throw cancelled
        } catch (failure: Exception) {
            error = failure.friendly("Could not load your cart.")
        } finally { pricing = false }
    }

    Column(Modifier.fillMaxSize().background(Sr.Cream)) {
        Row(Modifier.fillMaxWidth().background(Sr.Surface).padding(horizontal = 18.dp, vertical = 14.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("My Cart", style = serif(26))
                Text("Review your selection", style = sans(12))
            }
            if (cart.isNotEmpty()) Text("${cart.sumOf { it.quantity }} items", style = sans(12, Sr.GoldDeep, FontWeight.SemiBold),
                modifier = Modifier.clip(RoundedCornerShape(50)).background(Sr.GoldSoft).padding(horizontal = 12.dp, vertical = 7.dp))
        }
        if (cart.isEmpty()) {
            Box(Modifier.weight(1f).fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
                    Box(Modifier.size(92.dp).clip(CircleShape).background(Sr.GoldSoft), contentAlignment = Alignment.Center) {
                        Icon(Icons.Filled.ShoppingBag, null, tint = Sr.GoldDeep, modifier = Modifier.size(36.dp))
                    }
                    Text("Your cart is empty", style = serif(26), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                    Text("Find something special in our collection.", style = sans(14), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                    GoldButton("Start Shopping", Modifier.fillMaxWidth()) { nav.openTab("shop?q=&metal=") }
                    TextButton(onClick = { nav.openTab(Routes.RATES) }) { Text("View Live Rates", style = sans(13, Sr.GoldDeep, FontWeight.SemiBold)) }
                }
            }
        } else {
            val p = priced
            Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
                if (error.isNotBlank()) {
                    ErrorBox(error)
                    LineButton("Try again", Modifier.fillMaxWidth()) { refresh++ }
                }
                if (p == null && pricing) Loading()
                p?.let {
                    p.problems.forEach { problem -> ErrorBox(problem) }
                    p.items.forEach { item ->
                        Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(16.dp)).background(Sr.Surface).border(1.dp, Sr.Line, RoundedCornerShape(16.dp)).padding(14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                            Row(verticalAlignment = Alignment.Top) {
                                RemoteImage(item.image, Modifier.size(82.dp).clip(RoundedCornerShape(12.dp)).clickable { nav.navigate("product/${item.slug}") })
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f).padding(top = 3.dp)) {
                                    Text(item.title, style = sans(15, Sr.Black, FontWeight.SemiBold), maxLines = 2, overflow = TextOverflow.Ellipsis)
                                    Spacer(Modifier.height(6.dp))
                                    Text(if (item.in_stock) "In stock" else "Out of stock", style = sans(11, if (item.in_stock) Sr.GoldDeep else Sr.Sell))
                                    Text(rupees(item.unit_price), style = sans(13), maxLines = 1)
                                }
                                IconButton(onClick = { CartStore.set(item.slug, 0) }, enabled = !pricing, modifier = Modifier.size(40.dp)) {
                                    Icon(Icons.Filled.Close, UiLanguage.text("Remove"), tint = Sr.Text, modifier = Modifier.size(19.dp))
                                }
                            }
                            Box(Modifier.fillMaxWidth().height(1.dp).background(Sr.Line))
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                val quantity = cart.firstOrNull { line -> line.product == item.slug }?.quantity ?: item.quantity
                                Row(Modifier.clip(RoundedCornerShape(10.dp)).border(1.dp, Sr.Line, RoundedCornerShape(10.dp)), verticalAlignment = Alignment.CenterVertically) {
                                    IconButton(onClick = { CartStore.set(item.slug, quantity - 1) }, enabled = !pricing && quantity > 1 && item.in_stock, modifier = Modifier.size(44.dp)) {
                                        Icon(Icons.Filled.Remove, UiLanguage.text("Less"), tint = if (quantity > 1) Sr.Black else Sr.Text, modifier = Modifier.size(18.dp))
                                    }
                                    Text("$quantity", style = sans(14, Sr.Black, FontWeight.SemiBold), modifier = Modifier.width(24.dp), textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                                    IconButton(onClick = { CartStore.set(item.slug, quantity + 1) }, enabled = !pricing && item.in_stock && quantity < minOf(item.available, CartStore.MAX_QTY), modifier = Modifier.size(44.dp)) {
                                        Icon(Icons.Filled.Add, UiLanguage.text("More"), tint = Sr.Black, modifier = Modifier.size(18.dp))
                                    }
                                }
                                Spacer(Modifier.weight(1f))
                                Text(rupees(item.line_total), style = sans(18, Sr.Black, FontWeight.SemiBold), maxLines = 1)
                            }
                        }
                    }
                    Card(padding = 14) {
                        Text("Have a coupon?", style = sans(14, Sr.Black, FontWeight.SemiBold))
                        Spacer(Modifier.height(10.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            SrField(couponInput, { couponInput = it.uppercase() }, "Coupon code", Modifier.weight(1f))
                            Spacer(Modifier.width(10.dp))
                            LineButton("Apply") { if (!pricing) { CartStore.coupon = couponInput; refresh++ } }
                        }
                        val msg = p.coupon_error.ifBlank { if (p.coupon.isNotBlank()) "Coupon ${p.coupon} applied." else "" }
                        if (msg.isNotBlank()) Text(msg, style = sans(12, if (p.coupon_error.isNotBlank()) Sr.Sell else Sr.GoldDeep), modifier = Modifier.padding(top = 8.dp))
                    }
                    PriceSummary(p)
                    if (p.order_note.isNotBlank()) Text(p.order_note, style = sans(12))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Filled.Verified, null, tint = Sr.GoldDeep, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(7.dp))
                        Text("Final prices verified at checkout", style = sans(11))
                    }
                    Spacer(Modifier.height(6.dp))
                }
            }
            if (p != null) {
                Column(Modifier.fillMaxWidth().background(Sr.Surface)) {
                    Box(Modifier.fillMaxWidth().height(1.dp).background(Sr.Line))
                    Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                        Column(Modifier.weight(1f)) {
                            Text(if (pricing) "Updating total..." else "Total", style = sans(11))
                            Text(rupees(p.total), style = sans(22, Sr.Black, FontWeight.SemiBold), maxLines = 1)
                        }
                        GoldButton("Checkout", Modifier.weight(1f), loading = pricing,
                            enabled = !pricing && error.isBlank() && p.shop_open && p.problems.isEmpty() && p.items.isNotEmpty() && p.items.all { it.in_stock }) {
                            Auth.require("Login or create a free account to place your order.") { nav.navigate("checkout") }
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun PriceSummary(p: PricedCart) {
    Card {
        Text("Order Summary", style = serif(18))
        Spacer(Modifier.height(10.dp))
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            SummaryLine("Subtotal", rupees(p.subtotal))
            if ((p.discount.toDoubleOrNull() ?: 0.0) > 0) SummaryLine("Discount (${p.coupon})", "- ${rupees(p.discount)}")
            SummaryLine("GST (${p.gst_percent.trimEnd('0').trimEnd('.')}%)", rupees(p.gst_amount))
            SummaryLine("Shipping", if ((p.shipping_fee.toDoubleOrNull() ?: 0.0) > 0) rupees(p.shipping_fee) else "Free")
            Box(Modifier.fillMaxWidth().height(1.dp).background(Sr.Line))
            SummaryLine("Total", rupees(p.total), bold = true)
        }
    }
}

// ---------------------------------------------------------------- Checkout

@Composable
fun CheckoutScreen(nav: NavHostController) {
    val context = LocalContext.current
    val cart by CartStore.items.collectAsState()
    val scope = rememberCoroutineScope()
    var fulfilment by remember { mutableStateOf<String?>(null) }
    var payment by remember { mutableStateOf<String?>(null) }
    var priced by remember { mutableStateOf<PricedCart?>(null) }
    var addresses by remember { mutableStateOf<List<Address>>(emptyList()) }
    var addressId by remember { mutableStateOf<Int?>(null) }
    var name by remember { mutableStateOf(SessionStore.userName) }
    var phone by remember { mutableStateOf(SessionStore.mobile) }
    var line1 by remember { mutableStateOf("") }
    var line2 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("") }
    var state by remember { mutableStateOf("Madhya Pradesh") }
    var pincode by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    var error by remember { mutableStateOf("") }
    var placing by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        if (!SessionStore.isLoggedIn) { nav.popBackStack(); return@LaunchedEffect }
        runCatching { ApiClient.shop.addresses(SessionStore.authorization) }.onSuccess {
            addresses = it.addresses
            addressId = it.addresses.firstOrNull()?.id
        }
    }
    LaunchedEffect(cart, fulfilment) {
        if (cart.isEmpty()) return@LaunchedEffect
        runCatching { ApiClient.shop.priceCart(CartRequest(cart, CartStore.coupon, fulfilment)) }
            .onSuccess {
                priced = it
                if (fulfilment == null) fulfilment = it.fulfilment
                val supportedMethods = it.payment_methods
                if (supportedMethods.none { method -> method.key == payment }) payment = supportedMethods.firstOrNull()?.key
                error = it.problems.firstOrNull() ?: if (!it.shop_open) it.closed_message else ""
            }
            .onFailure { error = it.friendly("Could not load checkout.") }
    }

    Column(Modifier.fillMaxSize()) {
        TopBar("Checkout", onBack = { nav.popBackStack() })
        val p = priced
        if (p == null) { if (error.isNotBlank()) ErrorBox(error, Modifier.padding(16.dp)) else Loading(); return@Column }
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            if (error.isNotBlank()) ErrorBox(error)
            Card {
                StepTitle(1, "Delivery method")
                p.fulfilment_options.forEach { o ->
                    Choice(o.label, if (o.key == "pickup") "Collect from our Jhabua store" else "Delivered to your address", fulfilment == o.key) { fulfilment = o.key }
                }
            }
            Card {
                val delivery = fulfilment == "delivery"
                StepTitle(2, if (delivery) "Delivery address" else "Pickup contact")
                if (delivery && addresses.isNotEmpty()) {
                    addresses.forEach { a ->
                        Choice("${a.name} · ${a.phone}", listOf(a.line1, a.line2, a.city, a.pincode).filter { it.isNotBlank() }.joinToString(", "), addressId == a.id) { addressId = a.id }
                    }
                    Choice("+ Add a new address", "", addressId == null) { addressId = null }
                }
                if (!delivery || addressId == null) {
                    Spacer(Modifier.height(6.dp))
                    SrField(name, { name = it }, "Full name")
                    Spacer(Modifier.height(8.dp))
                    SrField(phone, { phone = it.filter(Char::isDigit).take(10) }, "Mobile number", keyboard = KeyboardType.Phone)
                    if (delivery) {
                        Spacer(Modifier.height(8.dp))
                        SrField(line1, { line1 = it }, "House / street")
                        Spacer(Modifier.height(8.dp))
                        SrField(line2, { line2 = it }, "Area / landmark (optional)")
                        Spacer(Modifier.height(8.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            SrField(city, { city = it }, "City", Modifier.weight(1f))
                            SrField(pincode, { pincode = it.filter(Char::isDigit).take(6) }, "PIN code", Modifier.weight(1f), keyboard = KeyboardType.Number)
                        }
                        Spacer(Modifier.height(8.dp))
                        SrField(state, { state = it }, "State")
                    }
                }
            }
            Card {
                StepTitle(3, "Payment")
                if (p.payment_methods.isEmpty()) Text("No payment method is available. Please contact the desk.", style = sans(13))
                p.payment_methods.forEach { m ->
                    Choice(m.label, if (m.key == "online") "UPI, cards, netbanking" else "", payment == m.key) { payment = m.key }
                }
            }
            Card {
                StepTitle(4, "Note (optional)")
                SrField(note, { note = it.take(500) }, "Anything we should know?", singleLine = false)
            }
            Card {
                Text("Your items", style = serif(18))
                Spacer(Modifier.height(8.dp))
                p.items.filter { it.in_stock }.forEach { i ->
                    Row(Modifier.padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                        RemoteImage(i.image, Modifier.size(48.dp).clip(RoundedCornerShape(10.dp)))
                        Spacer(Modifier.width(10.dp))
                        Column(Modifier.weight(1f)) {
                            Text(i.title, style = sans(13, Sr.Black, FontWeight.Bold), maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text("Qty ${i.quantity}", style = sans(12))
                        }
                        Text(rupees(i.line_total), style = sans(13, Sr.Black, FontWeight.Bold))
                    }
                }
            }
            PriceSummary(p)
        }
        Row(Modifier.fillMaxWidth().background(Sr.Surface).padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Total", style = sans(12))
                Text(rupees(p.total), style = sans(22, Sr.Black, FontWeight.SemiBold))
            }
            GoldButton("Place Order", Modifier.width(190.dp), loading = placing, enabled = p.shop_open && payment != null) {
                val f = fulfilment ?: return@GoldButton
                val pay = payment ?: return@GoldButton
                val useSaved = f == "delivery" && addressId != null
                val request = OrderRequest(
                    items = cart,
                    coupon = CartStore.coupon,
                    fulfilment = f,
                    payment_method = pay,
                    address = if (useSaved) null else AddressInput(name, phone, line1, line2, city, state, pincode),
                    address_id = if (useSaved) addressId else null,
                    save_address = f == "delivery" && !useSaved,
                    note = note.trim(),
                )
                placing = true
                error = ""
                scope.launch {
                    runCatching { ApiClient.shop.placeOrder(SessionStore.authorization, request) }
                        .onSuccess {
                            CartStore.clear()
                            nav.navigate("order/${it.order.id}?placed=true") { popUpTo(Routes.CART) }
                            it.payment?.let { paymentDetails ->
                                runCatching { RazorpayPayments.open(context, it.order.id, paymentDetails) }
                                    .onFailure { failure -> RazorpayPayments.finish(context, it.order.id, failure.message ?: "Open this order to retry payment.") }
                            }
                        }
                        .onFailure { error = it.friendly("Could not place the order.") }
                    placing = false
                }
            }
        }
    }
}

@Composable
private fun StepTitle(number: Int, title: String) {
    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(bottom = 10.dp)) {
        Box(Modifier.size(28.dp).clip(CircleShape).background(Sr.Night), contentAlignment = Alignment.Center) {
            Text("$number", style = sans(13, Sr.Gold, FontWeight.Bold))
        }
        Spacer(Modifier.width(10.dp))
        Text(title, style = serif(19))
    }
}

@Composable
private fun Choice(title: String, subtitle: String, selected: Boolean, onClick: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp)
            .clip(RoundedCornerShape(14.dp))
            .background(if (selected) Sr.GoldSoft else Sr.Surface)
            .border(1.dp, if (selected) Sr.GoldDeep else Sr.Line, RoundedCornerShape(14.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 6.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(selected, onClick, colors = RadioButtonDefaults.colors(selectedColor = Sr.GoldDeep))
        Column {
            Text(title, style = sans(14, Sr.Black, FontWeight.Bold))
            if (subtitle.isNotBlank()) Text(subtitle, style = sans(12))
        }
    }
}

// ---------------------------------------------------------------- Order

private val deliverySteps = listOf("placed" to "Placed", "confirmed" to "Confirmed", "packed" to "Packed", "shipped" to "Shipped", "delivered" to "Delivered")
private val pickupSteps = listOf("placed" to "Placed", "confirmed" to "Confirmed", "packed" to "Packed", "ready" to "Ready", "delivered" to "Collected")

@Composable
fun OrderScreen(nav: NavHostController, id: Int, placed: Boolean) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val paymentOutcome by RazorpayPayments.outcome.collectAsState()
    var reload by remember { mutableIntStateOf(0) }
    var order by remember { mutableStateOf<Order?>(null) }
    var error by remember { mutableStateOf("") }
    LaunchedEffect(id, paymentOutcome, reload) {
        runCatching { ApiClient.shop.order(SessionStore.authorization, id) }
            .onSuccess { order = it }
            .onFailure { error = it.friendly("Could not load the order.") }
    }
    Column(Modifier.fillMaxSize()) {
        TopBar("Order Details", onBack = { if (!nav.popBackStack()) nav.openTab(Routes.HOME) })
        val o = order
        if (o == null) { if (error.isNotBlank()) ErrorBox(error, Modifier.padding(16.dp)) else Loading(); return@Column }
        Column(Modifier.verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
            if (placed) {
                Column(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(if (Appearance.dark) Color(0xFF163327) else Color(0xFFF1FAF5)).padding(20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    IconCircle(Icons.Filled.Verified, size = 60, dark = false)
                    Spacer(Modifier.height(10.dp))
                    Text("Thank you! Order placed.", style = serif(22))
                    Text("We will confirm it shortly.", style = sans(13))
                }
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Eyebrow("Order")
                    Text(o.number, style = sans(24, Sr.Black, FontWeight.SemiBold))
                }
                StatusPill(o.status_label, o.status)
            }
            if (o.status == "cancelled") {
                ErrorBox("This order was cancelled.")
            } else {
                val steps = if (o.fulfilment == "pickup") pickupSteps else deliverySteps
                val at = steps.indexOfFirst { it.first == o.status }
                Row(Modifier.fillMaxWidth()) {
                    steps.forEachIndexed { i, (_, label) ->
                        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                            Box(
                                Modifier.size(28.dp).clip(CircleShape).background(if (i <= at) Sr.Night else Sr.GoldSoft),
                                contentAlignment = Alignment.Center,
                            ) { Text(if (i <= at) "✓" else "${i + 1}", style = sans(12, if (i <= at) Sr.Gold else Sr.Text, FontWeight.Bold)) }
                            Text(label, style = sans(10, if (i == at) Sr.Black else Sr.Text, if (i == at) FontWeight.Bold else FontWeight.Normal))
                        }
                    }
                }
            }
            if (o.tracking_info.isNotBlank()) Text("Tracking: ${o.tracking_info}", style = sans(13, Sr.Black))
            if (o.admin_note.isNotBlank()) Text(o.admin_note, style = sans(13, Sr.Black))
            Card {
                Text("Items", style = serif(18))
                o.items.forEach { i ->
                    Row(Modifier.padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                        RemoteImage(i.image, Modifier.size(48.dp).clip(RoundedCornerShape(10.dp)))
                        Spacer(Modifier.width(10.dp))
                        Column(Modifier.weight(1f)) {
                            Text(i.title, style = sans(13, Sr.Black, FontWeight.Bold), maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text("${rupees(i.unit_price)} × ${i.quantity}", style = sans(12))
                        }
                        Text(rupees(i.line_total), style = sans(13, Sr.Black, FontWeight.Bold))
                    }
                }
                Spacer(Modifier.height(8.dp))
                SummaryLine("GST", rupees(o.gst_amount))
                SummaryLine("Shipping", if ((o.shipping_fee.toDoubleOrNull() ?: 0.0) > 0) rupees(o.shipping_fee) else "Free")
                if ((o.discount.toDoubleOrNull() ?: 0.0) > 0) SummaryLine("Discount", "- ${rupees(o.discount)}")
                SummaryLine("Total", rupees(o.total), bold = true)
            }
            Card {
                Text(o.fulfilment_label, style = serif(18))
                Text("${o.name} · ${o.phone}", style = sans(13, Sr.Black))
                if (o.address.isNotBlank()) Text(o.address, style = sans(13))
                Spacer(Modifier.height(8.dp))
                Text("Payment: ${o.payment_method_label} (${o.payment_status_label})", style = sans(13))
            }
            if (paymentOutcome?.orderId == id) {
                Text(paymentOutcome?.message.orEmpty(), style = sans(13), modifier = Modifier.padding(vertical = 6.dp))
            }
            if (o.needs_payment && o.payment != null && o.status != "cancelled") {
                GoldButton("Pay securely", Modifier.fillMaxWidth()) {
                    runCatching { RazorpayPayments.open(context, o.id, o.payment) }
                        .onFailure { error = it.message ?: "Payment screen is unavailable." }
                }
            }
            LineButton("Refresh status", Modifier.fillMaxWidth()) { reload++ }
            if (o.can_cancel) {
                LineButton("Cancel Order", Modifier.fillMaxWidth(), color = Sr.Sell) {
                    scope.launch {
                        runCatching { ApiClient.shop.cancelOrder(SessionStore.authorization, o.id) }
                            .onSuccess { order = it.order }
                            .onFailure { error = it.friendly("Could not cancel the order.") }
                    }
                }
            }
            if (error.isNotBlank()) ErrorBox(error)
        }
    }
}
