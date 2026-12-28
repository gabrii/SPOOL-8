import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kmp.library)
    alias(libs.plugins.compose.multiplatform)
    alias(libs.plugins.kotlin.compose)
}

// What every LOOM-8 Control app shares: the engine, the protocol, the session and the screens.
// Android's app is ../android/app, the iPhone's ../ios.
kotlin {
    android {
        namespace = "com.example.loom8control.shared"
        compileSdk { version = release(37) { minorApiLevel = 1 } }
        minSdk = 30
        androidResources { enable = true }
        compilerOptions { jvmTarget = JvmTarget.JVM_11 }
        withHostTest {}
    }

    listOf(iosArm64(), iosSimulatorArm64()).forEach {
        it.binaries.framework {
            baseName = "LoomShared"
            isStatic = true
            binaryOption("bundleId", "com.example.loom8control.shared")
        }
    }

    sourceSets {
        commonMain.dependencies {
            api(libs.compose.runtime)
            api(libs.compose.foundation)
            api(libs.compose.material3)
            api(libs.compose.ui)
            api(libs.compose.ui.tooling.preview)
            implementation(libs.navigationevent.compose)
            implementation(libs.compose.resources)
            api(libs.kotlinx.coroutines.core)
        }
        commonTest.dependencies {
            implementation(kotlin("test"))
        }
    }
}

compose.resources {
    packageOfResClass = "com.example.loom8control.resources"
}
