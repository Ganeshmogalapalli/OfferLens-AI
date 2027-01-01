$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$bt = "$PSScriptRoot\tools\build\android-15"
$jdk = if ($env:JAVA_HOME) { Join-Path $env:JAVA_HOME "bin" } else { "C:\Program Files\Java\jdk-23\bin" }
$lib = "$PSScriptRoot\tools\platform\android-35\android.jar"
function Invoke-BuildStep($tool) {
    & $tool @args
    if ($LASTEXITCODE -ne 0) {throw "Failed: $tool"}
}
New-Item -ItemType Directory -Force obj,obj/classes,private | Out-Null
Invoke-BuildStep "$bt\aapt2.exe" compile --dir res -o obj/res.zip
Invoke-BuildStep "$bt\aapt2.exe" link -I $lib --manifest AndroidManifest.xml -o obj/base.apk obj/res.zip
Invoke-BuildStep "$jdk\javac.exe" -encoding UTF-8 --release 8 -classpath $lib -d obj/classes MainActivity.java
Invoke-BuildStep "$jdk\jar.exe" cf obj/app.jar -C obj/classes .
Invoke-BuildStep "$jdk\java.exe" -cp "$bt\lib\d8.jar" com.android.tools.r8.D8 --min-api 29 --lib $lib --output obj obj/app.jar
Push-Location obj
Invoke-BuildStep "$bt\aapt.exe" add base.apk classes.dex
Pop-Location

Invoke-BuildStep "$bt\zipalign.exe" -f 4 obj/base.apk obj/aligned.apk
if (!(Test-Path private/pass.dpapi)) {
    if (Test-Path private/release.p12) {throw "Existing signing key needs its original password."}
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    ConvertTo-SecureString ([Convert]::ToBase64String($bytes)) -AsPlainText -Force | ConvertFrom-SecureString | Set-Content private/pass.dpapi
}
$secret = Get-Content private/pass.dpapi | ConvertTo-SecureString
$env:OFFER_SIGN_PASS = [Net.NetworkCredential]::new("",$secret).Password
try {
    if (!(Test-Path private/release.p12)) {
        Invoke-BuildStep "$jdk\keytool.exe" -genkeypair -alias offerlens -keystore private/release.p12 -storetype PKCS12 "-storepass:env" OFFER_SIGN_PASS -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=OfferLens"
    }
    Invoke-BuildStep "$jdk\java.exe" -jar "$bt\lib\apksigner.jar" sign --ks private/release.p12 --ks-pass env:OFFER_SIGN_PASS --out OfferLens.apk obj/aligned.apk
} finally { $env:OFFER_SIGN_PASS=$null }
Invoke-BuildStep "$jdk\java.exe" -jar "$bt\lib\apksigner.jar" verify --verbose OfferLens.apk
Invoke-BuildStep "$bt\zipalign.exe" -c 4 OfferLens.apk
& "$bt\aapt.exe" dump badging OfferLens.apk | Select-String 'package:|sdkVersion|permission:|launchable-activity'


