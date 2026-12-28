package com.example.loom8control.engine

import android.content.Context
import android.content.SharedPreferences

/** The app's settings in Android's SharedPreferences, in the file they have always been in. */
class SharedPreferencesStore(context: Context) : KeyValueStore {
    private val prefs: SharedPreferences =
        context.applicationContext.getSharedPreferences("loom8_control_prefs", Context.MODE_PRIVATE)

    override fun getString(key: String, default: String?): String? = prefs.getString(key, default)
    override fun getInt(key: String, default: Int): Int = prefs.getInt(key, default)
    override fun getLong(key: String, default: Long): Long = prefs.getLong(key, default)
    override fun getBoolean(key: String, default: Boolean): Boolean = prefs.getBoolean(key, default)

    override fun putAll(values: Map<String, Any?>) {
        val edit = prefs.edit()
        for ((key, value) in values) {
            when (value) {
                null -> edit.remove(key)
                is String -> edit.putString(key, value)
                is Int -> edit.putInt(key, value)
                is Long -> edit.putLong(key, value)
                is Boolean -> edit.putBoolean(key, value)
                else -> error("$key: a setting can't be a ${value::class}")
            }
        }
        edit.apply()
    }
}
