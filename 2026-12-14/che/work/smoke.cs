using System;
using System.Linq;
using System.IO;
using System.Reflection;
using System.Windows.Forms;
using PcmHacking;
class Test{
[STAThread]static int Main(){try{
var dir=AppDomain.CurrentDomain.BaseDirectory;
var db=new ParameterDatabase(dir);db.LoadDatabase();
foreach(string f in Directory.GetFiles(dir,"*.LogProfile")){
var reader=new LogProfileReader(db,12624402,null);
var p=reader.Read(f);Console.WriteLine(Path.GetFileName(f)+" "+p.Columns.Count());
}
var form=(Form)Activator.CreateInstance(Assembly.LoadFrom(Path.Combine(dir,"PcmLogger.exe")).GetType("PcmHacking.MainForm"));
Console.WriteLine("Form constructed");
var t=form.GetType();
var settings=t.Assembly.GetType("PcmLogger.Properties.Settings");
var inst=settings.GetProperty("Default").GetValue(null,null);
settings.GetProperty("LogDirectory").SetValue(inst,Path.Combine(dir,"Logs"),null);
var flags=BindingFlags.Instance|BindingFlags.NonPublic;
System.Threading.SynchronizationContext.SetSynchronizationContext(new WindowsFormsSynchronizationContext());
t.GetMethod("MainForm_Load",flags).Invoke(form,new object[]{form,EventArgs.Empty});
Console.WriteLine("UI initialized");
t.GetField("osid",flags).SetValue(form,(uint)12624402);
t.GetMethod("FillParameterGrid",flags).Invoke(form,null);
t.GetMethod("FillBusParameterGrid",flags).Invoke(form,null);
t.GetMethod("OpenProfile",flags).Invoke(form,new object[]{Path.Combine(dir,"Holden-Idle.LogProfile")});
Console.WriteLine("loaded "+((LogProfile)t.GetField("currentProfile",flags).GetValue(form)).Columns.Count());
var profile=(LogProfile)t.GetField("currentProfile",flags).GetValue(form);
Console.WriteLine(string.Join(",",profile.Columns.Select(c=>c.Parameter.Id)));
if(profile.Columns.Count()!=5)throw new Exception("Unexpected selection");
var tabs=(TabControl)t.GetField("tabs",flags).GetValue(form);
var obs=tabs.TabPages.Cast<TabPage>().Single(p=>p.Text=="Idle observations");
t.GetField("recordingFileOpen",flags).SetValue(form,true);
t.GetField("recordedStartTime",flags).SetValue(form,DateTime.Now);
foreach(Button btn in obs.Controls[0].Controls.OfType<Button>())typeof(Button).GetMethod("OnClick",flags).Invoke(btn,new object[]{EventArgs.Empty});
Console.WriteLine("Markers OK");
return 0;}catch(Exception ex){Console.WriteLine(ex.ToString());return 1;}}
}


