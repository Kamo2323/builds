<#
EYES DOWN build script. Run from any folder.

  powershell -File tools\build.ps1              compile the editor module, build content, package
  powershell -File tools\build.ps1 -Step code   only compile C++
  powershell -File tools\build.ps1 -Step content
  powershell -File tools\build.ps1 -Step package
  powershell -File tools\build.ps1 -Step test   route test, screenshots and benchmark on the packaged build
  powershell -File tools\build.ps1 -Step assets regenerate meshes and layout with Blender
#>
param(
    [ValidateSet("all", "assets", "code", "content", "package", "test")] [string]$Step = "all",
    [string]$Engine = ""
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Project = Join-Path $Root "EyesDown\EyesDown.uproject"
$Logs = Join-Path $Root "out\logs"
$Package = Join-Path $Root "out\Windows"
$Blender = if ($env:BLENDER) { $env:BLENDER } else { "blender" }
New-Item -ItemType Directory -Force $Logs | Out-Null

function Find-Engine {
    if ($Engine) { return $Engine }
    $found = @()
    $dat = "$env:ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat"
    if (Test-Path $dat) {
        (Get-Content $dat -Raw | ConvertFrom-Json).InstallationList |
            Where-Object { $_.AppName -like "UE_5*" } | ForEach-Object { $found += $_.InstallLocation }
    }
    foreach ($base in "$env:ProgramFiles\Epic Games", "$env:SystemDrive\Epic Games") {
        if (Test-Path $base) { Get-ChildItem $base -Directory -Filter "UE_5*" | ForEach-Object { $found += $_.FullName } }
    }
    $good = $found | Where-Object { Test-Path (Join-Path $_ "Engine\Binaries\Win64\UnrealEditor-Cmd.exe") } | Sort-Object -Descending
    if (-not $good) { throw "Unreal Engine 5 is not installed. Install it from the Epic Games Launcher, then run this again." }
    return @($good)[0]
}

# UnrealBuildTool needs a .NET Framework SDK folder to plan an editor build. Without one,
# point this process only at the placeholder in tools\sdkstub (see the note inside it).
if (-not (Test-Path "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Microsoft SDKs\NETFXSDK") -and -not $env:UE_SDKS_ROOT) {
    $env:UE_SDKS_ROOT = Join-Path $PSScriptRoot "sdkstub"
    Write-Host "No .NET Framework SDK installed. Using the placeholder in tools\sdkstub for this process."
}

function Invoke-Logged([string]$Name, [string]$Exe, [string[]]$Arguments) {
    $log = Join-Path $Logs "$Name.log"
    Write-Host "== $Name  (log: $log)"
    $watch = [Diagnostics.Stopwatch]::StartNew()
    & $Exe @Arguments *> $log
    $code = $LASTEXITCODE
    Write-Host ("== {0} finished in {1:N0} s with exit code {2}" -f $Name, $watch.Elapsed.TotalSeconds, $code)
    if ($code -ne 0) {
        Select-String -Path $log -Pattern "error|Error:" | Select-Object -First 30 | ForEach-Object { Write-Host $_.Line }
        throw "$Name failed"
    }
}

function Step-Assets {
    $env:PYTHONDONTWRITEBYTECODE = "1"
    Invoke-Logged "blender_district" $Blender @("-b", "--factory-startup", "--python", (Join-Path $Root "tools\bl\build_all.py"))
    Invoke-Logged "blender_fx" $Blender @("-b", "--factory-startup", "--python", (Join-Path $Root "tools\bl\make_fx.py"))
}

function Copy-Layout {
    New-Item -ItemType Directory -Force (Join-Path $Root "EyesDown\Content\Data") | Out-Null
    Copy-Item (Join-Path $Root "source_assets\layout.json") (Join-Path $Root "EyesDown\Content\Data\layout.json") -Force
}

function Set-Association([string]$dir) {
    $version = Get-Content (Join-Path $dir "Engine\Build\Build.version") -Raw | ConvertFrom-Json
    $want = "$($version.MajorVersion).$($version.MinorVersion)"
    $text = Get-Content $Project -Raw
    $new = $text -replace '"EngineAssociation":\s*"[^"]*"', "`"EngineAssociation`": `"$want`""
    if ($new -ne $text) { [IO.File]::WriteAllText($Project, $new) }
    Write-Host "Engine $want at $dir"
}

function Step-Code([string]$dir) {
    Invoke-Logged "compile_editor" (Join-Path $dir "Engine\Build\BatchFiles\Build.bat") @(
        "EyesDownEditor", "Win64", "Development", "-Project=$Project", "-WaitMutex", "-NoHotReload")
}

function Step-Content([string]$dir) {
    Copy-Layout
    # Everything here is generated from source_assets. Unreal cannot delete and recreate an asset
    # under the same name in one session, so each build starts from an empty folder.
    $generated = Join-Path $Root "EyesDown\Content\EyesDown"
    if (Test-Path $generated) { Remove-Item -LiteralPath $generated -Recurse -Force }
    $script = (Join-Path $Root "tools\ue\run_all.py") -replace "\\", "/"
    Invoke-Logged "content" (Join-Path $dir "Engine\Binaries\Win64\UnrealEditor-Cmd.exe") @(
        $Project, "-run=pythonscript", "-script=$script", "-unattended", "-nop4", "-nosplash", "-stdout", "-FullStdOutLogOutput")
}

function Step-Package([string]$dir) {
    Copy-Layout
    Invoke-Logged "package" (Join-Path $dir "Engine\Build\BatchFiles\RunUAT.bat") @(
        "BuildCookRun", "-project=$Project", "-noP4", "-unattended", "-utf8output", "-platform=Win64",
        "-clientconfig=Development", "-build", "-cook", "-stage", "-pak", "-archive", "-archivedirectory=$Package",
        "-map=/Game/EyesDown/Maps/District", "-nodebuginfo")
}

function Step-Test {
    $exe = Get-ChildItem $Package -Recurse -Filter "EyesDown.exe" | Select-Object -First 1
    if (-not $exe) { throw "No packaged build in $Package" }
    $shots = Join-Path $Root "out\shots"
    $bench = Join-Path $Root "out\bench"
    New-Item -ItemType Directory -Force $shots, $bench | Out-Null
    $window = @("-windowed", "-ResX=1920", "-ResY=1080", "-unattended", "-nosplash", "-log")
    $runs = @(
        @{ Name = "route"; Args = @("-EDRoute") },
        @{ Name = "shots"; Args = @("-EDShots=$shots") },
        @{ Name = "bench_cold"; Args = @("-EDBench=$bench\cold.csv", "-EDFps=0") },
        @{ Name = "bench_warm"; Args = @("-EDBench=$bench\warm.csv", "-EDFps=0") }
    )
    foreach ($run in $runs) {
        $log = Join-Path $Logs "$($run.Name).log"
        $p = Start-Process $exe.FullName -ArgumentList ($window + $run.Args + @("-abslog=$log")) -PassThru
        if (-not $p.WaitForExit(900000)) { Stop-Process -Id $p.Id -Force; throw "$($run.Name) did not finish in 15 minutes" }
        Write-Host "== $($run.Name) exit code $($p.ExitCode)  (log: $log)"
    }
    Get-ChildItem $Package -Recurse -Filter "route_report.txt" | Select-Object -First 1 | ForEach-Object { Get-Content $_.FullName }
}

if ($Step -eq "assets") { Step-Assets; return }
if ($Step -eq "test") { Step-Test; return }
$dir = Find-Engine
Set-Association $dir
if ($Step -eq "all" -or $Step -eq "code") { Step-Code $dir }
if ($Step -eq "all" -or $Step -eq "content") { Step-Content $dir }
if ($Step -eq "all" -or $Step -eq "package") { Step-Package $dir }
