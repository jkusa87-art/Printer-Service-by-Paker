package io.github.jkusa87art.printerservice

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Color
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.util.Log
import android.webkit.JavascriptInterface
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.webkit.WebViewAssetLoader
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.io.File
import java.util.Locale
import java.util.concurrent.Executors

/** Serwis Drukarek by Paker – okno to wspólny kod z folderu web/, a pracę wykonuje ten sam silnik w Pythonie co na Windows. */
class MainActivity : Activity() {
    private lateinit var web: WebView
    private val praca = Executors.newCachedThreadPool()

    companion object {
        private const val HOST = "appassets.androidplatform.net"
        private const val ADRES = "https://$HOST/assets/web/index.html"
        private var silnik: PyObject? = null

        /** Jeden silnik na cały program, także po ponownym otwarciu okna. */
        @Synchronized fun silnik(c: Context): PyObject {
            silnik?.let { return it }
            val dane = File(c.filesDir, "dane"); val sil = File(c.filesDir, "silnik"); sil.mkdirs()
            for (n in c.assets.list("silnik")!!) c.assets.open("silnik/$n").use { we -> File(sil, n).outputStream().use { we.copyTo(it) } }
            if (!Python.isStarted()) Python.start(AndroidPlatform(c))
            val m = Python.getInstance().getModule("start")
            @Suppress("DEPRECATION")
            val pobrane = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS).path
            m.callAttr("start", UsbMost(c), dane.path, sil.path, pobrane, Locale.getDefault().language)
            silnik = m
            return m
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(stan: Bundle?) {
        super.onCreate(stan)
        val ciemny = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES
        val pasek = Color.parseColor(if (ciemny) "#13203A" else "#FFFFFF")
        window.statusBarColor = pasek; window.navigationBarColor = pasek
        web = WebView(this)
        web.setBackgroundColor(Color.parseColor(if (ciemny) "#0D1526" else "#F3F5F9"))
        setContentView(PakerEdge.wrap(this, web))
        val pliki = WebViewAssetLoader.Builder().addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this)).build()
        web.settings.apply { javaScriptEnabled = true; domStorageEnabled = true; allowFileAccess = false; allowContentAccess = false }
        web.webViewClient = object : WebViewClient() {
            // Okno ma dostęp do drukarki, więc niczego z internetu nie wczytuje.
            override fun shouldInterceptRequest(v: WebView, r: WebResourceRequest): WebResourceResponse =
                pliki.shouldInterceptRequest(r.url) ?: WebResourceResponse("text/plain", "utf-8", 404, "Brak", emptyMap(), "".byteInputStream())
            override fun shouldOverrideUrlLoading(v: WebView, r: WebResourceRequest): Boolean {
                if (r.isForMainFrame && r.hasGesture()) link(r.url.toString())
                return true
            }
            override fun onPageFinished(v: WebView, url: String) { if (intent.getBooleanExtra("samotest", false)) samotest() }
        }
        web.addJavascriptInterface(Most(), "PakerAndroid")
        if (Build.VERSION.SDK_INT <= 29 && checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(arrayOf(Manifest.permission.WRITE_EXTERNAL_STORAGE), 1)
        web.loadUrl(ADRES)
    }

    inner class Most {
        @JavascriptInterface fun wywolaj(id: Int, nazwa: String, argumenty: String) {
            praca.execute {
                val w = try {
                    if (nazwa == "szukaj" || nazwa == "polacz") siec()
                    if (nazwa == "link") link(org.json.JSONArray(argumenty).getString(0))
                    silnik(applicationContext).callAttr("wywolaj", nazwa, argumenty).toString()
                } catch (e: Throwable) {
                    Log.e("Paker", nazwa, e)
                    JSONObject().put("kod", "inny").put("info", e.message ?: e.toString()).toString()
                }
                js("window.pakerWynik($id,$w)")
            }
        }
    }

    private fun js(kod: String) = runOnUiThread { if (!isDestroyed) web.evaluateJavascript(kod, null) }

    /** Drukarki są w sieci lokalnej: Wi-Fi bez internetu telefon inaczej omija i pyta przez sieć komórkową. */
    @Suppress("DEPRECATION")
    private fun siec() {
        val cm = getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        cm.bindProcessToNetwork(cm.allNetworks.firstOrNull {
            val k = cm.getNetworkCapabilities(it)
            k != null && !k.hasTransport(NetworkCapabilities.TRANSPORT_VPN) &&
                (k.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) || k.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET))
        })
    }

    private fun link(url: String) {
        val u = Uri.parse(url)
        if (u.scheme != "https" || u.host !in setOf("pakersoft.com", "www.pakersoft.com", "github.com")) return
        try { startActivity(Intent(Intent.ACTION_VIEW, u)) } catch (e: Exception) { /* telefon bez przeglądarki */ }
    }

    /** adb shell am start -n …/.MainActivity --ez samotest true */
    private fun samotest() {
        praca.execute {
            try { Log.i("PakerTest", "SILNIK " + silnik(applicationContext).callAttr("samotest")) } catch (e: Throwable) { Log.e("PakerTest", "SILNIK BLAD", e) }
            js("document.getElementById('demo').click()")
            Thread.sleep(8000)
            runOnUiThread { web.evaluateJavascript("document.getElementById('waste').innerText+' '+(document.documentElement.scrollWidth<=innerWidth)") { Log.i("PakerTest", "OKNO $it") } }
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onBackPressed() {
        web.evaluateJavascript("(function(){var d=document.querySelector('dialog[open]'),s=document.querySelector('#paker-set .ps-x');if(d)d.close();else if(s)s.click();else return 0;return 1})()") {
            if (it != "1") moveTaskToBack(true)
        }
    }

    override fun onDestroy() { web.destroy(); praca.shutdown(); super.onDestroy() }
}
