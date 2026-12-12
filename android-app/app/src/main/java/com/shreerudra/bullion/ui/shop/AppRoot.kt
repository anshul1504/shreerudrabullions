package com.shreerudra.bullion.ui.shop

import androidx.compose.animation.animateColorAsState
import com.shreerudra.bullion.data.UpdateGate
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.Surface
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.selection.selectable
import androidx.compose.ui.semantics.Role
import androidx.compose.foundation.border
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Outline
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.ShowChart
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.ShoppingBag
import androidx.compose.material.icons.filled.Storefront
import androidx.compose.material.icons.outlined.AccountCircle
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.ShoppingBag
import androidx.compose.material.icons.outlined.Storefront
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.navigation.NavHostController
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.shreerudra.bullion.R
import com.shreerudra.bullion.data.AppNotifier
import com.shreerudra.bullion.data.ApiClient
import com.shreerudra.bullion.data.CartStore
import com.shreerudra.bullion.data.LoginRequest
import com.shreerudra.bullion.data.LoginResponse
import com.shreerudra.bullion.data.SessionStore
import com.shreerudra.bullion.data.SignupRequest
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Signed-in state that screens observe, plus the "please login" popup. */
object Auth {
    var loggedIn by mutableStateOf(false)
        private set
    var userName by mutableStateOf("")
        private set
    internal var request by mutableStateOf<Pair<String, () -> Unit>?>(null)

    fun sync() {
        loggedIn = SessionStore.isLoggedIn
        userName = SessionStore.userName
    }

    /** Run [action] now if signed in, otherwise ask the user to log in first. */
    fun require(reason: String, action: () -> Unit) {
        if (SessionStore.isLoggedIn) action() else request = reason to action
    }

    fun signedIn(response: LoginResponse) {
        SessionStore.setSession(response)
        sync()
        com.shreerudra.bullion.data.DeviceRegistration.sync()
    }

    fun logout() {
        SessionStore.clear()
        sync()
        com.shreerudra.bullion.data.DeviceRegistration.sync()
    }
}

class Toaster(val host: SnackbarHostState) {
    suspend fun show(message: String) {
        host.currentSnackbarData?.dismiss()
        host.showSnackbar(message)
    }
}

val LocalToaster = staticCompositionLocalOf<Toaster> { error("No toaster") }

object Routes {
    const val HOME = "home"
    const val RATES = "rates"
    const val SHOP = "shop"
    const val CART = "cart"
    const val ACCOUNT = "account"
}

private data class Tab(val route: String, val label: String, val icon: ImageVector, val selectedIcon: ImageVector)

private val tabs = listOf(
    Tab(Routes.HOME, "Home", Icons.Outlined.Home, Icons.Filled.Home),
    Tab(Routes.SHOP, "Shop", Icons.Outlined.Storefront, Icons.Filled.Storefront),
    Tab(Routes.RATES, "Live Rates", Icons.Filled.ShowChart, Icons.Filled.ShowChart),
    Tab(Routes.CART, "Cart", Icons.Outlined.ShoppingBag, Icons.Filled.ShoppingBag),
    Tab(Routes.ACCOUNT, "Account", Icons.Outlined.AccountCircle, Icons.Filled.AccountCircle),
)

@Composable
fun ShopApp() {
    var showSplash by remember { mutableStateOf(true) }
    val updateRequired by UpdateGate.required.collectAsState()
    LaunchedEffect(Unit) {
        Auth.sync()
        delay(1300)
        showSplash = false
    }
    Box(Modifier.fillMaxSize().background(Sr.Cream)) {
        if (!showSplash) MainShell()
        AnimatedVisibility(showSplash, enter = fadeIn(), exit = fadeOut()) { Splash() }
        updateRequired?.let { UpdateRequiredScreen(it) }
    }
}

