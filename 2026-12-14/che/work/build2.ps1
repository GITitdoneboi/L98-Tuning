$ErrorActionPreference='Stop'
$x=[xml](Get-Content outputs\*Research_v1.xdf -Raw)
$t=$x.XDFFORMAT.XDFTABLE
$x.XDFFORMAT.XDFHEADER.deftitle='E38 OS 12624402 - Idle research v2 - OFFLINE ONLY'
$x.XDFFORMAT.XDFHEADER.description='14 December 2026. Modified LSxHunter v1.2, GPLv3. Seven additional spark curves. Physical units inferred. See validation notes. No checksum repair.'
$b=[IO.File]::ReadAllBytes((Get-Item outputs\E38-Read1\*.bin).FullName)
$b2=[IO.File]::ReadAllBytes((Get-Item outputs\E38-Read2\*.bin).FullName)
function Read-Word([int]$p){return 256*[int]$b[$p]+$b[$p+1]}
foreach($i in 30..33){
$a=$t[$i];$s=$i%2
$a.title+=" (selector $s)"
$a.description="Selector $s confirmed. Physical operating state unresolved. X/8 supported by shared speed signal and spark breakpoints. Indices shown. Other target constraints apply."
$a.XDFAXIS[2].units='rpm (inferred)'
}
$t[34].XDFAXIS[0].LABEL[32].SetAttribute('value','8191.75')
$t[34].description='RPM breakpoints from 0x1F6C70 at inferred X/8. Last breakpoint raw 65534. Load labels provisional. X/2 spark consistent with signed correction scale. Offline only.'
function Add-Curve([int]$id,[int]$p,$name,$note){
$n=Read-Word $p
if($n -notin 17,33){throw 'Header'}
$a=$t[30].CloneNode($true)
$a.uniqueid='0x'+$id.ToString('X');$a.title="[Research] $name"
$a.description="$note Input is error magnitude. End label is the nominal saturation boundary. Units inferred. Offline only."
$u,$v,$z=$a.XDFAXIS
$u.indexcount=[string]$n
$u.units=if($n -eq 17){'speed excess rpm (est.)'}else{'processed error rpm (est.)'}
$step=if($n -eq 17){64}else{16}
foreach($i in 0..($n-1)){
if($i -ge 17){$l=$u.LABEL[0].CloneNode($true);$l.SetAttribute('index',[string]$i);[void]$u.InsertBefore($l,$u.SelectSingleNode('MATH'))}
$u.LABEL[$i].SetAttribute('value',[string]($step*$i))
}
$d=$z.EMBEDDEDDATA;$d.mmedaddress='0x'+($p+2).ToString('X');$d.mmedcolcount=[string]$n;$d.mmedtypeflags='0x01'
$z.units='deg (inferred)';$z.min='-256';$z.max='255.9921875';$z.MATH.equation='X/128';$z.decimalpl='4'
[void]$x.XDFFORMAT.AppendChild($a)
}
Add-Curve 37 0x1f9998 'Idle spark underspeed B (selector 1)' 'Nonnegative error. Lookup 0x17190C.'
Add-Curve 38 0x1f99dc 'Idle spark overspeed B (selector 1)' 'Negative error. Lookup 0x171944.'
Add-Curve 39 0x1f9a20 'Idle spark underspeed A (selector 0)' 'Nonnegative error. Lookup 0x171928.'
Add-Curve 40 0x1f9a64 'Idle spark overspeed A (selector 0)' 'Negative error. Lookup 0x171960.'
Add-Curve 41 0x1fa008 'Coast-path spark overspeed' 'Separate coast spark calculation at 0x1733A8. Negative error.'
Add-Curve 42 0x1fa04c 'Coast-path spark underspeed' 'Separate coast spark calculation at 0x173394. Nonnegative error.'
Add-Curve 43 0x1f9b28 'Alternate overspeed spark before multiplier' '0x17184C. Uses positive measured speed excess. Temperature multiplier follows. Not an additional term to sum with the four primary curves.'
$file="$pwd\outputs\E38_12624402_Idle_Research_v2.xdf"
$x.Save($file)
$x=[xml](Get-Content $file -Raw)
$items=$x.SelectNodes('//XDFTABLE|//XDFCONSTANT')
if(($items.uniqueid|Sort-Object -Unique).Count -ne 44){throw 'IDs'}
$orig=[xml](Get-Content outputs\*experimental.xdf -Raw)
foreach($o in $orig.SelectNodes('//XDFTABLE|//XDFCONSTANT')){if($o.OuterXml -cne ($items|Where-Object uniqueid -eq $o.uniqueid).OuterXml){throw $o.title}}
$used=@{}
$rows=foreach($a in $items){
$d=$a.SelectSingleNode('.//EMBEDDEDDATA');$p=[int]$d.mmedaddress;$w=[int]$d.mmedelementsizebits/8;$n=[Math]::Max(1,[int]$d.mmedrowcount*[int]$d.mmedcolcount)
if($p -lt 0x1c0000 -or $p+$n*$w -gt $b.Length){throw 'range'}
for($i=$p;$i -lt $p+$n*$w;$i++){if($used.ContainsKey($i)){throw "overlap $i"};$used[$i]=1;if($b[$i] -ne $b2[$i]){throw 'diff'}}
if([int]$a.uniqueid -ge 37){
$axis=$a.XDFAXIS[0]
if($axis.LABEL.Count -ne $n -or (Read-Word ($p-2)) -ne $n){throw 'dimension'}
for($j=0;$j -lt $n;$j++){$k=$p+2*$j;$raw=Read-Word $k;if($raw -ge 32768){$raw-=65536}
[pscustomobject]@{Table=$a.title;Offset=('0x{0:X}' -f $k);Index=$j;ErrorMagnitudeRPM_est=$axis.LABEL[$j].GetAttribute('value');RawSigned=$raw;Degrees_est=$raw/128}
}}}
$rows.Count;$rows|Export-Csv outputs\Idle-spark-v2.csv -NoTypeInformation
$rows|Where-Object Index -eq 2 |Format-Table Offset,ErrorMagnitudeRPM_est,Degrees_est
