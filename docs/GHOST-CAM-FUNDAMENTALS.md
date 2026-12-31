# Ghost-cam fundamentals on a GM E38

## 1. Meaning of ghostcam

A traditional camshaft changes valve timing and lift, affecting engine breathing and idle characteristics. The L98 in this project has fixed cam timing.

The term **ghostcam** in this project describes an artificial idle character associated with ignition-timing corrections around the idle-speed target. It does not describe a mechanical camshaft change.

## 2. Idle-speed feedback

The idle controller operates around a desired engine speed. Actual RPM is compared with that target, and the controller applies torque corrections through airflow and ignition timing.

### Overspeed correction

When actual RPM is above desired idle speed, the overspeed path can retard spark. Reduced spark advance generally reduces engine torque.

### Underspeed correction

When actual RPM is below desired idle speed, the underspeed path can add spark advance. Increased spark advance can increase engine torque.

The contrast between overspeed and underspeed correction can produce a repeating RPM rise-and-fall pattern. Acoustic output depends on the amplitude, frequency and regularity of the RPM variation, as well as exhaust configuration and combustion behaviour.

## 3. E38 table pairings

For the project's OSID 12624402 XDF:

| Operating path | Overspeed | Underspeed |
|---|---|---|
| P/N | B5130 | B5131 |
| In-Gear | B5128 | B5129 |

The table names describe the calibration definitions. They do not identify the live selector state at a particular instant.

The worked-example calibration is configured for a manual transmission. The internal P/N or In-Gear selector state, physical clutch/neutral input and table selection are distinct signals. The precise relationship between them is not established by the table names.

## 4. Correction-curve structure

A correction curve maps an RPM-error value to a spark correction. Each cell corresponds to an axis point.

| RPM condition | Correction meaning |
|---|---|
| Zero error | Correction at the zero-error axis point. |
| Underspeed | Positive or negative spark correction according to the stored table value. |
| Overspeed | Positive or negative spark correction according to the stored table value. |

A flat curve has an equal value at each point in the defined range. A shaped curve has values that vary across the RPM-error axis. The table axis and its sign convention determine the meaning of each point.

The displayed cell index is not necessarily the physical RPM-error value. Axis definitions and scaling provide that relationship.

## 5. Stored values and displayed degrees

In the project's OSID 12624402 definition, B5130/B5131 values are signed 16-bit big-endian integers scaled at 1/128 degree per stored count.

```text
displayed degrees = signed stored count / 128
```

| Displayed correction | Signed count | Hex representation |
|---:|---:|---:|
| +1° | +128 | 0x0080 |
| +2° | +256 | 0x0100 |
| −1° | −128 | 0xFF80 |

These rows illustrate the numeric encoding.

## 6. Final spark calculation

A correction-table value is one contributor to commanded spark. Other contributors include:

- Base idle spark.
- Minimum and maximum spark limits.
- Coolant-temperature compensations.
- Knock control.
- Torque-management and other arbitration.
- Selected idle correction path.
- Controller filtering and update timing.

The final spark delivered to the engine can therefore differ from the value stored in a single correction-table cell.

## 7. Airflow and idle control

The E38 idle strategy coordinates airflow and spark to control engine torque and speed. Base idle airflow, spark correction, idle speed target and other control limits are separate parts of the strategy.

B5104 is the base idle spark table. B5132 is the minimum idle spark table. They are separate definitions from the B5130/B5131 P/N correction pair.

## 8. Recorded idle observation channels

The project idle captures include actual RPM, desired RPM where available, spark advance, coolant temperature, MAP, MAF/airflow, throttle position, knock retard, misfire counters, oil pressure, gear/neutral state and clutch state. Availability and semantic validity vary by PID and OS definition.

Audio observations describe acoustic output. RPM and spark logs describe measured engine/controller data. These are separate evidence types.
