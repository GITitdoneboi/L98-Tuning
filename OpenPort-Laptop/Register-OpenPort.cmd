@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "target=%ProgramFiles%\openport-j2534-0.5.0"
if /i not "%PROCESSOR_ARCHITECTURE%"=="AMD64" goto stop
if exist "%target%" goto stop
for %%v in (32 64) do (
 "%SystemRoot%\System32\reg.exe" query "HKLM\SOFTWARE\PassThruSupport.04.04\openport-j2534" /reg:%%v >nul 2>&1 && goto stop
)
mkdir "%target%" || goto stop
copy /-Y "%~dp0openport-x64.dll" "%target%\openport-x64.dll" || goto stop
"%SystemRoot%\System32\certutil.exe" -hashfile "%target%\openport-x64.dll" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x B81BA85CCA9F9B7779F6398AEE9A091F8847A1C06217AC786FF9CFF36780AA3F >nul || goto stop
copy /-Y "%~dp0openport-x86.dll" "%target%\openport-x86.dll" || goto stop
"%SystemRoot%\System32\certutil.exe" -hashfile "%target%\openport-x86.dll" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x 8322D0F3091595DA189DD22699B13E3410C0EF76725EB87211A9406B78A96640 >nul || goto stop
"%SystemRoot%\System32\regsvr32.exe" /s "%target%\openport-x64.dll" || goto stop
"%SystemRoot%\SysWOW64\regsvr32.exe" /s "%target%\openport-x86.dll" || goto stop
for %%v in (32 64) do (
 "%SystemRoot%\System32\reg.exe" query "HKLM\SOFTWARE\PassThruSupport.04.04\openport-j2534" /v FunctionLibrary /reg:%%v || goto stop
)
echo Both drivers registered. No vehicle test performed.
pause
exit /b 0
:stop
echo Setup stopped. Check admin rights, existing installations and file integrity. Partial installation possible. Do not connect to car.
pause
exit /b 1
