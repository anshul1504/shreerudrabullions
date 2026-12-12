package com.shreerudra.bullion.admin

import android.Manifest
import android.annotation.SuppressLint
import android.app.DownloadManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.graphics.Typeface
import android.text.TextUtils
import android.view.Gravity
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.ProgressBar
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout
import com.google.firebase.messaging.FirebaseMessaging
import org.json.JSONObject
import java.io.File

/**
 * The desk's admin app: the full Django admin of shreerudrabullion.com in a signed-in WebView,
 * plus push alerts for new orders, bookings, account requests and enquiries.
 */
class AdminActivity : ComponentActivity() {
    private val base = Uri.parse(BuildConfig.BASE_URL)
    private val adminHome get() = BuildConfig.BASE_URL + "admin/"

    private lateinit var web: WebView
    private lateinit var refresh: SwipeRefreshLayout
    private lateinit var progress: ProgressBar

    private var pendingUpload: ValueCallback<Array<Uri>>? = null
    private var cameraPhoto: Uri? = null
    private var deviceRegistered = false
    private var lastToken = ""

    private val pickFiles = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val callback = pendingUpload ?: return@registerForActivityResult
        pendingUpload = null
        val data = result.data
        val uris: Array<Uri>? = when {
            result.resultCode != RESULT_OK -> null
            data?.clipData != null -> Array(data.clipData!!.itemCount) { data.clipData!!.getItemAt(it).uri }
            data?.data != null -> arrayOf(data.data!!)
            cameraPhoto != null -> arrayOf(cameraPhoto!!)  // The camera wrote into our file.
            else -> null
        }
        callback.onReceiveValue(uris)
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        createChannel()
        askNotificationPermission()

