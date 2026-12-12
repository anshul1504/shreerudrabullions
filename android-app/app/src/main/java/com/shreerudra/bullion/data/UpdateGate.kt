package com.shreerudra.bullion.data

import com.shreerudra.bullion.BuildConfig
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import okhttp3.Interceptor
import okhttp3.Response
import org.json.JSONObject

/** Mandatory update: the server answers 426 when this build is below the admin's minimum version. */
object UpdateGate {
    data class Required(val message: String, val storeUrl: String)

    const val DEFAULT_STORE_URL = "https://play.google.com/store/apps/details?id=com.shreerudra.bullion"

    // A StateFlow, not Compose state: OkHttp sets it from background threads.
    private val _required = MutableStateFlow<Required?>(null)
    val required: StateFlow<Required?> = _required

    val interceptor = Interceptor { chain ->
        val request = chain.request().newBuilder()
            .header("X-App-Version-Code", BuildConfig.VERSION_CODE.toString())
            .header("X-App-Platform", "android")
            .build()
        val response: Response = chain.proceed(request)
        if (response.code == 426) {
            val json = runCatching { JSONObject(response.peekBody(64 * 1024).string()) }.getOrNull()
            _required.value = Required(
                message = json?.optString("detail").orEmpty(),
                storeUrl = json?.optString("store_url")?.takeIf { it.startsWith("https://") } ?: DEFAULT_STORE_URL,
            )
        }
        response
    }
}
