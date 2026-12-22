plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// The TV/tablet console for VibeDeck Rebel Edition. No server inside: Pear
// Desktop only runs on a PC, so the app finds the PC running VibeDeck on the
// home network and shows its console. Small, and fine on 32-bit TVs.
android {
    namespace = "io.github.latchdrift.vibedeckrebel"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.latchdrift.vibedeckrebel"
        minSdk = 26
        targetSdk = 36
        versionCode = 10
        versionName = "0.6.1"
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

dependencies {
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.appcompat:appcompat:1.7.1")
}
