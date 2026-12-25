# Runs the final render as its own process and keeps Windows from sleeping until it ends.
# The keep-awake request belongs to this process only; no power settings are changed.
Add-Type -Namespace Win32 -Name Power -MemberDefinition '[System.Runtime.InteropServices.DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[Win32.Power]::SetThreadExecutionState([uint32]2147483649) | Out-Null    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED

$root = Split-Path -Parent $PSScriptRoot
Set-Content -Path (Join-Path $root "frames\render.pid") -Value $PID -Encoding ascii
$bash = if ($env:GIT_BASH) { $env:GIT_BASH } else { "bash" }
$unix = "/" + $root.Substring(0, 1).ToLower() + $root.Substring(2).Replace("\", "/")
& $bash -lc "cd '$unix' && bash scripts/render_all.sh"

[Win32.Power]::SetThreadExecutionState([uint32]2147483648) | Out-Null    # release
