@echo off
setlocal
echo OpenPort USB-only version check. Disconnect OBD and close PCM Hammer.
choice /M "Is OBD disconnected and the adapter connected only by USB"
if errorlevel 2 exit /b
set "PROBE_FILE=%~f0"
for %%P in (auto COM5) do (
 set "OPENPORT_DEVICE=%%P"
 powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if($env:OPENPORT_DEVICE -eq 'auto'){$env:OPENPORT_DEVICE=$null}; if((Get-FileHash 'C:\Program Files\openport-j2534-0.5.0\openport-x64.dll').Hash -ne 'B81BA85CCA9F9B7779F6398AEE9A091F8847A1C06217AC786FF9CFF36780AA3F'){throw 'Unexpected DLL'}; if(-not (Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -like 'USB\VID_0403&PID_CC4D\*' -and $_.FriendlyName -like '*(COM5)*' -and $_.Status -eq 'OK'})){throw 'OpenPort not ready on COM5'}; Add-Type -TypeDefinition ((Get-Content -LiteralPath $env:PROBE_FILE -Raw) -split 'REM SOURCESTART\r?\n')[-1]; [Probe]::Main()"
)
pause
exit /b
REM SOURCESTART
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Probe {
 const string dll=@"C:\Program Files\openport-j2534-0.5.0\openport-x64.dll";
 [DllImport(dll)] static extern int PassThruOpen(IntPtr name,out uint id);
 [DllImport(dll)] static extern int PassThruReadVersion(uint id,StringBuilder fw,StringBuilder dllver,StringBuilder api);
 [DllImport(dll)] static extern int PassThruClose(uint id);
 [DllImport(dll)] static extern int PassThruGetLastError(StringBuilder msg);
 static bool Check(string op,int rc){
 Console.WriteLine("{0} = {1}",op,rc);
 if(rc==0)return true;
 var msg=new StringBuilder(512);PassThruGetLastError(msg);Console.WriteLine(msg);return false;}
 public static void Main(){
 Console.WriteLine(Environment.GetEnvironmentVariable("OPENPORT_DEVICE")??"auto");
 uint id;if(!Check("Open",PassThruOpen(IntPtr.Zero,out id)))return;
 try{var f=new StringBuilder(512);var d=new StringBuilder(512);var a=new StringBuilder(512);
 if(Check("Version",PassThruReadVersion(id,f,d,a)))Console.WriteLine("FW {0} DLL {1} API {2}",f,d,a);}
 finally{Check("Close",PassThruClose(id));}}
}

