param([string]$Id, [switch]$Build, [string]$Sheets = 'walk,attack,death', [string]$View = '-.4,6.4,1.25')
$s = $PSScriptRoot; $exe = 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; $o = "$s\$Id"; New-Item -ItemType Directory -Force "$o\tex","$o\sheets" | Out-Null; $sw = [Diagnostics.Stopwatch]::StartNew()
$bs = if ($Id -eq 'raptor') { 'build_utahraptor.py' } else { if(Test-Path "$s\build_$Id.py"){ "build_$Id.py" } else { "build_theropod.py" } }; $rs = if ($Id -eq 'raptor') { 'rig_utahraptor.py' } else { if(Test-Path "$s\rig_$Id.py"){ "rig_$Id.py" } else { "rig_theropod.py" } }
function Invoke-Blend($py, $a) { & $exe --background --factory-startup --python-exit-code 1 --python "$s\$py" -- @a | Select-String 'STEP|CHECK|Error|Trace|line \d|DIMENS' | Where-Object { $_ -notmatch 'Deprec' } | ForEach-Object Line; if ($LASTEXITCODE) { throw "$py failed" } }
if ($Build) { Invoke-Blend $bs @("$o\tex","$o\model.blend","2048",$(if($Id -eq 'raptor'){'rig'}else{$Id})); Invoke-Blend $rs @($Id,"$o\model.blend","$o\rig.blend") }
Invoke-Blend 'animate_export.py' @($Id,"$o\rig.blend","$o\tex","$o\anim.blend","$o\$Id.glb")
$v = $View.Split(','); Invoke-Blend 'check_glb.py' @("$o\$Id.glb","$o\sheets",$Sheets,$v[0],$v[1],$v[2]); "Elapsed $([int]$sw.Elapsed.TotalSeconds)s"