@Composable
private fun Splash() {
    Box(Modifier.fillMaxSize().background(Sr.Night), contentAlignment = Alignment.Center) {
        Image(
            painterResource(R.drawable.splash_om_bg),
            null,
            contentScale = ContentScale.Crop,
            alpha = 0.25f,
            modifier = Modifier.fillMaxSize(),
        )
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Image(
                painterResource(R.drawable.app_logo),
                "Shree Rudra Bullion",
                modifier = Modifier.size(150.dp).clip(CircleShape),
            )
            Spacer(Modifier.height(24.dp))
            Text("Shree Rudra", style = serif(34, Sr.Gold))
            Text("BULLION & JEWELS", style = sans(13, Color.White.copy(alpha = 0.8f), FontWeight.Bold))
        }
        Text(
            "Developed by The Webfix",
            style = sans(12, Color.White.copy(alpha = 0.5f)),
            modifier = Modifier.align(Alignment.BottomCenter).navigationBarsPadding().padding(bottom = 24.dp),
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MainShell() {
    val nav = rememberNavController()
    val snackbar = remember { SnackbarHostState() }
    val toaster = remember { Toaster(snackbar) }
    val backStack by nav.currentBackStackEntryAsState()
    val route = backStack?.destination?.route.orEmpty()
    val openRates by AppNotifier.openRates.collectAsState()
    LaunchedEffect(openRates) {
        if (openRates) {
            nav.openTab(Routes.RATES)
            AppNotifier.consumeRatesRequest()
        }
    }
    val notificationDestination by AppNotifier.openDestination.collectAsState()
    LaunchedEffect(notificationDestination) {
        notificationDestination?.let { destination ->
            nav.navigate(destination) { launchSingleTop = true }
            AppNotifier.consumeDestination()
        }
    }
    val showTabs = tabs.any { route.startsWith(it.route) } && !route.startsWith("shop/")

    CompositionLocalProvider(LocalToaster provides toaster) {
        Scaffold(
            containerColor = Sr.Cream,
            snackbarHost = { SnackbarHost(snackbar) },
            bottomBar = { if (showTabs) BottomTabs(nav, route) },
        ) { inner ->
            NavHost(nav, startDestination = Routes.HOME, modifier = Modifier.padding(inner)) {
                composable(Routes.HOME) { HomeScreen(nav) }
                composable(Routes.RATES) { RatesScreen() }
                composable(
                    "${Routes.SHOP}?q={q}&metal={metal}",
                    arguments = listOf(
                        navArgument("q") { type = NavType.StringType; defaultValue = "" },
                        navArgument("metal") { type = NavType.StringType; defaultValue = "" },
                    ),
                ) { entry ->
                    ShopScreen(nav, entry.arguments?.getString("q").orEmpty(), entry.arguments?.getString("metal").orEmpty())
                }
                composable("product/{slug}") { entry -> ProductScreen(nav, entry.arguments?.getString("slug").orEmpty()) }
                composable(Routes.CART) { CartScreen(nav) }
                composable("checkout") { CheckoutScreen(nav) }
                composable("order/{id}?placed={placed}", arguments = listOf(
                    navArgument("id") { type = NavType.IntType },
                    navArgument("placed") { type = NavType.BoolType; defaultValue = false },
                )) { entry ->
                    OrderScreen(nav, entry.arguments?.getInt("id") ?: 0, entry.arguments?.getBoolean("placed") ?: false)
                }
                composable(Routes.ACCOUNT) { AccountScreen(nav) }
                composable("orders") { OrdersScreen(nav) }
                composable("bookings") { BookingsScreen(nav) }
                composable("addresses") { AddressesScreen(nav) }
                composable("about") { AboutScreen(nav) }
                composable("contact") { ContactScreen(nav) }
                composable("chat") { ChatScreen(nav) }
                composable("deleteAccount") { DeleteAccountScreen(nav) }
            }
        }
        Auth.request?.let { (reason, action) ->
            AuthSheet(reason, onDismiss = { Auth.request = null }, onDone = {
                Auth.request = null
                action()
            })
        }
    }
}

fun NavHostController.openTab(route: String) {
    navigate(route) {
        popUpTo(Routes.HOME) { saveState = true }
        launchSingleTop = true
        restoreState = true
    }
}

private object CenterNavShape : Shape {
    override fun createOutline(size: Size, layoutDirection: LayoutDirection, density: Density): Outline {
        val radius = with(density) { 20.dp.toPx() }
        val halfNotch = with(density) { 38.dp.toPx() }
        val depth = with(density) { 22.dp.toPx() }
        val center = size.width / 2
        val path = Path().apply {
            moveTo(0f, radius)
            quadraticBezierTo(0f, 0f, radius, 0f)
            lineTo(center - halfNotch, 0f)
            cubicTo(center - halfNotch * .65f, 0f, center - halfNotch * .65f, depth, center, depth)
            cubicTo(center + halfNotch * .65f, depth, center + halfNotch * .65f, 0f, center + halfNotch, 0f)
            lineTo(size.width - radius, 0f)
            quadraticBezierTo(size.width, 0f, size.width, radius)
            lineTo(size.width, size.height)
            lineTo(0f, size.height)
            close()
        }
        return Outline.Generic(path)
    }
}

@Composable
private fun BottomTabs(nav: NavHostController, route: String) {
    val cart by CartStore.items.collectAsState()
    val count = cart.sumOf { it.quantity }
    Box(Modifier.fillMaxWidth().background(Sr.Surface).navigationBarsPadding().height(78.dp)) {
        Surface(
            modifier = Modifier.fillMaxWidth().height(64.dp).align(Alignment.BottomCenter),
            color = Sr.Surface, shadowElevation = 0.dp, shape = CenterNavShape,
        ) { Spacer(Modifier.fillMaxSize()) }
        Row(
            Modifier.fillMaxWidth().height(78.dp).selectableGroup().padding(horizontal = 8.dp, vertical = 2.dp),
            verticalAlignment = Alignment.Bottom,
        ) {
            tabs.forEach { tab ->
                val selected = route.startsWith(tab.route)
                val isRates = tab.route == Routes.RATES
                val tint by animateColorAsState(
                    if (selected) Sr.GoldDeep else Sr.Text, label = "tabTint",
                )
                Column(
                    Modifier.weight(1f).height(if (isRates) 72.dp else 58.dp).clip(RoundedCornerShape(16.dp))
                        .selectable(selected = selected, role = Role.Tab) {
                            nav.openTab(if (tab.route == Routes.SHOP) "shop?q=&metal=" else tab.route)
                        },
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(3.dp),
                ) {
                    Box(
                        Modifier.size(if (isRates) 48.dp else 34.dp)
                            .then(if (isRates) Modifier.shadow(6.dp, CircleShape).border(3.dp, Sr.Surface, CircleShape) else Modifier)
                            .clip(if (isRates) CircleShape else RoundedCornerShape(12.dp))
                            .background(if (isRates) Sr.Gold else if (selected) Sr.GoldSoft else Color.Transparent),
                        contentAlignment = Alignment.Center,
                    ) {
                        val iconTint = if (isRates) Sr.Night else tint
                        if (tab.route == Routes.CART && count > 0) {
                            BadgedBox(badge = {
                                Badge(containerColor = Sr.GoldDeep) {
                                    Text(if (count > 99) "99+" else "$count", color = Color.White)
                                }
                            }) {
                                Icon(if (selected) tab.selectedIcon else tab.icon, null,
                                    tint = iconTint, modifier = Modifier.size(23.dp))
                            }
                        } else {
                            Icon(if (selected) tab.selectedIcon else tab.icon, null,
                                tint = iconTint, modifier = Modifier.size(if (isRates) 25.dp else 23.dp))
                        }
                    }
                    Text(tab.label, modifier = Modifier.fillMaxWidth().height(20.dp), textAlign = TextAlign.Center, maxLines = 1, style = sans(11,
                        if (selected || isRates) Sr.Black else Sr.Text,
                        if (selected || isRates) FontWeight.SemiBold else FontWeight.Medium))
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AuthSheet(reason: String, onDismiss: () -> Unit, onDone: () -> Unit) {
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val scope = rememberCoroutineScope()
    var signup by remember { mutableStateOf(false) }
    var name by remember { mutableStateOf("") }
    var mobile by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf("") }
    var showPassword by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }

    fun submit() {
        error = ""
        val digits = mobile.filter { it.isDigit() }.takeLast(10)
        if (signup && name.trim().length < 2) { error = "Enter your full name."; return }
        if (digits.length != 10) { error = "Enter a valid 10 digit mobile number."; return }
        if (password.isBlank()) { error = "Enter your password."; return }
        if (signup && password != confirm) { error = "Passwords do not match."; return }
        loading = true
        scope.launch {
            runCatching {
                if (signup) {
                    val result = ApiClient.shop.signup(
                        SignupRequest(name.trim(), digits, password, confirm, fcm_token = SessionStore.fcmToken)
                    )
                    if (result.access != null && result.refresh != null && result.user != null) {
                        LoginResponse(result.access, result.refresh, result.user)
                    } else {
                        ApiClient.service.login(LoginRequest(digits, password))
                    }
                } else {
                    ApiClient.service.login(LoginRequest(digits, password))
                }
            }.onSuccess {
                Auth.signedIn(it)
                sheet.hide()
                onDone()
            }.onFailure {
                error = it.friendly(if (signup) "Could not create the account." else "Invalid mobile number or password.")
            }
            loading = false
        }
    }

    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet, containerColor = Sr.Surface) {
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .imePadding()
                .padding(horizontal = 22.dp)
                .padding(bottom = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Image(painterResource(R.drawable.app_logo), null, modifier = Modifier.size(64.dp).clip(CircleShape))
            Spacer(Modifier.height(10.dp))
            Text(if (signup) "Create Your Account" else "Welcome Back", style = serif(26))
            Spacer(Modifier.height(4.dp))
            Text(reason, style = sans(14), textAlign = TextAlign.Center)
            Spacer(Modifier.height(18.dp))
            Row(
                Modifier.fillMaxWidth().clip(RoundedCornerShape(50)).background(Sr.Cream).padding(4.dp),
            ) {
                listOf(false to "Login", true to "Create account").forEach { (isSignup, label) ->
                    Box(
                        Modifier
                            .weight(1f)
                            .clip(RoundedCornerShape(50))
                            .background(if (signup == isSignup) Sr.Night else Color.Transparent)
                            .clickable { signup = isSignup; error = "" }
                            .padding(vertical = 10.dp),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(label, style = sans(14, if (signup == isSignup) Sr.Gold else Sr.Text, FontWeight.Bold))
                    }
                }
            }
            Spacer(Modifier.height(16.dp))
            if (error.isNotBlank()) {
                ErrorBox(error)
                Spacer(Modifier.height(10.dp))
            }
            if (signup) {
                SrField(name, { name = it }, "Full name")
                Spacer(Modifier.height(10.dp))
            }
            SrField(mobile, { mobile = it.filter(Char::isDigit).take(10) }, "Mobile number", keyboard = KeyboardType.Phone)
            Spacer(Modifier.height(10.dp))
            Box {
                SrField(password, { password = it }, "Password", password = !showPassword)
                IconButton(onClick = { showPassword = !showPassword }, modifier = Modifier.align(Alignment.CenterEnd).padding(top = 6.dp)) {
                    Icon(if (showPassword) Icons.Filled.VisibilityOff else Icons.Filled.Visibility, "Show password", tint = Sr.Text)
                }
            }
            if (signup) {
                Spacer(Modifier.height(10.dp))
                SrField(confirm, { confirm = it }, "Confirm password", password = !showPassword)
            }
            Spacer(Modifier.height(20.dp))
            GoldButton(if (signup) "Create Account" else "Login", Modifier.fillMaxWidth(), loading = loading) { submit() }
            Spacer(Modifier.height(10.dp))
            Text(
                if (signup) "Your account is ready instantly. No approval needed." else "Forgot password? Contact the desk on WhatsApp.",
                style = sans(12),
                textAlign = TextAlign.Center,
            )
        }
    }
}

/** Top bar used by inner screens. */
@Composable
fun TopBar(title: String, onBack: (() -> Unit)?, actions: @Composable () -> Unit = {}) {
    Row(
        Modifier
            .fillMaxWidth()
            .background(Sr.Surface)

            .padding(horizontal = 8.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (onBack != null) {
            IconButton(onClick = onBack) {
                Icon(Icons.AutoMirrored.Filled.ArrowBack, "Back", tint = Sr.Black)
            }
        } else {
            Spacer(Modifier.width(12.dp))
        }
        Text(title, style = serif(22, Sr.Black, FontWeight.SemiBold), maxLines = 1, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
        actions()
    }
}
