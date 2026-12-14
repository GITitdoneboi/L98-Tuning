// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace PcmHacking
{
    /// <summary>
    /// Logs a CAN module by asking for one parameter at a time (GMLAN service 0x22).
    /// </summary>
    /// <remarks>
    /// DPIDs are a VPW mechanism: the configuration message carries a VPW header, which a CAN module
    /// reads as the service id and rejects. Answers are assembled into DPID-shaped rows anyway so the
    /// row parser, math columns and dashboard are unchanged - the parameter groups are a row layout
    /// here, nothing on the wire knows about them. Slowest of the three loggers, but the only one
    /// needing no setup; GMLAN's periodic-data service would replace this class alone.
    /// </remarks>
    public class GmlanPollingLogger : Logger
    {
        public GmlanPollingLogger(
            Vehicle vehicle,
            uint osid,
            DpidConfiguration dpidConfiguration,
            MathValueProcessor mathValueProcessor,
            ILogger uiLogger)
            : base(
                  vehicle,
                  osid,
                  dpidConfiguration,
                  mathValueProcessor,
                  uiLogger)
        {
        }

        /// <summary>
        /// Nothing to configure, so ask for each parameter once instead: a PID this module lacks
        /// would otherwise be re-requested and re-refused on every row.
        /// </summary>
        protected override async Task<bool> ConfigureParameters()
        {
            await this.Vehicle.SetDeviceTimeout(TimeoutScenario.ReadProperty);

            bool anyAnswered = false;

            foreach (ParameterGroup group in this.DpidConfiguration.ParameterGroups)
            {
                // ToList: the group's columns are edited below.
                foreach (LogColumn column in group.LogColumns.ToList())
                {
                    if (!(column.Parameter is PidParameter pidParameter))
                    {
                        // RAM parameters are read by address, which on CAN is a different service
                        // (0x23) and a different address map.
                        this.UILogger.AddUserMessage(
                            column.Parameter.Name + " cannot be read from a CAN module yet, so it will not be logged.");
                        this.MarkUnsupported(column.Parameter);
                        group.LogColumns.Remove(column);
                        continue;
                    }

                    Response<byte[]> response = await this.Vehicle.ReadCanParameter((ushort)pidParameter.PID);

                    switch (response.Status)
                    {
                        case ResponseStatus.Success:
                            if (response.Value.Length != pidParameter.ByteCount)
                            {
                                throw new LoggingNotSupportedException(
                                    $"Incorrect response length for {column.Parameter.Name} (PID {pidParameter.PID:X4}): expected {pidParameter.ByteCount}, received {response.Value.Length}; logging was not started.");
                            }

                            anyAnswered = true;
                            continue;

                        case ResponseStatus.Refused:
                            this.UILogger.AddUserMessage(
                                column.Parameter.Name + " was refused by the module, so it will not be logged; the reason is not retained.");
                            this.MarkUnsupported(column.Parameter);
                            group.LogColumns.Remove(column);
                            continue;

                        case ResponseStatus.Error:
                            throw new LoggingNotSupportedException(
                                $"CAN read failed for {column.Parameter.Name} (PID {pidParameter.PID:X4}); the request may not have been sent or service 0x22 may be unsupported.");

                        default:
                            throw new LoggingNotSupportedException(
                                $"Read failed for {column.Parameter.Name} (PID {pidParameter.PID:X4}): {response.Status}; logging was not started.");
                    }
                }
            }

            this.DpidConfiguration.ParameterGroups.RemoveAll(g => g.LogColumns.Count == 0);

            if (!anyAnswered)
            {
                throw new LoggingNotSupportedException("No selected parameter was accepted; logging was not started.");
            }

            return true;
        }

        protected override async Task<bool> StartLoggingInternal()
        {
            // Request/response, so the plain request timeout - the data-logging scenarios size their
            // waits for an unsolicited DPID stream.
            await this.Vehicle.SetDeviceTimeout(TimeoutScenario.ReadProperty);
            return true;
        }

        protected override async Task GetNextRowInternal(LogRowParser row)
        {
            foreach (ParameterGroup group in this.DpidConfiguration.ParameterGroups)
            {
                byte[] payload = new byte[ParameterGroup.MaxBytes];
                int position = 0;

                foreach (LogColumn column in group.LogColumns)
                {
                    if (!(column.Parameter is PidParameter pidParameter))
                    {
                        continue;
                    }

                    Response<byte[]> response = await this.Vehicle.ReadCanParameter((ushort)pidParameter.PID);
                    if (response.Status != ResponseStatus.Success)
                    {
                        // Abandon the row rather than publish a partly-stale one.
                        this.UILogger.AddUserMessage(
                            $"Read failed for {column.Parameter.Name} (PID {pidParameter.PID:X4}): {response.Status}; row discarded.");
                        return;
                    }

                    byte[] value = response.Value;
                    int count = pidParameter.ByteCount;
                    if (value.Length != count || position + count > payload.Length)
                    {
                        this.UILogger.AddUserMessage(
                            $"Incorrect response length for {column.Parameter.Name} (PID {pidParameter.PID:X4}): expected {count}, received {value.Length}; row discarded.");
                        return;
                    }

                    Array.Copy(value, 0, payload, position, count);
                    position += pidParameter.ByteCount;
                }

                row.ParseData(new RawLogData(group.Dpid, payload));
            }
        }
    }
}
