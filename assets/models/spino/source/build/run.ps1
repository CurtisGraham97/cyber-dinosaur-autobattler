param([string]$Steps='build,rig,render', [string]$Views='rest_side_tex', [string]$Size='2048', [int]$Scale=60)
$d=$PSScriptRoot; $b='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; $sw=[Diagnostics.Stopwatch]::StartNew()
function B($py,$a){ & $b --background --factory-startup --python-exit-code 1 --python "$d\$py" -- @a | Select-String '^STEP|DIMEN|^CHK|Error|Traceback|line \d+, in'; if ($LASTEXITCODE -ne 0) { "FAILED $py"; exit 1 } }
if ($Steps -match 'build') { B 'spino_build.py' @("$d\spino_tex","$d\spino_model.blend",$Size,'_') }
if ($Steps -match 'rig') { B 'spino_rig.py' @("$d\spino_rig.blend") }
if ($Steps -match 'render') { foreach ($v in $Views.Split(',')) { Remove-Item "$d\$v.png" -ErrorAction SilentlyContinue; B 'spino_render.py' @("$d\$v.png","$d\x.blend","$Scale",$v); "$v $(Test-Path "$d\$v.png")" } }
if ($Steps -match "anim") { $env:SAVE="$d\spino_rigged.blend"; B "spino_render.py" @("$d\x.png","$d\x.blend","100","rest_three_tex"); $env:SAVE=""; B "spino_anim.py" @("$d\spino_rigged.blend","$d\spino_anim.blend") }
if ($Steps -match "glb") { B "dino_export.py" @("$d\spino_anim.blend","$d\spino_tex","$d\spino.glb") }
if ($Steps -match "sheet") { $env:ZOOM="1.25"; $env:TGT="-1.1,0,2.4"; B "dino_sheet.py" @("$d\spino_anim.blend","walk|0,6,12,18,24,30|$d\s_walk.png|side","attack|6,11,15,18,24,36|$d\s_attack.png|three","death|6,21,27,33,42,66|$d\s_death.png|three","shoot|0,9,11,14,20,30|$d\s_shoot.png|three","hit|0,3,6,9,11,18|$d\s_hit.png|three","idle|0,15,30,45,60,75|$d\s_idle.png|three") }
"t $([int]$sw.Elapsed.TotalSeconds)"
