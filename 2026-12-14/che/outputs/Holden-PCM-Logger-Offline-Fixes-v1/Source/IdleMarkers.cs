// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.IO;
using System.Windows.Forms;
namespace PcmHacking{
public partial class MainForm{
private void InstallIdleMarkers(){
 var page=new TabPage("Idle observations");
 var list=new FlowLayoutPanel{Dock=DockStyle.Fill,AutoScroll=true,FlowDirection=FlowDirection.TopDown,WrapContents=false};
 page.Controls.Add(list);
 list.Controls.Add(new Label{AutoSize=true,Text="Manual observations only. Mark during recording. Times are local."});
 var status=new Label{AutoSize=true,Text="No observation yet."};
 foreach(string state in new[]{"Clutch down","Clutch up","Neutral confirmed","Neutral unknown","Other state unknown"}){
 var btn=new Button{Text=state,Width=210,Height=32};
 btn.Click+=(s,e)=>{
 if(!this.recordingFileOpen){status.Text="Start recording first.";return;}
 try{
 var now=DateTime.Now;
 var path=Path.Combine(Configuration.Settings.LogDirectory,"Idle-observations.csv");
 if(!File.Exists(path))File.AppendAllText(path,"LocalTime,RecordingStartLocal,ManualObservation"+Environment.NewLine);
 File.AppendAllText(path,now.ToString("O")+","+this.recordedStartTime.ToString("O")+","+state+Environment.NewLine);
 status.Text=now.ToString("HH:mm:ss.fff")+"  "+state;
 }catch(Exception error){status.Text=error.Message;}
 };
 list.Controls.Add(btn);
 }
 list.Controls.Add(status);this.tabs.TabPages.Add(page);
}
}}
