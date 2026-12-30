param([string]$Steps='build,rig,render',[string]$Size='2048',[int]$Scale=60,[string]$Jobs='rest|side,roar|three,roar|head')
$d=$PSScriptRoot; $b='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; $sw=[Diagnostics.Stopwatch]::StartNew()
function B($py,$a){ & $b --background --factory-startup --python-exit-code 1 --python "$d\$py" -- @a 2>$null | Select-String -CaseSensitive '^STEP|^CHK|Error|Traceback|line \d+, in'; if ($LASTEXITCODE -ne 0) { "FAILED $py"; exit 1 } }
if ($Steps -match 'build') { B 'mech_build.py' @("$d\tex","$d\model.blend",$Size,'_') }
if ($Steps -match 'rig') { B 'mech_rig.py' @("$d\tex","$d\model.blend","$d\mech_anim.blend") }
if ($Steps -match 'glb') { B 'dino_export.py' @("$d\mech_anim.blend","$d\tex","$d\trex_mech.glb") }
if ($Steps -match 'render') { B 'mech_render.py' (@("$d\mech_anim.blend","$Scale") + ($Jobs.Split(',') | % { "$_|$d\r_" + ($_ -replace '[|:]','_') + '.png' })) }
"t $([int]$sw.Elapsed.TotalSeconds)"
