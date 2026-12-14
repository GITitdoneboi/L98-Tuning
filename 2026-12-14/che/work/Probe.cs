using System;
using System.Runtime.InteropServices;
using System.Text;
class Probe {
 const string dll=@"C:\Program Files\openport-j2534-0.5.0\openport-x64.dll";
 [DllImport(dll)] static extern int PassThruOpen(IntPtr name,out uint id);
 [DllImport(dll)] static extern int PassThruReadVersion(uint id,StringBuilder fw,StringBuilder dllver,StringBuilder api);
 [DllImport(dll)] static extern int PassThruClose(uint id);
 [DllImport(dll)] static extern int PassThruGetLastError(StringBuilder msg);
 static bool Check(string op,int rc){
 Console.WriteLine("{0} = {1}",op,rc);
 if(rc==0)return true;
 var msg=new StringBuilder(512);PassThruGetLastError(msg);Console.WriteLine(msg);return false;}
 static void Main(){
 Console.WriteLine(Environment.GetEnvironmentVariable("OPENPORT_DEVICE")??"auto");
 uint id;if(!Check("Open",PassThruOpen(IntPtr.Zero,out id)))return;
 try{var f=new StringBuilder(512);var d=new StringBuilder(512);var a=new StringBuilder(512);
 if(Check("Version",PassThruReadVersion(id,f,d,a)))Console.WriteLine("FW {0} DLL {1} API {2}",f,d,a);}
 finally{Check("Close",PassThruClose(id));}}
}
