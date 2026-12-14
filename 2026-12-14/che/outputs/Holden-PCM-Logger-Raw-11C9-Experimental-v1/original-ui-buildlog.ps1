$ErrorActionPreference="Stop"
$fw="$env:windir\Microsoft.NET\Framework64\v4.0.30319"
$src="$pwd\work\src\UI\WindowsForms\PcmLogger"
$stage="$pwd\work\stage"
$asm=[Microsoft.CodeAnalysis.MetadataReference]
$refs=foreach($n in 'mscorlib','netstandard','System','System.Configuration','System.Core','System.Drawing','System.Numerics','System.Data','System.Windows.Forms','System.Xml','System.Xml.Linq','System.Net.Http','System.Deployment','Microsoft.CSharp','System.Data.DataSetExtensions'){ $asm::CreateFromFile("$fw\$n.dll") }
$refs+=Get-ChildItem "$stage\*.dll" |Where-Object Name -NotMatch 'resources.dll|configurationmanager|system.io.ports|system.codedom'|ForEach-Object {$asm::CreateFromFile($_.FullName)}
$trees=foreach($f in (Get-ChildItem $src -Recurse -Filter '*.cs')){
if($f.Name -eq 'MainForm.TroubleCodes.cs'){continue}
$code=[io.file]::ReadAllText($f.FullName).Replace('this.BuildTroubleCodesTab();','').Replace('this.tabs.TabPages.Add(this.troubleCodesTab);','')
$code=$code.Replace('this.troubleCodesTab,','').Replace('ThreadPool.QueueUserWorkItem(BackgroundInitialization);','this.NoDeviceSelected(); this.InstallIdleMarkers();').Replace('this.autoStartLogging.Checked = Configuration.Settings.AutoStartLogging;', 'this.autoStartLogging.Checked = false; this.autoStartLogging.Enabled = false;').Replace('string lastProfile = Configuration.Settings.LastProfile;', 'string lastProfile = Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Holden-Idle.LogProfile");').Replace('this.osid = pcm.Osid;', 'if(pcm.Osid != 12624402){ this.AddUserMessage("Stopped. Expected OS 12624402."); return; } this.osid = pcm.Osid;').Replace('logDirectory = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);','logDirectory = Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Logs"); Directory.CreateDirectory(logDirectory);')
$code=$code.Replace('this.LoadLastDashboard();','').Replace('this.database.ListParametersForConnection(osid, ParameterSources.PcmConnection))','this.database.ListParametersForConnection(osid, ParameterSources.PcmConnection).Where(p => new[]{"EngineSpeed","IgnitionTiming","DesiredIdleSpeed","ECTSensor","VehicleSpeedSensor"}.Contains(p.Id)))')
[IO.File]::WriteAllText("$stage\Source\$($f.Name)",$code)
[Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($code,$null,$f.Name)
}
$opts=[Microsoft.CodeAnalysis.CSharp.CSharpCompilationOptions]::new([Microsoft.CodeAnalysis.OutputKind]::WindowsApplication)
$c=[Microsoft.CodeAnalysis.CSharp.CSharpCompilation]::Create('PcmLogger',[Microsoft.CodeAnalysis.SyntaxTree[]]$trees,[Microsoft.CodeAnalysis.MetadataReference[]]$refs,$opts)
$stream=[IO.MemoryStream]::new()
$r=$c.Emit($stream)
if($r.Success){[io.file]::WriteAllBytes("$stage\PcmLogger.exe",$stream.ToArray());'Compiled'}else{$r.Diagnostics|Where-Object Severity -eq Error|Select-Object -First 12|ForEach-Object ToString}



