$a=[Reflection.Assembly]::ReflectionOnlyLoadFrom($env:PCMEXE)
foreach($lib in 'pcmlibrary','pcmlibrarywindowsapi','pcmlibrarywindowsforms'){
$s=$a.GetManifestResourceStream("costura.$lib.dll.compressed")
$d=[IO.Compression.DeflateStream]::new($s,[IO.Compression.CompressionMode]::Decompress)
$m=[IO.MemoryStream]::new();$d.CopyTo($m);$b=$m.ToArray()
[Reflection.Assembly]::ReflectionOnlyLoad($b).GetManifestResourceNames() | Where-Object {$_ -match 'kernel|bin|E38|resources$'} | Select-Object -First 20
[IO.File]::WriteAllBytes("$pwd\work\$lib.dll",$b)
foreach($i in 0,1){[regex]::Matches([Text.Encoding]::Unicode.GetString($b,$i,$b.Length-$i),'[ -~]{4,}') | ForEach-Object Value | Where-Object {$_ -match 'E38|kernel.*bin|kernel.*file|file.*kernel'} | Select-Object -First 24}
}
