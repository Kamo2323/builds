$ErrorActionPreference='Stop'
$env:TMP=(Resolve-Path work).Path
$env:TEMP=$env:TMP
python flight.py
if ($LASTEXITCODE) {exit $LASTEXITCODE}
nvidia-smi --query-gpu=name,memory.used,utilization.gpu --format=csv
& .\work\blender-5.3.1-windows-x64\blender.exe -b --factory-startup --python-exit-code 1 -P render.py -- @args
exit $LASTEXITCODE
