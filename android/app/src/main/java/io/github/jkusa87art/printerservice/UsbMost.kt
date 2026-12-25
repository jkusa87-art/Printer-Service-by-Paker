package io.github.jkusa87art.printerservice

import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.hardware.usb.UsbConstants
import android.hardware.usb.UsbDevice
import android.hardware.usb.UsbDeviceConnection
import android.hardware.usb.UsbInterface
import android.hardware.usb.UsbManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.DocumentsContract
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** Drukarki na kablu USB dla silnika w Pythonie (usb_android.py). */
class UsbMost(private val c: Context) {
    private val usb = c.getSystemService(Context.USB_SERVICE) as UsbManager

    fun lista(): String {
        val out = JSONArray()
        for (d in usb.deviceList.values) {
            val ii = JSONArray()
            for (n in 0 until d.interfaceCount) {
                val i = d.getInterface(n); val kk = JSONArray()
                for (m in 0 until i.endpointCount) {
                    val e = i.getEndpoint(m)
                    kk.put(JSONObject().put("adres", e.address).put("typ", e.type).put("max", e.maxPacketSize))
                }
                ii.put(JSONObject().put("nr", i.id).put("alt", i.alternateSetting).put("klasa", i.interfaceClass).put("konce", kk))
            }
            out.put(JSONObject().put("nazwa", d.deviceName).put("vid", d.vendorId).put("pid", d.productId)
                .put("produkt", d.productName ?: "").put("interfejsy", ii))
        }
        return out.toString()
    }

    private fun zgoda(d: UsbDevice): Boolean {
        if (usb.hasPermission(d)) return true
        val akcja = c.packageName + ".USB"
        val koniec = CountDownLatch(1)
        val odbiornik = object : BroadcastReceiver() { override fun onReceive(x: Context, i: Intent) = koniec.countDown() }
        val f = IntentFilter(akcja)
        if (Build.VERSION.SDK_INT >= 33) c.registerReceiver(odbiornik, f, Context.RECEIVER_NOT_EXPORTED) else c.registerReceiver(odbiornik, f)
        try {
            val flaga = if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0
            usb.requestPermission(d, PendingIntent.getBroadcast(c, 0, Intent(akcja).setPackage(c.packageName), flaga))
            koniec.await(60, TimeUnit.SECONDS)
        } finally { c.unregisterReceiver(odbiornik) }
        return usb.hasPermission(d)
    }

    /** null = brak zgody albo urządzenia. */
    fun otworz(nazwa: String): Polaczenie? {
        val d = usb.deviceList[nazwa] ?: return null
        if (!zgoda(d)) return null
        return usb.openDevice(d)?.let { Polaczenie(d, it) }
    }

    class Polaczenie(private val d: UsbDevice, private val p: UsbDeviceConnection) {
        private val zajete = ArrayList<UsbInterface>()

        fun zajmij(nr: Int, alt: Int): Boolean {
            val i = (0 until d.interfaceCount).map { d.getInterface(it) }.firstOrNull { it.id == nr && it.alternateSetting == alt } ?: return false
            if (!p.claimInterface(i, true)) return false
            zajete.add(i); return true
        }
        private fun koniec(adres: Int) = zajete.flatMap { i -> (0 until i.endpointCount).map { i.getEndpoint(it) } }
            .first { it.address == adres && it.type == UsbConstants.USB_ENDPOINT_XFER_BULK }

        fun wyslij(adres: Int, dane: ByteArray, czas: Int): Int = p.bulkTransfer(koniec(adres), dane, dane.size, czas)
        fun odbierz(adres: Int, ile: Int, czas: Int): ByteArray? {
            val b = ByteArray(ile); val n = p.bulkTransfer(koniec(adres), b, ile, czas)
            return if (n < 0) null else b.copyOf(n)
        }
        fun steruj(typ: Int, zadanie: Int, wartosc: Int, indeks: Int, dane: ByteArray?, ile: Int, czas: Int): ByteArray? {
            val b = dane ?: ByteArray(ile); val n = p.controlTransfer(typ, zadanie, wartosc, indeks, b, b.size, czas)
            return if (n < 0) null else b.copyOf(n)
        }
        fun zamknij() { zajete.forEach { p.releaseInterface(it) }; zajete.clear(); p.close() }
    }

    fun proba(b: ByteArray): ByteArray = b

    fun pokazFolder(sciezka: String) {
        val wzgl = sciezka.removePrefix(Environment.getExternalStorageDirectory().path + "/")
        val u: Uri = DocumentsContract.buildDocumentUri("com.android.externalstorage.documents", "primary:$wzgl")
        try {
            c.startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(u, DocumentsContract.Document.MIME_TYPE_DIR).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (e: Exception) { /* telefon bez menedżera plików */ }
    }
}
