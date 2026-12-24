plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

// IsmaVibe Rebel Edition for Android TV, tablets and phones. Two ways to use it:
//  - Console of a PC: finds the PC running IsmaVibe + Pear Desktop on the home
//    network and shows its console.
//  - On this device: runs the IsmaVibe server inside the app (Chaquopy) and drives
//    the YouTube Music app on the same phone or tablet (needs Premium).
// The Python server lives at the repo root (../../vibedeck); copy it into the build.
val syncVibedeck by tasks.registering(Sync::class) {
    from(rootDir.parentFile.resolve("vibedeck")) {
        exclude("**/__pycache__/**", "**/*.pyc")
    }
    into(layout.buildDirectory.dir("vdpy/vibedeck"))
}
tasks.named("preBuild") { dependsOn(syncVibedeck) }
// Chaquopy's Python tasks read build/vdpy, so they must run after the sync.
tasks.matching { it.name.contains("Python") }.configureEach { dependsOn(syncVibedeck) }
android {
    namespace = "io.github.latchdrift.vibedeckrebel"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.latchdrift.vibedeckrebel"
        minSdk = 26
        targetSdk = 36
        versionCode = 18
        versionName = "0.7.1-beta.1"
        ndk {
            // 64-bit phones/tablets plus 32-bit ARM, which most Android TVs run
            // (Chaquopy ships 32-bit ARM only up to Python 3.11)
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }
    }

    // Release signing comes from environment variables (set by GitHub Actions
    // from repository secrets). Without them the release build stays unsigned.
    val ksPath = System.getenv("VD_KEYSTORE_PATH")
    signingConfigs {
        if (!ksPath.isNullOrBlank()) {
            create("release") {
                storeFile = file(ksPath)
                storePassword = System.getenv("VD_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("VD_KEY_ALIAS") ?: "vibedeck"
                keyPassword = System.getenv("VD_KEY_PASSWORD") ?: System.getenv("VD_KEYSTORE_PASSWORD")
                storeType = "pkcs12"
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (!ksPath.isNullOrBlank()) signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    dependenciesInfo {
        includeInApk = false
        includeInBundle = false
    }
}

chaquopy {
    defaultConfig {
        version = "3.11"
        pip {
            install("requests>=2.28")
            install("ytmusicapi>=1.10")
        }
    }
    sourceSets {
        getByName("main") {
            srcDir("build/vdpy")
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.appcompat:appcompat:1.7.1")
}
