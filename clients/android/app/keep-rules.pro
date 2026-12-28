# Kotlin's CollectionsKt, StringsKt and the like are each a chain of classes that only their own package can see
# (CollectionsKt__IterablesKt and so on). R8 moved one of them out of kotlin.collections and left the one it extends: the app
# ended with an IllegalAccessError as it started. They can be shrunk, optimized and renamed, but stay in their package.
-keep,allowshrinking,allowoptimization,allowobfuscation class kotlin.**Kt__*
