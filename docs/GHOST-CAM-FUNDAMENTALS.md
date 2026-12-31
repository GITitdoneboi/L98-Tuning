# Ghost-cam fundamentals on a GM E38

## 1. What the term means

A traditional camshaft changes valve timing and lift, which changes the engine's breathing and idle characteristics. The L98 in this project has fixed cam timing. The term **ghost cam** refers here to an artificial idle character created by controlling ignition timing around the idle target.

The strategy does not turn a stock camshaft into a performance camshaft. It changes the way the engine controller responds to idle-speed error.

## 2. The feedback loop

Think of the idle controller as repeatedly asking:

1. What RPM is the engine actually doing?
2. What RPM should it be doing under the current conditions?
3. Is actual RPM above or below the target?
4. What torque correction should be applied?

Ignition timing is one way the controller changes engine torque quickly.

### Overspeed correction

When actual RPM is above the desired idle speed, the overspeed path can retard spark. Less advance generally reduces engine torque, allowing RPM to fall.

### Underspeed correction

When actual RPM is below the desired idle speed, the underspeed path can add spark advance. More advance can increase engine torque and help RPM recover.

The deliberate contrast between these two responses can create a repeating RPM rise-and-fall pattern. The sound depends on the amplitude, frequency and regularity of that pattern, as well as exhaust configuration and the engine's actual combustion behaviour.

## 3. Relevant E38 table pairings

For the project's OS 12624402 XDF:

| Operating path | Overspeed | Underspeed |
|---|---|---|
| P/N | B5130 | B5131 |
| In-Gear | B5128 | B5129 |

The names describe the intended calibration paths. They do not independently prove which path the ECM is using at a particular moment.

The project vehicle is manual. The saved calibration image is configured as manual, but the exact physical input state and live selection behaviour must not be assumed from table labels. A manual transmission does not have the same Park state as an automatic transmission, and clutch/neutral logic can be strategy-specific.

## 4. How to read a correction curve

A correction curve maps an RPM-error magnitude to a spark correction. Each cell corresponds to a point on the table's axis.

A simplified conceptual example:

| RPM condition | Correction concept |
|---|---|
| Zero error | No deliberate correction at the zero-error cell. |
| Small underspeed | Add some spark advance. |
| Larger underspeed | Add more advance, if the curve is designed that way. |
| Small overspeed | Remove some spark advance. |
| Larger overspeed | Remove more advance, subject to limits and other control logic. |

Do not assume every curve should be linear or flat. The shape should be intentional and grounded in the controller's actual lookup behaviour. A table's displayed row number is not necessarily its physical RPM-error value; verify the axis definition.

## 5. Stored values and displayed degrees

In the project's OS 12624402 definition, B5130/B5131 correction values are signed 16-bit big-endian values scaled at 1/128 degree per count.

The conversion is:

    displayed degrees = signed stored count / 128

Examples:

| Displayed correction | Signed count | Hex representation |
|---:|---:|---:|
| +14° | +1792 | 0x0700 |
| +16° | +2048 | 0x0800 |
| +18° | +2304 | 0x0900 |
| −12° | −1536 | 0xFA00 |

These examples explain the encoding used by this project. They are not recommended tuning targets or safe limits.

## 6. Why the final spark may differ

A correction table is only one contributor to commanded spark. The final result can be affected by:

- Base idle spark.
- Minimum and maximum spark limits.
- Coolant-temperature and other compensations.
- Knock control.
- Torque-management or other arbitration.
- The selected idle correction path.
- Filtering and the timing of controller updates.

For that reason, adding 18 degrees in an underspeed table does not prove that the engine receives 18 degrees more spark in every condition.

## 7. Airflow still matters

Idle control is not a spark-only system. The E38 coordinates airflow and spark to control engine torque and speed. If base idle airflow is wrong, using large spark corrections to compensate can hide the underlying problem or create poor control behaviour.

This project retained B5104 base idle spark and B5132 minimum idle spark during the documented ghost-cam experiments. That is a project-specific preservation choice, not a universal rule for every vehicle.

## 8. What makes a useful test

A useful comparison changes one variable and holds the operating conditions as consistent as practical.

Record:
- Actual RPM and, if available and validated, desired idle RPM.
- Spark advance.
- Coolant temperature.
- MAP and MAF/airflow.
- ETC position or a validated throttle channel.
- Knock retard.
- Misfire counters.
- Oil pressure where available.
- Gear/neutral and clutch state where available.
- Synchronized audio, recorded from the same location and under similar conditions.

A subjective sound impression matters when sound is the objective, but it should be kept separate from measured RPM behaviour and mechanical safety evidence.
