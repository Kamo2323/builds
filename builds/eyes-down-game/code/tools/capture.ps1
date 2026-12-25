# Records one uncut take of the packaged game with its own sound.
#   powershell -ExecutionPolicy Bypass -File tools\capture.ps1
#   add -Again to rebuild the video from the last recording without opening the game
# The game plays the take itself (-EDClip). ffmpeg captures only the game's own window, never the desktop.
param(
	[string]$Out = "out\captures",
	[string]$Exe = "",
	[int]$Width = 1920,
	[int]$Height = 1080,
	[int]$Fps = 60,
	[string]$Name = "eyesdown_gameplay",
	[int]$Scale = 0,  # fixed render resolution in percent; 0 leaves the game's own dynamic resolution on
	# the recorded sound runs this far behind the picture (measured on the pulse and release effects)
	[double]$SoundLag = 0.1,
	[switch]$Again
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# Several ffmpeg copies can be installed. Only take one that has the window capture source.
$candidates = @(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\ffmpeg.exe" -ErrorAction SilentlyContinue |
	Select-Object -ExpandProperty FullName) + @(Get-Command ffmpeg -All -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source)
$ffmpeg = $candidates | Where-Object { $_ -and ((& $_ -hide_banner -filters 2>&1) -match '\bgfxcapture\b') } | Select-Object -First 1
if (-not $ffmpeg) { throw "No ffmpeg with the gfxcapture source found (ffmpeg 8 or newer)." }
if (-not $Exe) { $Exe = Join-Path $root "out\Windows\Windows\EyesDown.exe" }
if (-not (Test-Path $Exe)) {
	$Exe = Get-ChildItem (Join-Path $root "out\Windows") -Recurse -Filter EyesDown.exe -ErrorAction SilentlyContinue |
		Sort-Object { $_.FullName.Length } | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $Exe) { throw "No packaged build under out\Windows. Run tools\build.ps1 -Step package first." }

$dir = Join-Path $root $Out
New-Item -ItemType Directory -Force $dir | Out-Null
Remove-Item (Join-Path $dir "$Name.mp4") -ErrorAction SilentlyContinue

if (-not $Again) {
	foreach ($f in 'raw.mp4', 'sound.wav', 'frames.csv') { Remove-Item (Join-Path $dir $f) -ErrorAction SilentlyContinue }

	$fixed = if ($Scale) { " -EDScale=$Scale" } else { "" }
	Start-Process $Exe -ArgumentList "-windowed -ResX=$Width -ResY=$Height -unattended -nosplash -EDFps=$Fps$fixed -EDClip=`"$dir`""

	# Wait for the window that belongs to this build.
	$deadline = (Get-Date).AddMinutes(3)
	do {
		Start-Sleep -Milliseconds 250
		$game = Get-Process -Name EyesDown -ErrorAction SilentlyContinue |
			Where-Object { $_.MainWindowHandle -ne 0 -and $_.Path -like "$root*" } | Select-Object -First 1
	} until ($game -or (Get-Date) -gt $deadline)
	if (-not $game) { throw "The game window did not appear." }

	$psi = New-Object System.Diagnostics.ProcessStartInfo
	$psi.FileName = $ffmpeg
	# Ask for up to 240 frames a second so every frame the game shows is picked up, and keep each frame's own time.
	# Forcing an even 60 here repeats some frames and drops others, which shows as a stutter in camera pans.
	$psi.Arguments = "-y -hide_banner -loglevel warning -filter_complex `"gfxcapture=hwnd=$($game.MainWindowHandle):capture_cursor=0:max_framerate=240,hwdownload,format=bgra`" -c:v h264_nvenc -preset p5 -rc vbr -cq 18 -b:v 0 -pix_fmt yuv420p -fps_mode passthrough -video_track_timescale 90000 `"$dir\raw.mp4`""
	$psi.UseShellExecute = $false
	$psi.RedirectStandardInput = $true
	$recorder = [System.Diagnostics.Process]::Start($psi)

	if (-not $game.WaitForExit(240000)) { $game.Kill(); Write-Warning "The game did not quit by itself." }
	if (-not $recorder.HasExited) { $recorder.StandardInput.Write('q') }
	if (-not $recorder.WaitForExit(30000)) { $recorder.Kill() }

	if (-not (Test-Path "$dir\raw.mp4")) { throw "No video was captured." }
	if (-not (Test-Path "$dir\sound.wav")) { throw "The game did not write its sound recording." }
}

# The first white frame marks where the sound recording started.
Push-Location $dir
try {
	$ErrorActionPreference = 'Continue'
	& $ffmpeg -hide_banner -loglevel error -i raw.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=yavg.txt" -fps_mode passthrough -enc_time_base 1/90000 -f null -
	$mark = $null
	$time = 0.0
	foreach ($line in Get-Content yavg.txt) {
		if ($line -match 'pts_time:([0-9.]+)') { $time = [double]$Matches[1] }
		elseif ($line -match 'YAVG=([0-9.]+)' -and [double]$Matches[1] -gt 225) { $mark = $time; break }
	}
	if ($null -eq $mark) { throw "The sync flash is not in the capture." }
	$skip = 0.2
	$from = $mark + $skip
	$inv = [Globalization.CultureInfo]::InvariantCulture
	"sync flash at $mark s"
	# The recorder stamps frames unevenly (several milliseconds either way) even while the game is steady.
	# Give each block of 60 frames an even pace that follows the recorded times, so the sound stays in step.
	$probe = Join-Path (Split-Path $ffmpeg -Parent) "ffprobe.exe"
	$at = @(& $probe -v error -select_streams v:0 -show_entries packet=pts_time -of csv=p=0 raw.mp4 |
		ForEach-Object { [double]::Parse($_.Trim(',', ' '), $inv) - $from } | Where-Object { $_ -ge 0 } | Sort-Object)
	$step = ($at[-1] - $at[0]) / ($at.Count - 1)
	$blocks = [int][math]::Ceiling($at.Count / 60)
	$knot = @(for ($k = 0; $k -le $blocks; $k++) {
		$c = 60 * $k
		$lo = [math]::Max(0, [math]::Min($c - 30, $at.Count - 31)); $hi = [math]::Min($at.Count - 1, [math]::Max($c + 30, 30))
		$sum = 0.0; for ($i = $lo; $i -le $hi; $i++) { $sum += $at[$i] - ($i - $c) * $step }
		[math]::Max(0.0, $sum / ($hi - $lo + 1))
	})
	$terms = for ($k = 0; $k -lt $blocks; $k++) {
		[string]::Format($inv, "gte(N,{0})*lt(N,{1})*({2:F6}+(N-{0})*{3:F8})", 60 * $k, 60 * $k + 60, $knot[$k], ($knot[$k + 1] - $knot[$k]) / 60)
	}
	Set-Content pace.txt ("trim=start=" + $from.ToString($inv) + ",setpts='(" + ($terms -join '+') + ")/TB'") -Encoding ascii
	$moved = @(for ($i = 0; $i -lt $at.Count; $i++) {
		$k = [math]::Floor($i / 60); [math]::Abs($knot[$k] + ($i - 60 * $k) * ($knot[$k + 1] - $knot[$k]) / 60 - $at[$i]) * 1000 }) | Sort-Object
	"frame times evened out: moved p50 {0:N1} ms, p99 {1:N1} ms, max {2:N1} ms" -f $moved[[int]($moved.Count * 0.5)], $moved[[int]($moved.Count * 0.99)], $moved[-1]
	& $ffmpeg -y -hide_banner -loglevel error -i raw.mp4 -ss ($skip + $SoundLag).ToString($inv) -i sound.wav -map 0:v -map 1:a -/filter:v pace.txt -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -fps_mode passthrough -enc_time_base 1/90000 -video_track_timescale 90000 -c:a aac -b:a 192k -movflags +faststart -shortest "$Name.mp4"
	"sound level:"
	& $ffmpeg -hide_banner -i sound.wav -af volumedetect -f null - 2>&1 | Select-String -Pattern 'mean_volume|max_volume|Duration'
}
finally { Pop-Location }
# How the game itself ran during the take, from the times it wrote frame by frame.
if (Test-Path "$dir\frames.csv") {
	$ms = Import-Csv "$dir\frames.csv" | ForEach-Object { [double]::Parse($_.frame_ms, [Globalization.CultureInfo]::InvariantCulture) } | Sort-Object
	$at = { param($p) $ms[[int][math]::Min($ms.Count - 1, [math]::Floor($p * $ms.Count))] }
	$late = @($ms | Where-Object { $_ -gt 1500.0 / $Fps }).Count
	"game frames {0}: p50 {1:N1} ms, p95 {2:N1} ms, p99 {3:N1} ms, max {4:N1} ms, {5} late (over {6:N1} ms)" -f $ms.Count, (& $at 0.5), (& $at 0.95), (& $at 0.99), $ms[-1], $late, (1500.0 / $Fps)
}
# Time between the video's own frames. A long gap is a moment where the picture stood still.
$probe = Join-Path (Split-Path $ffmpeg -Parent) "ffprobe.exe"
$t = & $probe -v error -select_streams v:0 -show_entries packet=pts_time -of csv=p=0 "$dir\$Name.mp4" |
	ForEach-Object { [double]::Parse($_.Trim(',', ' '), [Globalization.CultureInfo]::InvariantCulture) } | Sort-Object
$gap = @(for ($i = 1; $i -lt $t.Count; $i++) { ($t[$i] - $t[$i - 1]) * 1000.0 }) | Sort-Object
"video frames {0} over {1:N1} s: gap p50 {2:N1} ms, p99 {3:N1} ms, max {4:N1} ms, {5} longer than {6:N1} ms" -f `
	$t.Count, ($t[-1] - $t[0]), $gap[[int]($gap.Count * 0.5)], $gap[[int]($gap.Count * 0.99)], $gap[-1], @($gap | Where-Object { $_ -gt 1500.0 / $Fps }).Count, (1500.0 / $Fps)
Get-Item "$dir\$Name.mp4" | ForEach-Object { "{0}  {1:N1} MB" -f $_.FullName, ($_.Length / 1MB) }
