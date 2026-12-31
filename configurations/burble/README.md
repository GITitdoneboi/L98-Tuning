# Burble / overrun calibration

## What this section is about

This section explains the E38 calibration items that can affect the engine when you lift off the accelerator and the vehicle is slowing down.

A **burble tune** changes how the engine behaves during this overrun period. The sound is affected by several things working together, including ignition timing, fuel cut-off and fuel resumption, engine speed, throttle position and exhaust hardware. Changing one spark table does not automatically guarantee a particular sound.

**DFCO** means *deceleration fuel cut-off*. It is the strategy that can stop fuel being injected while the throttle is closed and the vehicle is slowing down. Fuel may be restored when the ECU's enable conditions are met. Spark settings around those transitions can also affect the sound.

This is a reference to the calibration definitions and the evidence used to identify them. It is **not a ready-to-flash burble tune** and it does not prescribe target values.

## The main coast-down spark items

| Calibration ID | Plain-English description | What the evidence currently says |
|---|---|---|
| B5122 | Main coast-down spark map | The VE export contains a distinctive −5° region in two low-airflow columns from 1,400–4,400 RPM. Its exact binary identity and runtime use are not confirmed. |
| B5123 | Coast-down correction, negative processed-error branch | A 33-point signed correction curve. Static code evidence links this address to the negative branch of a coast-down calculation. |
| B5124 | Coast-down correction, nonnegative processed-error branch | A 33-point signed correction curve. Static code evidence links this address to the nonnegative branch. |

B5123 and B5124 are stronger mapping candidates than a simple byte match because the reviewed code contains lookup paths to their candidate addresses. That still does not prove the exact conditions in which the ECU uses them on the road, or the final ignition timing delivered after all ECU corrections.

The [full definitions register](definitions.md) lists these and the other DFCO-related definitions, candidate addresses, storage formats and evidence limits.

## How this differs from ghost-cam

Ghost-cam changes the idle spark corrections used around the target idle speed:

- **B5131** — P/N idle underspeed correction.
- **B5130** — P/N idle overspeed correction.

Burble/overrun work concerns coast-down and deceleration fuel-cut behaviour. It is a different operating condition and a different group of calibration items. The two features should not be treated as interchangeable.

## What the comparison does and does not establish

The VE calibration is an **existing, working burble tune**. The owner has run it on the vehicle, heard the resulting exhaust sound and confirmed that it works. That real-world result is part of the evidence for this calibration; the sound is not merely a prediction from the export.

The EFILive comparison helps explain how the VE settings differ from the G8 reference. In particular, the VE B5122 export has a strong retard pattern in the low-airflow region, consistent with deliberate coast-down retard. The exact binary identity and internal runtime path of every exported item remain separate technical questions; those mapping uncertainties do not undo the owner's confirmed vehicle result.

The G8 file is a same-OS comparison sample, not a verified manual-transmission donor calibration. It is useful as a reference for understanding the differences, not as a claim that the G8 settings are better or should be copied into the VE.

## Evidence terms

- **Export definition:** EFILive provides a calibration name and values. This identifies what the export calls the item, but not necessarily where or how the ECU uses it.
- **Binary candidate:** bytes in the ECU image resemble the exported values at a possible file offset. A match alone does not prove the table's identity.
- **Static code-correlated:** reviewed ECU code contains a lookup or branch associated with the candidate address. This is stronger evidence of a code path, but it is not a live vehicle log.
- **Runtime verified:** the ECU has been observed using the item under a known operating condition. The mapping work documented here does not establish this for every item.

## Scope

The worked example is the 2008 VE SS L98 manual with GM E38, OSID 12624402. Original images, EFILive exports and XDF payloads are not distributed here. The register records definitions and mapping evidence only; it contains no modified calibration binary.

Related reading: [Burble definitions register](definitions.md) · [Base-performance comparison](../base-performance/g8-vs-original-read.md) · [Ghost-cam configuration](../ghostcam/README.md) · [Validation and evidence types](../../docs/VALIDATION-WORKFLOW.md)
