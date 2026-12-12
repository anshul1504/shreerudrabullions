package com.shreerudra.bullion.ui.shop

import android.app.Activity
import android.content.Intent
import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.systemBarsPadding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.shreerudra.bullion.R
import com.shreerudra.bullion.data.UpdateGate

/** Full-screen block shown when the server says this app version is no longer supported. */
@Composable
fun UpdateRequiredScreen(required: UpdateGate.Required) {
    val context = LocalContext.current
    BackHandler { (context as? Activity)?.finish() }
    val message = required.message.ifBlank {
        "नया अपडेट उपलब्ध है। ऐप चलाने के लिए Play Store से अपडेट करें।\n" +
            "A new version is available. Please update the app from the Play Store to continue."
    }
    Box(
        Modifier
            .fillMaxSize()
            .background(Sr.Night)
            // Swallow taps so nothing underneath can be used.
            .clickable(interactionSource = remember { MutableInteractionSource() }, indication = null) {},
        contentAlignment = Alignment.Center,
    ) {
        Column(
            Modifier.systemBarsPadding().padding(horizontal = 32.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            Image(
                painterResource(R.drawable.app_logo),
                "Shree Rudra Bullion",
                modifier = Modifier.size(110.dp).clip(CircleShape),
            )
            Spacer(Modifier.height(28.dp))
            Text("Update required", style = serif(28, Sr.Gold), textAlign = TextAlign.Center)
            Text("अपडेट ज़रूरी है", style = sans(16, Color.White.copy(alpha = 0.85f), FontWeight.Bold), textAlign = TextAlign.Center)
            Spacer(Modifier.height(16.dp))
            Text(message, style = sans(15, Color.White.copy(alpha = 0.75f)), textAlign = TextAlign.Center)
            Spacer(Modifier.height(32.dp))
            Button(
                onClick = { openStore(context, required.storeUrl) },
                colors = ButtonDefaults.buttonColors(containerColor = Sr.Gold, contentColor = Sr.Night),
                shape = RoundedCornerShape(14.dp),
                modifier = Modifier.fillMaxWidth().height(54.dp),
            ) {
                Text("Update now · अभी अपडेट करें", style = sans(16, Sr.Night, FontWeight.Bold))
            }
        }
    }
}

private fun openStore(context: android.content.Context, storeUrl: String) {
    val market = Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=${context.packageName}"))
        .setPackage("com.android.vending")
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    runCatching { context.startActivity(market) }.onFailure {
        runCatching {
            context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(storeUrl)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }
    }
}
