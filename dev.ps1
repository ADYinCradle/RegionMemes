# Run the repository's Gradle wrapper with the game's JDK 25.
$ErrorActionPreference = 'Stop'
$candidates = @($env:JAVA_HOME)
if ($env:APPDATA) { $candidates += Join-Path $env:APPDATA '.minecraft/runtime/java-runtime-epsilon' }
$javac = Get-Command javac -ErrorAction SilentlyContinue
if ($javac) { $candidates += Split-Path (Split-Path $javac.Source) }
$jdk = $candidates | Where-Object {
    $_ -and (Test-Path -LiteralPath (Join-Path $_ 'bin/javac.exe')) -and
    (Select-String -LiteralPath (Join-Path $_ 'release') -Pattern '^JAVA_VERSION="25([.+-]|")' -Quiet)
} | Select-Object -First 1
if (!$jdk) { throw 'Set JAVA_HOME to a JDK 25 installation.' }

$oldJava = $env:JAVA_HOME
$oldGradle = $env:GRADLE_USER_HOME
Push-Location $PSScriptRoot
try {
    $env:JAVA_HOME = $jdk
    if (!$oldGradle) { $env:GRADLE_USER_HOME = Join-Path $PSScriptRoot '.gradle-user-home' }
    $wrapper = Join-Path $PSScriptRoot 'gradlew.bat'
    if ($args.Count -eq 1 -and $args[0] -in @('build', 'clientTest')) {
        foreach ($module in @('region-meme', 'beatjap')) {
            & $wrapper -p $module build
            if ($LASTEXITCODE) { exit $LASTEXITCODE }
        }
        $verify = if ($args[0] -eq 'clientTest') { 'runClientCheck' } else { 'runGameTestServer' }
        & $wrapper -p tools/verification $verify
    } else {
        & $wrapper @args
    }
    exit $LASTEXITCODE
} finally {
    $env:JAVA_HOME = $oldJava
    $env:GRADLE_USER_HOME = $oldGradle
    Pop-Location
}
