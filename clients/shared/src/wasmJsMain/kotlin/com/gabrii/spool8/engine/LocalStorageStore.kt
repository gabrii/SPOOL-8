package com.gabrii.spool8.engine

import kotlinx.browser.localStorage

/** The settings in the browser's storage for this page. With storage switched off they last as long as the page. */
internal class LocalStorageStore : KeyValueStore {
    private val unsaved = HashMap<String, String?>()

    private fun get(key: String): String? =
        if (key in unsaved) unsaved[key] else runCatching { localStorage.getItem(PREFIX + key) }.getOrNull()

    override fun getString(key: String, default: String?): String? = get(key) ?: default
    override fun getInt(key: String, default: Int): Int = get(key)?.toIntOrNull() ?: default
    override fun getLong(key: String, default: Long): Long = get(key)?.toLongOrNull() ?: default
    override fun getBoolean(key: String, default: Boolean): Boolean = get(key)?.toBooleanStrictOrNull() ?: default

    override fun putAll(values: Map<String, Any?>) {
        for ((key, value) in values) {
            val text = value?.toString()
            unsaved.remove(key)
            runCatching {
                if (text == null) localStorage.removeItem(PREFIX + key) else localStorage.setItem(PREFIX + key, text)
            }.onFailure { unsaved[key] = text }
        }
    }

    private companion object {
        /** (other pages of the same site share the storage; the name from before SPOOL-8, as what people have set is under it) */
        const val PREFIX = "loom8."
    }
}
