param([string]$Ids,[int]$Max=3,[int]$Limit=280,[string]$S='tiers')
$a=$PSScriptRoot; $b='C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'; $env:ROOT='c:/Users/curti/Documents/cyber-dinosaur-autobattler-main/cyber-dinosaur-autobattler-main'; $sw=[Diagnostics.Stopwatch]::StartNew(); $q=@()
foreach($i in $Ids.Split(',')){ while(@($q | ? {-not $_.p.HasExited}).Count -ge $Max){Start-Sleep -Milliseconds 300}
 $p=Start-Process $b -ArgumentList @('--background','--factory-startup','--python-exit-code','1','--python',"$a\$S.py",'--',$i) -NoNewWindow -PassThru -RedirectStandardOutput "$a\${S}_$i.log" -RedirectStandardError "$a\${S}_$i.err"; $null=$p.Handle; $q+=[pscustomobject]@{i=$i;p=$p} }
foreach($x in $q){ $left=[int](($Limit-$sw.Elapsed.TotalSeconds)*1000); if($left -lt 1 -or -not $x.p.WaitForExit($left)){"$($x.i) TIMEOUT"; Stop-Process -Id $x.p.Id -ErrorAction SilentlyContinue; continue}
 if($x.p.ExitCode){"$($x.i) FAILED"; Get-Content "$a\${S}_$($x.i).err","$a\${S}_$($x.i).log" | Select-String 'Error|line \d+, in' | select -Last 6 | % Line}; Get-Content "$a\${S}_$($x.i).log" | Select-String '^CHK' | % Line }
"t $([int]$sw.Elapsed.TotalSeconds)"
