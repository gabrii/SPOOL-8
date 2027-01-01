plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.example.loom8control"
    compileSdk {
        version = release(37) { minorApiLevel = 1 }
    }

    defaultConfig {
        // (the app's name to Android and the stores, the same as on iPhone: another one would be another app)
        applicationId = "com.gabrii.loom8control"
        minSdk = 30
        targetSdk = 37
        versionCode = 23
        versionName = "0.18.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    buildTypes {
        release {
            proguardFile("keep-rules.pro")
            ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a") } // (x86_64 is the emulator's)
            optimization {
                enable = true
                packageScope = setOf("androidx.**", "kotlin.**", "kotlinx.**", "org.jetbrains.**")
            }
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    buildFeatures {
        compose = true
    }
    // (the screen mirror's core: ../../mirror)
    sourceSets["main"].jniLibs.directories.add("../../mirror/build/android")
}

dependencies {
    implementation(project(":shared"))
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    testImplementation(libs.junit)
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.junit)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    debugImplementation(libs.androidx.compose.ui.tooling)
}

tasks.matching { it.name.startsWith("merge") && it.name.endsWith("JniLibFolders") }.configureEach {
    dependsOn(":shared:mirrorAndroid")
}

// The shared code's tests (its engine, protocol and session) count as this app's.
tasks.matching { it.name == "testDebugUnitTest" }.configureEach {
    dependsOn(":shared:testAndroidHostTest")
}
