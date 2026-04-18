param(
    [ValidateSet("Debug", "Release", "RelWithDebInfo", "MinSizeRel")]
    [string]$Config = "Release",
    [switch]$CleanFirst
)

$preferredCmake = Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin\cmake.exe"

if (Test-Path $preferredCmake) {
    $cmakeExe = $preferredCmake
}
else {
    $cmakeCmd = Get-Command cmake -ErrorAction SilentlyContinue
    if (-not $cmakeCmd) {
        throw "cmake not found. Install CMake or adjust build_cpp.ps1 preferred path."
    }
    $cmakeExe = $cmakeCmd.Source
}

& $cmakeExe -S cpp -B cpp/build
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$buildArgs = @("--build", "cpp/build", "--config", $Config)
if ($CleanFirst) {
    $buildArgs += "--clean-first"
}

& $cmakeExe @buildArgs
exit $LASTEXITCODE