        progress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            isIndeterminate = true
            visibility = View.GONE
        }
        web = WebView(this)
        refresh = SwipeRefreshLayout(this).apply {
            setColorSchemeColors(Color.parseColor("#C9A24A"))
            addView(web, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
            setOnRefreshListener { web.reload() }
        }
        val page = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#F5F3EF"))
            addView(refresh, FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT)
            addView(progress, FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, 8))
        }
        topBar = buildTopBar()
        bottomBar = buildBottomBar()
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.parseColor(BLACK))
            fitsSystemWindows = true
            addView(topBar, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(56)))
            addView(page, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f))
            addView(bottomBar, LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(64)))
        })
        showBars(false)

        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false)
        web.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            loadWithOverviewMode = true
            useWideViewPort = true
            builtInZoomControls = true
            displayZoomControls = false
            cacheMode = WebSettings.LOAD_DEFAULT
            mediaPlaybackRequiresUserGesture = true
            allowFileAccess = false
            userAgentString = "$userAgentString ShreeRudraAdminApp/${BuildConfig.VERSION_NAME}"
        }
        web.webViewClient = AdminClient()
        web.webChromeClient = AdminChrome()
        web.setDownloadListener { url, userAgent, disposition, mimeType, _ -> download(url, userAgent, disposition, mimeType) }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (web.canGoBack()) web.goBack() else finish()
            }
        })

        if (savedInstanceState != null) web.restoreState(savedInstanceState)
        else web.loadUrl(urlFrom(intent) ?: adminHome)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        urlFrom(intent)?.let { web.loadUrl(it) }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        web.saveState(outState)
    }

    override fun onPause() {
        super.onPause()
        CookieManager.getInstance().flush()  // Keep the admin signed in after the app is closed.
    }

    /** Notification taps carry an admin path such as /admin/website/order/12/change/. */
    private fun urlFrom(intent: Intent?): String? {
        val path = intent?.getStringExtra("path")?.takeIf { it.startsWith("/admin/") } ?: return null
        return BuildConfig.BASE_URL.trimEnd('/') + path
    }

    private fun isOurs(uri: Uri) = uri.scheme in setOf("http", "https") && uri.host == base.host

    private inner class AdminClient : WebViewClient() {
        override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
            val uri = request.url
            if (isOurs(uri)) return false
            // Phone numbers, WhatsApp, e-mail and other sites open in their own apps.
            try {
                startActivity(Intent(Intent.ACTION_VIEW, uri))
            } catch (_: ActivityNotFoundException) {
                Toast.makeText(this@AdminActivity, "No app can open this link.", Toast.LENGTH_SHORT).show()
            }
            return true
        }

        override fun onPageStarted(view: WebView, url: String?, favicon: android.graphics.Bitmap?) {
            progress.visibility = View.VISIBLE
        }

        override fun doUpdateVisitedHistory(view: WebView, url: String?, isReload: Boolean) {
            onPath(Uri.parse(url ?: "").path.orEmpty())
        }

        override fun onPageFinished(view: WebView, url: String?) {
            progress.visibility = View.GONE
            refresh.isRefreshing = false
            val path = Uri.parse(url ?: "").path.orEmpty()
            onPath(path)
            // Use the page heading ("Orders", "Business overview") as the app title.
            view.evaluateJavascript("(function(){var h=document.querySelector('.content-header h1, .content-wrapper > .content.border-bottom h1, .rate-selector h1');return h?h.innerText:'';})()") { value ->
                val heading = runCatching { org.json.JSONArray("[" + value + "]").optString(0) }.getOrNull().orEmpty().trim()
                if (heading.isNotBlank()) titleView.text = heading.replace(Regex("\\s+"), " ")
            }
            if (path.startsWith("/admin/login") || path.startsWith("/admin/logout")) deviceRegistered = false
            else if (path.startsWith("/admin/")) registerDevice()
        }

        override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
            if (!request.isForMainFrame) return
            refresh.isRefreshing = false
            progress.visibility = View.GONE
            view.loadDataWithBaseURL(null, OFFLINE_PAGE.replace("{home}", adminHome), "text/html", "utf-8", null)
        }
    }

    private inner class AdminChrome : WebChromeClient() {
        override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
            pendingUpload?.onReceiveValue(null)
            pendingUpload = callback
            val pick = params.createIntent().apply {
                if (params.mode == FileChooserParams.MODE_OPEN_MULTIPLE) putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
            }
            // Offer the camera too, so product photos can be taken on the spot.
            cameraPhoto = null
            val extras = mutableListOf<Intent>()
            if (params.acceptTypes.any { it.isBlank() || it.startsWith("image") }) {
                val dir = File(cacheDir, "camera").apply { mkdirs() }
                val file = File(dir, "photo_${System.currentTimeMillis()}.jpg")
                val uri = FileProvider.getUriForFile(this@AdminActivity, "$packageName.files", file)
                val camera = Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, uri)
                    .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                if (camera.resolveActivity(packageManager) != null) {
                    cameraPhoto = uri
                    extras += camera
                }
            }
            val chooser = Intent.createChooser(pick, "Choose a file").putExtra(Intent.EXTRA_INITIAL_INTENTS, extras.toTypedArray())
            return try {
                pickFiles.launch(chooser)
                true
            } catch (_: ActivityNotFoundException) {
                pendingUpload = null
                false
            }
        }

        override fun onProgressChanged(view: WebView, newProgress: Int) {
            progress.visibility = if (newProgress < 100) View.VISIBLE else View.GONE
        }

        override fun onReceivedTitle(view: WebView, title: String?) {
            // "Orders | Shree Rudra Admin" -> "Orders"
            val clean = title?.substringBefore(" | ")?.trim().orEmpty()
                .removePrefix("Select ").removeSuffix(" to change").replaceFirstChar { it.uppercase() }
            titleView.text = when {
                clean.isBlank() || clean.startsWith("http") || clean == "Site administration" -> "SRB Admin"
                else -> clean
            }
        }
    }

    // ---- Native top bar and bottom menu -------------------------------------------------

    private lateinit var topBar: LinearLayout
    private lateinit var bottomBar: LinearLayout
    private lateinit var titleView: TextView
    private lateinit var backButton: ImageView
    private val tabs = mutableListOf<Pair<String, LinearLayout>>()

    private fun dp(value: Int) = (value * resources.displayMetrics.density).toInt()

    private fun iconButton(icon: Int, label: String, onClick: () -> Unit) = ImageView(this).apply {
        setImageResource(icon)
        setColorFilter(Color.parseColor(GOLD))
        contentDescription = label
        setPadding(dp(14), dp(14), dp(14), dp(14))
        background = rippleBackground()
        setOnClickListener { onClick() }
    }

    private fun rippleBackground() = android.util.TypedValue().let { value ->
        theme.resolveAttribute(android.R.attr.selectableItemBackgroundBorderless, value, true)
        ContextCompat.getDrawable(this, value.resourceId)
    }

    private fun buildTopBar(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        gravity = Gravity.CENTER_VERTICAL
        setBackgroundColor(Color.parseColor(BLACK))
        backButton = iconButton(R.drawable.ic_back, "Back") { if (web.canGoBack()) web.goBack() }
        titleView = TextView(this@AdminActivity).apply {
            text = "SRB Admin"
            setTextColor(Color.WHITE)
            textSize = 19f
            typeface = Typeface.DEFAULT_BOLD
            maxLines = 1
            ellipsize = TextUtils.TruncateAt.END
            setPadding(dp(4), 0, 0, 0)
        }
        addView(backButton, LinearLayout.LayoutParams(dp(52), dp(52)))
        addView(titleView, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f))
        addView(iconButton(R.drawable.ic_refresh, "Refresh") { web.reload() }, LinearLayout.LayoutParams(dp(52), dp(52)))
        addView(iconButton(R.drawable.ic_logout, "Logout") { confirmLogout() }, LinearLayout.LayoutParams(dp(52), dp(52)))
    }

    private fun buildBottomBar(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.HORIZONTAL
        setBackgroundColor(Color.parseColor(BLACK))
        listOf(
            Triple("Dashboard", R.drawable.ic_home, "/admin/"),
            Triple("Orders", R.drawable.ic_orders, "/admin/website/order/"),
            Triple("Rates", R.drawable.ic_rates, "/admin/website/liveratesettings/"),
            Triple("Bookings", R.drawable.ic_bookings, "/admin/website/ratebooking/"),
            Triple("Menu", R.drawable.ic_menu, ""),
        ).forEach { (label, icon, path) ->
            val item = LinearLayout(this@AdminActivity).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                background = rippleBackground()
                contentDescription = label
                if (label == "Rates") {
                    // Rates are the desk's most used screen: a raised gold button in the middle.
                    addView(ImageView(this@AdminActivity).apply {
                        setImageResource(icon)
                        setPadding(dp(10), dp(10), dp(10), dp(10))
                        background = android.graphics.drawable.GradientDrawable().apply {
                            shape = android.graphics.drawable.GradientDrawable.OVAL
                            setColor(Color.parseColor(GOLD))
                        }
                        elevation = dp(4).toFloat()
                    }, LinearLayout.LayoutParams(dp(44), dp(44)))
                } else {
                    addView(ImageView(this@AdminActivity).apply { setImageResource(icon) }, LinearLayout.LayoutParams(dp(24), dp(24)))
                }
                addView(TextView(this@AdminActivity).apply {
                    text = label
                    textSize = 11f
                    gravity = Gravity.CENTER
                    setPadding(0, dp(3), 0, 0)
                })
                setOnClickListener {
                    if (path.isEmpty()) openSidebar() else web.loadUrl(BuildConfig.BASE_URL.trimEnd('/') + path)
                }
            }
            tabs += path to item
            addView(item, LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.MATCH_PARENT, 1f))
        }
    }

    /** Highlight the tab for the current page and hide the bars on the login screen. */
    private fun onPath(path: String) {
        val signedOut = !path.startsWith("/admin/") || path.startsWith("/admin/login") || path.startsWith("/admin/logout")
        showBars(!signedOut)
        backButton.visibility = if (web.canGoBack() && path != "/admin/") View.VISIBLE else View.INVISIBLE
        val active = tabs.map { it.first }.filter { it.isNotEmpty() && path.startsWith(it) }.maxByOrNull { it.length }
        tabs.forEach { (tabPath, view) ->
            val color = Color.parseColor(if (tabPath == active) GOLD else "#9A9A9A")
            val rates = tabPath.contains("liverate")
            (view.getChildAt(0) as ImageView).setColorFilter(if (rates) Color.parseColor(BLACK) else color)
            (view.getChildAt(1) as TextView).apply {
                setTextColor(color)
                typeface = if (tabPath == active) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
            }
        }
    }

    private fun showBars(visible: Boolean) {
        val state = if (visible) View.VISIBLE else View.GONE
        topBar.visibility = state
        bottomBar.visibility = state
    }

    private fun openSidebar() {
        web.evaluateJavascript("(function(){var b=document.querySelector('[data-widget=\"pushmenu\"]'); if(b) b.click();})();", null)
    }

    private fun confirmLogout() {
        android.app.AlertDialog.Builder(this)
            .setTitle("Logout?")
            .setMessage("You will stop getting desk alerts on this phone until you login again.")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Logout") { _, _ ->
                // Django needs a POST with the CSRF token to log out.
                web.evaluateJavascript("""
                    (function () {
                      var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
                      var token = m ? decodeURIComponent(m[1]) : '';
                      var body = new FormData(); body.append('remove', '1'); body.append('token', ${JSONObject.quote(lastToken)});
                      var done = function () {
                      var f = document.createElement('form'); f.method = 'POST'; f.action = '/admin/logout/';
                      var i = document.createElement('input'); i.type = 'hidden'; i.name = 'csrfmiddlewaretoken';
                      i.value = m ? decodeURIComponent(m[1]) : ''; f.appendChild(i);
                      document.body.appendChild(f); f.submit();
                      };
                      fetch('/admin-app/device/', {method: 'POST', body: body, credentials: 'same-origin',
                        headers: {'X-CSRFToken': token}}).then(done, done);
                    })();
                """.trimIndent(), null)
            }
            .show()
    }

    /** Link this phone to the signed-in admin so it receives desk alerts. */
    private fun registerDevice() {
        if (deviceRegistered) return
        FirebaseMessaging.getInstance().token.addOnSuccessListener { token ->
            if (token.isNullOrBlank() || deviceRegistered) return@addOnSuccessListener
            deviceRegistered = true
            lastToken = token
            val script = """
                (function () {
                  var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
                  if (!m) return;
                  var body = new FormData();
                  body.append('token', ${JSONObject.quote(token)});
                  fetch('/admin-app/device/', {method: 'POST', body: body, credentials: 'same-origin',
                    headers: {'X-CSRFToken': decodeURIComponent(m[1])}});
                })();
            """.trimIndent()
            web.evaluateJavascript(script, null)
        }
    }

    private fun download(url: String, userAgent: String, disposition: String?, mimeType: String?) {
        try {
            val name = URLUtil.guessFileName(url, disposition, mimeType)
            val request = DownloadManager.Request(Uri.parse(url))
                .addRequestHeader("Cookie", CookieManager.getInstance().getCookie(url) ?: "")
                .addRequestHeader("User-Agent", userAgent)
                .setMimeType(mimeType)
                .setTitle(name)
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name)
            getSystemService(DownloadManager::class.java).enqueue(request)
            Toast.makeText(this, "Downloading $name", Toast.LENGTH_SHORT).show()
        } catch (_: Exception) {
            Toast.makeText(this, "Could not download this file.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun createChannel() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) return
        val channel = NotificationChannel(CHANNEL_ID, "New orders, bookings and requests", NotificationManager.IMPORTANCE_HIGH).apply {
            description = "Alerts for the desk when customers place orders, book rates or send requests."
        }
        getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
    }

    private fun askNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 7)
        }
    }

    companion object {
        const val CHANNEL_ID = "admin_alerts"
        private const val BLACK = "#111111"
        private const val GOLD = "#C9A24A"

        private val OFFLINE_PAGE = """
            <html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>
            <body style="background:#111;color:#eee;font-family:sans-serif;text-align:center;padding:80px 24px">
              <h2 style="color:#C9A24A">No connection</h2>
              <p>Check the internet and try again.</p>
              <a href="{home}" style="display:inline-block;margin-top:18px;padding:14px 28px;border-radius:12px;
                 background:#C9A24A;color:#111;text-decoration:none;font-weight:bold">Try again</a>
            </body></html>
        """.trimIndent()
    }
}
