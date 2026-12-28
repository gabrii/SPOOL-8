package com.example.loom8control.engine

import platform.Foundation.NSUserDefaults

/** The app's settings in the iPhone's NSUserDefaults. */
internal class UserDefaultsStore(
    private val defaults: NSUserDefaults = NSUserDefaults.standardUserDefaults,
) : KeyValueStore {
    override fun getString(key: String, default: String?): String? = defaults.stringForKey(key) ?: default
    override fun getInt(key: String, default: Int): Int = getLong(key, default.toLong()).toInt()
    override fun getLong(key: String, default: Long): Long = if (has(key)) defaults.integerForKey(key) else default
    override fun getBoolean(key: String, default: Boolean): Boolean = if (has(key)) defaults.boolForKey(key) else default

    override fun putAll(values: Map<String, Any?>) {
        for ((key, value) in values) {
            when (value) {
                null -> defaults.removeObjectForKey(key)
                is String -> defaults.setObject(value, key)
                is Int -> defaults.setInteger(value.toLong(), key)
                is Long -> defaults.setInteger(value, key)
                is Boolean -> defaults.setBool(value, key)
                else -> error("$key: a setting can't be a ${value::class}")
            }
        }
    }

    private fun has(key: String): Boolean = defaults.objectForKey(key) != null
}
