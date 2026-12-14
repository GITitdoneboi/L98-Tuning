$a=[Reflection.Assembly]::ReflectionOnlyLoadFrom($env:PCMEXE)
foreach($name in $a.GetManifestResourceNames() -match '^costura\.(.+)\.dll\.compressed$'){
$lib=$name.Substring(8).Replace('.compressed','')
$s=$a.GetManifestResourceStream($name)
$d=[IO.Compression.DeflateStream]::new($s,[IO.Compression.CompressionMode]::Decompress)
$m=[IO.MemoryStream]::new();$d.CopyTo($m)
[IO.File]::WriteAllBytes("$pwd\work\stage\$lib",$m.ToArray())
}
