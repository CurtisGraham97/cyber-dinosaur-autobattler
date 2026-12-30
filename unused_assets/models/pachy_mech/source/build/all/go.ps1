param([string]$Ids,[string]$Steps='build,rig,render',[string]$Size='1024',[int]$Scale=50,[int]$Max=3,[string]$Jobs='idle:0|side,attack:18|head',[int]$Limit=280)
$a=$PSScriptRoot; $b='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; $env:MODELS='c:\Users\curti\Documents\cyber-dinosaur-autobattler-main\cyber-dinosaur-autobattler-main\assets\models'; $sw=[Diagnostics.Stopwatch]::StartNew()
foreach($st in $Steps.Split(',')){ $q=@()
 foreach($i in $Ids.Split(',')){
  $w="$a\$i"; New-Item -ItemType Directory -Force $w | Out-Null
  while(@($q | ? {-not $_.p.HasExited}).Count -ge $Max -and $sw.Elapsed.TotalSeconds -lt $Limit){Start-Sleep -Milliseconds 300}
  $g=switch($st){ 'build'{@("$a\build.py",'--',"$w\tex","$w\model.blend",$Size,$i)} 'rig'{@("$a\rig.py",'--',$i)} 'render'{@("$a\render.py",'--',$i,"$Scale")+@($Jobs.Split(',') | %{ $k=$_.Split('|'); "$_|$w\r_"+($k[0] -replace ':','_')+'_'+$k[1]+'.png' })} 'sheet'{@("$a\render.py",'--',$i,'50',"idle|x|$w\sheet.png|sheet")} 'mp4'{@("$a\render.py",'--',$i,'50',"walk|mp4|$w\walk.mp4|mp4","attack|mp4|$w\attack.mp4|mp4")} 'glb'{@("$a\..\dino_export.py",'--',"$w\anim.blend","$w\tex","$w\${i}_mech.glb")} }
  $p=Start-Process $b -ArgumentList (@('--background','--factory-startup','--python-exit-code','1','--python')+$g) -NoNewWindow -PassThru -RedirectStandardOutput "$w\$st.log" -RedirectStandardError "$w\$st.err"; $null=$p.Handle; $q+=[pscustomobject]@{i=$i;p=$p} }
 foreach($x in $q){ $left=[int](($Limit-$sw.Elapsed.TotalSeconds)*1000); if($left -lt 1 -or -not $x.p.WaitForExit($left)){ "$($x.i) $st TIMEOUT"; Stop-Process -Id $x.p.Id -ErrorAction SilentlyContinue; continue }
  if($x.p.ExitCode){ "$($x.i) $st FAILED"; Get-Content "$a\$($x.i)\$st.err","$a\$($x.i)\$st.log" | Select-String 'Error|line \d+, in' | select -Last 5 | % Line }
  else { Get-Content "$a\$($x.i)\$st.log" | Select-String '^CHK|STEP tris|STEP uv used' | % { "$($x.i) " + $_.Line } } } }
"t $([int]$sw.Elapsed.TotalSeconds)"
