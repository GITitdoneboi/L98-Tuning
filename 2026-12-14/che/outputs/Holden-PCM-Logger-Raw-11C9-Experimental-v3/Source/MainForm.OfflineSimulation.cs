#if OFFLINE_SIMULATION
// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;

namespace PcmHacking
{
    public partial class MainForm
    {
        private static readonly object simulationAuditLock = new object();
        private static string simulationAuditPath = "";

        private static void SimulationAudit(string text)
        {
            lock (simulationAuditLock)
            {
                File.AppendAllText(simulationAuditPath, DateTime.UtcNow.Ticks + " " + text + Environment.NewLine);
            }
        }

        internal void InitializeOfflineSimulation()
        {
            string directory = AppDomain.CurrentDomain.BaseDirectory;
            string audit = Path.Combine(directory, "simulation-requests.txt");
            File.WriteAllText(audit, "SIMULATED TRANSPORT ONLY" + Environment.NewLine);
            simulationAuditPath = Path.Combine(directory, "simulation-capture-events.txt");
            File.WriteAllText(simulationAuditPath, "SIMULATED CAPTURE EVENTS ONLY" + Environment.NewLine);
            var fake = new OfflineSimulationDevice(this, audit,
                Environment.GetCommandLineArgs().Contains("--surplus"));
            var vehicle = new Vehicle(fake, new Protocol(), this, null!, "");
            typeof(Vehicle).GetProperty("LastDetectedBus")!.SetValue(vehicle, BusProtocol.Can500k);
            typeof(MainFormBase).GetField("vehicle", BindingFlags.Instance | BindingFlags.NonPublic)!
                .SetValue(this, vehicle);

            this.Text = "OFFLINE SIMULATION - no hardware";
            this.osid = 12624402;
            this.FillParameterGrid();
            this.FillBusParameterGrid();
            this.OpenProfile(Path.Combine(directory, "Holden-Idle.LogProfile"));
            if (Environment.GetCommandLineArgs().Contains("--profile"))
            {
                this.OpenProfile(Path.Combine(directory, "Experimental-Raw-11C9.LogProfile"));
            }
            this.selectButton.Enabled = false;
            this.startStopButton.Enabled = true;
            this.parameterGrid.Enabled = true;
            this.EnableProfileButtons(true);
            this.deviceDescription.Text = "In-memory fake only";
            this.viewing = false;
            this.UpdateLogButtons();
            this.BeginLoggingThread();
        }

        private sealed class OfflineSimulationDevice : Device
        {
            private readonly Queue<Message> responses = new Queue<Message>();
            private readonly string auditPath;
            private readonly bool surplus;
            private int responseNumber;

            public OfflineSimulationDevice(ILogger logger, string auditPath, bool surplus) : base(logger)
            {
                this.auditPath = auditPath;
                this.surplus = surplus;
            }

            public override Task<bool> Initialize() => throw new InvalidOperationException("Hardware initialization is disabled.");
            public override Task<TimeoutScenario> SetTimeout(TimeoutScenario scenario) => Task.FromResult(scenario);
            public override Task<byte?> ReadBroadcastState(byte command) => throw new InvalidOperationException("Broadcast is disabled.");
            public override string GetDeviceType() => "Offline simulation only";
            public override Task<bool> CheckDeviceConnection() => Task.FromResult(true);
            public override void ClearMessageBuffer() { }
            protected override Task<bool> SetVPWSpeedInternal(VPWSpeed speed) => throw new InvalidOperationException("VPW is disabled.");
            protected override void Dispose(bool disposing) { }

            public override Task<bool> SendMessage(Message message)
            {
                byte[] request = message.GetBytes();
                if (!request.SequenceEqual(new byte[] { 0x22, 0x11, 0xC9 }))
                {
                    throw new InvalidOperationException("The fake accepts only 22 11 C9.");
                }

                File.AppendAllText(this.auditPath, BitConverter.ToString(request) + Environment.NewLine);
                byte value = Environment.GetCommandLineArgs().Contains("--sequence")
                    ? (byte)Interlocked.Increment(ref this.responseNumber) : (byte)0xA7;
                SimulationAudit("REQUEST " + value);
                byte[] bytes = this.surplus
                    ? new byte[] { 0x62, 0x11, 0xC9, 0xA7, 0x55 }
                    : new byte[] { 0x62, 0x11, 0xC9, value };
                lock (this.responses)
                {
                    this.responses.Enqueue(new Message(bytes));
                }
                return Task.FromResult(true);
            }

            protected override async Task Receive()
            {
                await Task.Delay(Environment.GetCommandLineArgs().Contains("--slow-response") ? 1500 : 80);
                lock (this.responses)
                {
                    if (this.responses.Count > 0) this.Enqueue(this.responses.Dequeue());
                }
            }
        }
    }
}
#endif
