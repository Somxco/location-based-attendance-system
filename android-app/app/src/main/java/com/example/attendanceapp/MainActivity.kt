package com.example.attendanceapp

import android.Manifest
import android.annotation.SuppressLint
import android.content.pm.PackageManager
import android.location.Location
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.CheckBox
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import okhttp3.Call
import okhttp3.Callback
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException

class MainActivity : AppCompatActivity() {

    private lateinit var statusText: TextView
    private lateinit var joinButton: Button
    private lateinit var mockCheckbox: CheckBox

    private val client = OkHttpClient()
    private val BASE = "http://127.0.0.1:5000"
    private val STUDENT_NO = "23120205010"

    private var activeSessionId: Int? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        statusText = findViewById(R.id.statusText)
        joinButton = findViewById(R.id.joinButton)
        mockCheckbox = findViewById(R.id.mockCheckbox)

        joinButton.setOnClickListener {
            val sid = activeSessionId
            if (sid == null) {
                statusText.text = "Aktif oturum yok."
                return@setOnClickListener
            }
            getLocationAndSubmit(sid)
        }

        if (hasLocationPermission()) {
            fetchActiveSession()
        } else {
            requestLocationPermission()
        }
    }

    private fun hasLocationPermission(): Boolean =
        ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED

    private fun requestLocationPermission() {
        ActivityCompat.requestPermissions(
            this,
            arrayOf(
                Manifest.permission.ACCESS_FINE_LOCATION,
                Manifest.permission.ACCESS_COARSE_LOCATION
            ),
            1001
        )
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 1001) {
            if (grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                fetchActiveSession()
            } else {
                statusText.text = "Konum izni verilmedi."
            }
        }
    }

    private fun fetchActiveSession() {
        statusText.text = "Oturum aranıyor..."
        val req = Request.Builder().url("$BASE/api/sessions/active").get().build()
        client.newCall(req).enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                runOnUiThread { statusText.text = "Bağlantı hatası: ${e.message}" }
            }

            override fun onResponse(call: Call, response: Response) {
                val body = response.body?.string() ?: "[]"
                runOnUiThread {
                    try {
                        val arr = JSONArray(body)
                        if (arr.length() == 0) {
                            activeSessionId = null
                            joinButton.isEnabled = false
                            statusText.text = "Aktif oturum yok.\nPanelden yeni oturum açın."
                        } else {
                            val obj = arr.getJSONObject(0)
                            activeSessionId = obj.getInt("id")
                            joinButton.isEnabled = true
                            statusText.text =
                                "Aktif oturum bulundu:\n#${activeSessionId} ${obj.getString("course_code")}\n\nYoklamaya katılabilirsiniz."
                        }
                    } catch (ex: Exception) {
                        statusText.text = "Cevap hatası: $body"
                    }
                }
            }
        })
    }

    @SuppressLint("MissingPermission")
    private fun getLocationAndSubmit(sessionId: Int) {
        if (!hasLocationPermission()) {
            requestLocationPermission()
            return
        }
        statusText.text = "Konum alınıyor..."
        val fused = LocationServices.getFusedLocationProviderClient(this)
        fused.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null)
            .addOnSuccessListener { loc ->
                if (loc == null) {
                    statusText.text = "Konum alınamadı.\nEmülatörde Extended Controls → Location'dan konum ayarlayın."
                    return@addOnSuccessListener
                }
                submitCheckIn(sessionId, loc)
            }
            .addOnFailureListener { e ->
                statusText.text = "Konum hatası: ${e.message}"
            }
    }

    private fun submitCheckIn(sessionId: Int, loc: Location) {
        val isMockReal = isLocationMock(loc)
        val isMockForced = mockCheckbox.isChecked
        val isMock = isMockReal || isMockForced

        statusText.text = "Gönderiliyor...\nmock=$isMock (gerçek=$isMockReal, test=$isMockForced)"

        val json = JSONObject().apply {
            put("session_id", sessionId)
            put("student_no", STUDENT_NO)
            put("latitude", loc.latitude)
            put("longitude", loc.longitude)
            put("accuracy", loc.accuracy.toDouble())
            put("is_mock", isMock)
        }
        val body = json.toString().toRequestBody("application/json".toMediaType())
        val req = Request.Builder().url("$BASE/api/attendance/checkin").post(body).build()

        client.newCall(req).enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                runOnUiThread { statusText.text = "Bağlantı hatası: ${e.message}" }
            }

            override fun onResponse(call: Call, response: Response) {
                val bodyStr = response.body?.string() ?: ""
                runOnUiThread {
                    try {
                        val obj = JSONObject(bodyStr)
                        val st = obj.optString("status", "?")
                        val msg = obj.optString("message", "")
                        val dist = obj.optDouble("distance_m", -1.0)
                        statusText.text = "SONUÇ\nDurum: $st\nMesafe: ${"%.1f".format(dist)} m\n$msg"
                    } catch (ex: Exception) {
                        statusText.text = "Cevap: $bodyStr"
                    }
                }
            }
        })
    }

    private fun isLocationMock(loc: Location): Boolean =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) loc.isMock
        else {
            @Suppress("DEPRECATION")
            loc.isFromMockProvider
        }
}