param(
    [Parameter(Mandatory=$true)]
    [string] $OutputPath,
    [switch] $OfflineSimulation
)

$ErrorActionPreference = 'Stop'
$package = $PSScriptRoot
$sdkVersion = (& dotnet --version).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Unable to identify the .NET SDK.' }
$dotnetRoot = Split-Path (Get-Command dotnet).Source
$compiler = Join-Path $dotnetRoot "sdk\$sdkVersion\Roslyn\bincore\csc.dll"
if (!(Test-Path -LiteralPath $compiler)) { throw "Compiler not found: $compiler" }
$output = [IO.Path]::GetFullPath($OutputPath)
if (Test-Path -LiteralPath $output) { throw "Refusing to overwrite: $output" }
if (!(Test-Path -LiteralPath (Split-Path $output))) { throw 'Output directory must already exist.' }

$framework = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319'
$names = 'mscorlib','netstandard','System','System.Configuration','System.Core',
    'System.Drawing','System.Numerics','System.Data','System.Windows.Forms','System.Xml',
    'System.Xml.Linq','System.Net.Http','System.Deployment','Microsoft.CSharp','System.Data.DataSetExtensions'
$references = @($names | ForEach-Object { '-reference:' + (Join-Path $framework "$_.dll") })
$references += @(Get-ChildItem -LiteralPath $package -Filter '*.dll' -File |
    Where-Object Name -NotMatch 'resources.dll|configurationmanager|system.io.ports|system.codedom' |
    ForEach-Object { '-reference:' + $_.FullName })
$sources = @(Get-ChildItem -LiteralPath (Join-Path $package 'Source') -Filter '*.cs' -File |
    Sort-Object Name | ForEach-Object { $_.FullName })
$options = @('-nologo', '-noconfig', '-nostdlib+', '-target:winexe', '-langversion:latest',
    '-nowarn:CS8632,CS1998', "-out:$output")
if ($OfflineSimulation) { $options += '-define:OFFLINE_SIMULATION' }
& dotnet $compiler @options @references @sources
if ($LASTEXITCODE -ne 0) { throw "UI compiler failed with exit code $LASTEXITCODE." }
Write-Output "Built $output (offline simulation: $OfflineSimulation)"
