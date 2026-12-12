package com.shreerudra.bullion.data

import com.shreerudra.bullion.BuildConfig
import okhttp3.OkHttpClient
import okhttp3.Authenticator
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.Route
import okhttp3.logging.HttpLoggingInterceptor
import org.json.JSONObject
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object ApiClient {
    private val logging = HttpLoggingInterceptor().apply {
        level = HttpLoggingInterceptor.Level.BASIC
    }

    private val tokenRefreshClient = OkHttpClient.Builder()
        .addInterceptor(UpdateGate.interceptor)
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    private val tokenAuthenticator = object : Authenticator {
        private val refreshLock = Any()

        override fun authenticate(route: Route?, response: Response): okhttp3.Request? {
            if (responseCount(response) >= 2 || SessionStore.refreshToken.isBlank()) return null

            synchronized(refreshLock) {
                val failedToken = response.request.header("Authorization")
                    ?.removePrefix("Bearer ")
                    .orEmpty()
                if (SessionStore.accessToken.isNotBlank() && SessionStore.accessToken != failedToken) {
                    return response.request.newBuilder()
                        .header("Authorization", SessionStore.authorization)
                        .build()
                }

                val requestBody = JSONObject()
                    .put("refresh", SessionStore.refreshToken)
                    .toString()
                    .toRequestBody("application/json".toMediaType())
                val refreshRequest = okhttp3.Request.Builder()
                    .url("${BuildConfig.API_BASE_URL}auth/refresh/")
                    .post(requestBody)
                    .build()
                val refreshedToken = runCatching {
                    tokenRefreshClient.newCall(refreshRequest).execute().use { refreshResponse ->
                        if (!refreshResponse.isSuccessful) return@use ""
                        JSONObject(refreshResponse.body?.string().orEmpty()).optString("access")
                    }
                }.getOrDefault("")

                if (refreshedToken.isBlank()) return null
                SessionStore.updateAccessToken(refreshedToken)
                return response.request.newBuilder()
                    .header("Authorization", SessionStore.authorization)
                    .build()
            }
        }

        private fun responseCount(response: Response): Int {
            var count = 1
            var prior = response.priorResponse
            while (prior != null) {
                count += 1
                prior = prior.priorResponse
            }
            return count
        }
    }

    private val client = OkHttpClient.Builder()
        .addInterceptor(UpdateGate.interceptor)
        .addInterceptor(logging)
        .authenticator(tokenAuthenticator)
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .writeTimeout(10, TimeUnit.SECONDS)
        .build()

    private val retrofit: Retrofit = Retrofit.Builder()
        .baseUrl(BuildConfig.API_BASE_URL)
        .client(client)
        .addConverterFactory(GsonConverterFactory.create())
        .build()

    val service: ApiService = retrofit.create(ApiService::class.java)

    val shop: ShopApiService = retrofit.create(ShopApiService::class.java)
}
