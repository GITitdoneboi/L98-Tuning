# ECU tuning handoff for Codex on HCC-STA-40A7600
14 December 2026, Adelaide | Conversation summary, not a verbatim chat export

## Start here
The owner wants to diagnose why PCM Hammer on this laptop cannot open their Tactrix OpenPort 2.0. Work locally with the owner. Local diagnosis does not require SSH. Start with passive Windows checks. Report what is found before active tests. Do not change firewall, SSH, drivers or registry as part of these checks.

## Owner requirements
- Free and open-source tools only. No paid software. Holden first.
- 2008 Holden VE SS L98 manual, GM E38. 2011 Mercedes E500 M273 5.5 L, Bosch ME9.7. No exact ECU identity confirmed. Do not use PCM Hammer on the Mercedes.
- No flashing. No vehicle communication, identification, ECU reads, firmware updates or programming voltage. Keep OBD unplugged. Require fresh explicit permission and confirmed physical isolation for an active USB test. Past desktop consent does not transfer. Separate approval for each future vehicle operation. Flashing also requires verified recovery.
- Search local notes before online research. Retrieve only relevant sections. Distinguish evidence from hypotheses. Never invent offsets, scaling or results. Preserve original binaries and version changes. Retain safety and emissions protections.

## What happened
1. Desktop repository D:\ECU-Tuning, last checked commit 996849f. This path belongs to the desktop. No full repository transfer confirmed. See AGENTS.md, RESEARCH.md, RESEARCH-GAPS.md, notes/OpenPort-USB-test.md and phase3/BUILD.md there. Search with python scripts/search.py --limit 3 "OpenPort". Research includes OS 12612381 as a candidate only, idle and ghost cam, cruise switching, M273 cam control, definitions and recovery. No verified free recovery or full read path. No separate E38 kernel staged.
2. Desktop only, Microsoft usbser.inf, VID_0403 PID_CC4D on COM3. Built bisak/openport-j2534 0.5.0 commit 343fc1b56691c7a28d098c065386459676ab68a0. Both architectures passed 655 mock checks each and an isolated PassThruOpen, ReadVersion and Close using OPENPORT_DEVICE=COM3. Firmware 1.17.4877, API 04.04. No CAN tested.
3. Registered both DLLs on desktop. Both local PCM Hammer builds from PcmHammer/PcmHammer a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6 found OpenPort 2.0 (openport-j2534) using embedded FindInstalledJ2534DLLs. This proves registration discovery only.
4. Taildrop sent OpenPort-Laptop.zip. Owner then reported "unable to connect to the device unable to initaliza j2534 open port". Laptop install, COM port, USB state and exact log remain unverified. In Apps/PcmLibraryWindowsApi/Devices/J2534Device.cs around lines 250-265 and 587-600 the first message follows DLL load and a failed ConnectTool/Open, before protocol setup. Check the actual log. No evidence yet that the ECU caused this. Do not assume COM3.
5. Desktop 100.123.128.73 and laptop 100.66.88.84 used Taildrop. Owner considered SSH. OpenSSH.Server initially NotPresent. Installation output reported blank Path, Online True, RestartNeeded False. Missing default firewall rule and missing service reported. Laptop-SSH-Firewall.txt and Laptop-SSH-New-Rule.txt were sent. Their execution and firewall state are unconfirmed. No remote session established. No need to enable inbound access. If owner still wants an SSH status check, use Get-Service *ssh* and elevated Get-WindowsCapability -Online -Name OpenSSH.Server* | Select-Object Name,State. Do not ask for passwords.

## Next local steps
Confirm the adapter is isolated from all vehicles and ask the owner to close PCM Hammer after saving any existing Debug Log. Avoid launching the full UI because it can automatically initialize a CAN channel. Run read-only checks locally, without loading a DLL.

~~~powershell
Get-PnpDevice -PresentOnly | Where-Object InstanceId -Match 'VID_0403&PID_CC4[BCD]' | Select-Object Status,FriendlyName,Class
Get-CimInstance Win32_SerialPort | Where-Object PNPDeviceID -Match 'VID_0403&PID_CC4D' | Select-Object DeviceID,Name,Status
Get-Process PcmHammer -ErrorAction SilentlyContinue
foreach ($view in 32,64) {
    reg.exe query 'HKLM\SOFTWARE\PassThruSupport.04.04\openport-j2534' /reg:$view
}
Get-FileHash 'C:\Program Files\openport-j2534-0.5.0\*.dll'
~~~

Compare hashes, paths and process architecture. Distinguish missing USB enumeration, driver issue, port contention, wrong DLL and auto-detection. Driver src/op_win.c supports a process-specific OPENPORT_DEVICE override. If separately approved later, use an isolated version-only probe, comparing default discovery with the actual matching COM port, with no PassThruConnect. No such probe is included in the laptop ZIP.

## SHA-256 references
- OpenPort-Laptop.zip 8C1D29ADC38B745345400FD155D04A115EA0DAB5A093A7F886B6EAC594DF77A4
- openport-x64.dll B81BA85CCA9F9B7779F6398AEE9A091F8847A1C06217AC786FF9CFF36780AA3F
- openport-x86.dll 8322D0F3091595DA189DD22699B13E3410C0EF76725EB87211A9406B78A96640

Keep replies concise. Explain findings in plain language and do the authorized local checks directly where possible.
