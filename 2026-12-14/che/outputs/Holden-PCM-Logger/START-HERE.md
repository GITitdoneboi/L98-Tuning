# Holden E38 idle logging

This local PCM Logger build is for OS 12624402. It starts disconnected. Logging requests diagnostic data over CAN, so this is active read-only polling, not passive listening. Selecting a device starts ECU identification even before Connect. The trouble-code tab and its clear function are excluded. No flash kernel is included.

## Capture

1. Keep the Holden parked, secured in neutral with the parking brake set. Only run the engine outdoors away from enclosed spaces. Leave PCM Hammer and any other interface software closed. Use an observer for laptop input. Do not shift into gear for this test.
2. Run PcmLogger.exe from this folder. For an approved vehicle session use Select OBD2 Device and choose J2534, OpenPort 2.0 (openport-j2534). Check the detected OS is 12624402. The Holden-Idle profile opens after identification.
3. Press Connect and check for changing RPM and sensible temperature and speed readings. If the logger reports a refused parameter, that signal is unavailable. If the desired idle request stalls the log, disconnect and open Holden-Basic.LogProfile from Profiles, then reconnect. A completely silent CAN session is inconclusive. Keep the debug log.
4. Press Record. Wait for recorded rows. In Idle observations have an observer mark Neutral confirmed and the observed clutch position. With the car stationary and remaining in neutral, mark any observed changes between clutch down and up. Leave stable intervals of about 20 seconds for comparison. A second click is a new event. No button commands the vehicle.
5. Press Stop to close the file, then Disconnect to end polling. The default Logs folder contains the recording CSV and Idle-observations.csv. Keep both together. If you changed the logging directory, both files follow it.

## Interpretation

The five requests are engine speed (000C), ignition timing (000E), desired idle speed (1192), coolant temperature (0005) and vehicle speed (000D). The four-channel fallback omits 1192. These are PCM Logger definitions. E38 availability and scaling have not been confirmed on this car. Treat 1192 as experimental. Its 12.5 RPM resolution cannot establish every breakpoint. An absent or implausible channel is not evidence of zero.

The markers are human observations with local time and a recording-start reference. Compare the difference between those timestamps with elapsed time in the logger CSV. Allow for observer delay and sequential polling. Do not treat the markers as electrical switch feedback. Neutral-only testing cannot establish which state is active in gear. Total timing includes other corrections. These logs can show trends but cannot isolate idle spark, establish selector A/B or prove the XDF scaling. No direct selector, spark correction, clutch or neutral PID is claimed.

## Build record

Local, unsigned Windows Forms build made 14 December 2026 from https://github.com/PcmHammer/PcmHammer/tree/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/UI/WindowsForms/PcmLogger using the CAN polling libraries bundled in the existing x64 PCM Hammer build. The portable 2.0.0 release was not used. Modified application sources are in Source. See LICENSE.txt for the project licence. Changes include manual device selection, disabled auto-start, OS check, channel filtering, removal of the trouble-code tab and default dashboard loading, profile selection and local observation markers.

Offline checks covered form initialization, profile parsing, the five selected channels and synthetic marker events. No vehicle data was sampled. Use the separate PCM Hammer installation only for its own tasks.
