// SPDX-License-Identifier: GPL-3.0-only
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using PcmHacking;

internal static class Program
{
    private static void Check(bool condition, string message)
    {
        if (!condition) throw new Exception(message);
    }

    private static Message Msg(params byte[] bytes) => new Message(bytes);

    private static async Task Main(string[] args)
    {
        var parser = new Gmlan();
        Check(parser.ParseParameterResponse(Msg(0x7F, 0x22, 0x78), 0x000C).Status == ResponseStatus.Pending,
            "pending must not be a refusal");
        Check(parser.ParseParameterResponse(Msg(0x7F, 0x22, 0x31), 0x000C).Status == ResponseStatus.Refused,
            "real refusal must remain a refusal");
        Check(parser.ParseParameterResponse(Msg(0x7F, 0x22, 0x11), 0x000C).Status == ResponseStatus.Error,
            "unsupported service must remain an error");

        var trace = new TestLogger();
        var device = new MemoryDevice(trace,
            Msg(0x7F, 0x22, 0x78), Msg(0x7F, 0x22, 0x78), Msg(0x62, 0x00, 0x0C, 0x1F, 0x40));
        var vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        var result = await vehicle.ReadCanParameter(0x000C);
        Check(result.Status == ResponseStatus.Success && result.Value.SequenceEqual(new byte[] { 0x1F, 0x40 }),
            "pending responses must be followed by the final reply");
        Check(device.Sends == 1, "pending responses must not resend the request");

        trace = new TestLogger();
        device = new MemoryDevice(trace, Enumerable.Range(0, 51).Select(_ => Msg(0x7F, 0x22, 0x78)).ToArray());
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        result = await vehicle.ReadCanParameter(0x000C);
        Check(result.Status == ResponseStatus.Timeout && device.Reads == 51,
            "exhausting the pending limit must time out, not refuse or retry forever");

        var conversion = new Conversion("RPM", "x", "0");
        var rpm = new PidParameter("EngineSpeed", "Engine Speed", "", "uint16", false,
            new[] { conversion }, 0x000C, Array.Empty<uint>());
        var config = new DpidConfiguration();
        var group = new ParameterGroup(0xFE);
        group.LogColumns.Add(new LogColumn(rpm, conversion, false));
        config.ParameterGroups.Add(group);
        var math = new MathValueProcessor(config, Array.Empty<MathColumnAndDependencies>());

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x62, 0x00, 0x0C, 0x01));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        var poller = new TestPoller(vehicle, config, math, trace);
        bool shortProbeRejected = false;
        try { await poller.Probe(); }
        catch (LoggingNotSupportedException e) { shortProbeRejected = e.Message.Contains("Incorrect response length"); }
        Check(shortProbeRejected, "short initial reply must prevent starting");

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x62, 0x00, 0x0C, 0x01));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, config, math, trace);
        Check((await StartFailure(poller)).Contains("Incorrect response length"),
            "short initial reply must produce a visible start failure");

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x62, 0x00, 0x0C, 0x01));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, config, math, trace);
        var row = new LogRowParser(config);
        await poller.ReadRow(row);
        Check(!row.IsComplete && trace.User.Any(x => x.Contains("row discarded")),
            "short row must be discarded and logged");

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x62, 0x00, 0x0C, 0x1F, 0x40));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, config, math, trace);
        row = new LogRowParser(config);
        await poller.ReadRow(row);
        Check(row.IsComplete && row.Evaluate().Values.Single().ValueAsDouble == 8000,
            "complete two-byte reply must remain readable");

        using var buffer = new MemoryStream();
        using var writer = new StreamWriter(buffer);
        DateTime localStart = new DateTime(2026, 1, 2, 12, 0, 0, DateTimeKind.Local);
        var log = new LogFileWriter(writer, localStart);
        await log.WriteHeader(new[] { "sample" });
        DateTime observed = localStart.AddSeconds(3);
        log.WriteLine(new[] { "42" }, observed);
        writer.Flush();
        buffer.Position = 0;
        using var reader = new StreamReader(buffer);
        await reader.ReadLineAsync();
        string line = (await reader.ReadLineAsync())!;
        string expectedUtc = observed.ToUniversalTime().ToString("u", CultureInfo.InvariantCulture);
        Check(line.StartsWith(expectedUtc + ", 00:00:03", StringComparison.Ordinal),
            "explicit timestamp must be true UTC with correct elapsed time");

        using var buffer2 = new MemoryStream();
        using var writer2 = new StreamWriter(buffer2);
        var liveWriter = new LogFileWriter(writer2);
        await liveWriter.WriteHeader(new[] { "sample" });
        DateTime before = DateTime.UtcNow;
        liveWriter.WriteLine(new[] { "42" });
        DateTime after = DateTime.UtcNow;
        writer2.Flush();
        buffer2.Position = 0;
        using var reader2 = new StreamReader(buffer2);
        await reader2.ReadLineAsync();
        string clock = (await reader2.ReadLineAsync())!.Split(',')[0];
        DateTime writtenUtc = DateTime.ParseExact(clock, "u", CultureInfo.InvariantCulture,
            DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal);
        Check(writtenUtc >= before.AddSeconds(-1) && writtenUtc <= after.AddSeconds(1),
            "normal timestamp must be actual UTC");
        Check(args.Length == 1, "pass the experimental package directory for real definition/profile integration");
        await TestExperimentalRawProfile(args[0]);
        Console.WriteLine("PASS: strict responses, fake-device raw profile/CSV integration and inherited regressions (memory-only).");
    }

    private static async Task TestExperimentalRawProfile(string packagePath)
    {
        var trace = new TestLogger();
        var database = new ParameterDatabase(packagePath);
        database.LoadDatabase();
        var reader = new LogProfileReader(database, 12624402, trace);
        LogProfile profile = reader.Read(Path.Combine(packagePath, "Experimental-Raw-11C9.LogProfile"));
        Check(reader.ReadError == null && profile.Columns.Count() == 1, "raw profile must load exactly one column");
        LogColumn column = profile.Columns.Single();
        var parameter = (PidParameter)column.Parameter;
        Check(parameter.PID == 0x11C9 && parameter.ByteCount == 1 &&
              column.Conversion.Units == "Raw" && column.Conversion.Expression == "x" &&
              parameter.IsSupported(12624402) && !parameter.IsSupported(12624403),
              "candidate must remain raw, one byte, and limited to the researched OS");

        var blank = new LogProfileReader(database, 12624402, trace)
            .Read(Path.Combine(packagePath, "Holden-Idle.LogProfile"));
        Check(blank.IsEmpty, "automatically opened profile must not enable any PID");

        var config = new DpidConfiguration();
        var group = new ParameterGroup(0xFE);
        group.LogColumns.Add(column);
        config.ParameterGroups.Add(group);
        var math = new MathValueProcessor(config, Array.Empty<MathColumnAndDependencies>());

        var device = new MemoryDevice(trace,
            Msg(0x7F, 0x22, 0x78), Msg(0x62, 0x11, 0xC9, 0xA7),
            Msg(0x62, 0x11, 0xC9, 0xA7),
            Msg(0x62, 0x11, 0xC9, 0x00),
            Msg(0x62, 0x11, 0xC9, 0xFF));
        var vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        var poller = new TestPoller(vehicle, config, math, trace);
        Check(await poller.Probe(), "pending followed by a valid probe must succeed");
        Check(device.Sends == 1 && device.Sent[0].SequenceEqual(new byte[] { 0x22, 0x11, 0xC9 }),
              "probe must send exactly the single candidate request, without resending on pending");

        foreach (byte value in new byte[] { 167, 0, 255 })
        {
            var row = new LogRowParser(config);
            await poller.ReadRow(row);
            Check(row.IsComplete && row.Evaluate().Values.Single().ValueAsDouble == value,
                  "raw row must preserve the byte, including boundary values");
            using var buffer = new MemoryStream();
            using var writer = new StreamWriter(buffer);
            var csv = new LogFileWriter(writer);
            await csv.WriteHeader(new[] { column.Parameter.Name + " (Raw)" });
            csv.WriteLine(new[] { row.Evaluate().Values.Single().ValueAsString });
            writer.Flush();
            buffer.Position = 0;
            using var csvReader = new StreamReader(buffer);
            string header = (await csvReader.ReadLineAsync())!;
            string line = (await csvReader.ReadLineAsync())!;
            Check(header.Contains("Experimental DID 11C9 byte (Raw)") &&
                  line.EndsWith(", " + value.ToString(CultureInfo.InvariantCulture)),
                  "CSV must retain the raw byte without units or scaling");
        }

        foreach (byte[] invalid in new[]
        {
            new byte[] { 0x62, 0x11, 0xC9 },
            new byte[] { 0x62, 0x11, 0xC9, 0xA7, 0x55 },
            new byte[] { 0x62, 0x11, 0xC8, 0xA7 },
            new byte[] { 0x63, 0x11, 0xC9, 0xA7 },
            new byte[] { 0x7F, 0x23, 0x78 },
            new byte[] { 0x7F, 0x22 },
            new byte[] { 0x7F, 0x22, 0x78, 0x00 },
            new byte[] { 0x7F, 0x22, 0x31, 0x00 },
        })
        {
            trace = new TestLogger();
            device = new MemoryDevice(trace, Msg(invalid));
            vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
            poller = new TestPoller(vehicle, config, math, trace);
            var row = new LogRowParser(config);
            await poller.ReadRow(row);
            Check(!row.IsComplete && trace.User.Any(x => x.Contains("row discarded")),
                  "invalid response must not produce a row and must report failure: " + BitConverter.ToString(invalid));
        }

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x62, 0x11, 0xC9, 0xA7, 0x55));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, config, math, trace);
        Check((await StartFailure(poller)).Contains("Incorrect response length"),
              "surplus probe must fail visibly before logging starts");

        foreach (byte[] invalid in new[]
        {
            new byte[] { 0x62, 0x11, 0xC9 },
            new byte[] { 0x62, 0x11, 0xC8, 0xA7 },
            new byte[] { 0x7F, 0x22, 0x78, 0x00 },
        })
        {
            trace = new TestLogger();
            device = new MemoryDevice(trace, Msg(invalid));
            vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
            poller = new TestPoller(vehicle, config, math, trace);
            Check((await StartFailure(poller)).Contains("logging was not started") && device.Sends == 1,
                  "malformed startup response must report failure without resending");
        }

        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x7F, 0x22, 0x78, 0x00), Msg(0x62, 0x11, 0xC9, 0xA7));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        var malformedThenValid = await vehicle.ReadCanParameter(0x11C9);
        Check(malformedThenValid.Status == ResponseStatus.UnexpectedResponse && device.Reads == 1,
              "malformed pending for the requested service must not be hidden by a later response");

        trace = new TestLogger();
        device = new MemoryDevice(trace) { CanSend = false };
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, config, math, trace);
        Check((await StartFailure(poller)).Contains("may not have been sent"),
              "send failures must not be described as a confirmed unsupported service");

        foreach (var test in new[]
        {
            (Msg(0x7F, 0x22, 0x31), ResponseStatus.Refused),
            (Msg(0x7F, 0x22, 0x11), ResponseStatus.Error),
            (Msg(0x7F, 0x23, 0x78), ResponseStatus.UnexpectedResponse),
            (Msg(0x7F, 0x22, 0x78, 0x00), ResponseStatus.UnexpectedResponse),
        })
        {
            trace = new TestLogger();
            device = new MemoryDevice(trace, test.Item1);
            vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
            var result = await vehicle.ReadCanParameter(0x11C9);
            Check(result.Status == test.Item2, "wrong negative-response classification: " + test.Item2);
        }

        trace = new TestLogger();
        device = new MemoryDevice(trace, Enumerable.Range(0, 51).Select(_ => Msg(0x7F, 0x22, 0x78)).ToArray());
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        Check((await vehicle.ReadCanParameter(0x11C9)).Status == ResponseStatus.Timeout,
              "candidate pending limit must time out");
        Check(device.Reads == 51 && device.Sends == 1, "pending limit must be bounded and not resend");

        var refusalConfig = new DpidConfiguration();
        var refusalGroup = new ParameterGroup(0xFE);
        refusalGroup.LogColumns.Add(column);
        refusalConfig.ParameterGroups.Add(refusalGroup);
        var refusalMath = new MathValueProcessor(refusalConfig, Array.Empty<MathColumnAndDependencies>());
        trace = new TestLogger();
        device = new MemoryDevice(trace, Msg(0x7F, 0x22, 0x31));
        vehicle = new Vehicle(device, new Protocol(), trace, null!, "");
        poller = new TestPoller(vehicle, refusalConfig, refusalMath, trace);
        Check((await StartFailure(poller)).Contains("No selected parameter was accepted") &&
              trace.User.Any(x => x.Contains("was refused")) && device.Sends == 1,
              "candidate refusal must be reported and stop startup without resending");
    }

    private static async Task<string> StartFailure(TestPoller poller)
    {
        try { await poller.StartLogging(); }
        catch (LoggingNotSupportedException e) { return e.Message; }
        throw new Exception("Expected a visible, non-retrying logging startup failure");
    }

    private sealed class TestPoller : GmlanPollingLogger
    {
        public TestPoller(Vehicle vehicle, DpidConfiguration config, MathValueProcessor math, ILogger logger)
            : base(vehicle, 12624402, config, math, logger) { }
        public Task<bool> Probe() => ConfigureParameters();
        public Task ReadRow(LogRowParser row) => GetNextRowInternal(row);
    }

    private sealed class MemoryDevice : Device
    {
        private readonly Queue<Message> responses;
        public int Sends { get; private set; }
        public int Reads { get; private set; }
        public bool CanSend { get; set; } = true;
        public List<byte[]> Sent { get; } = new List<byte[]>();
        public MemoryDevice(ILogger logger, params Message[] responses) : base(logger) =>
            this.responses = new Queue<Message>(responses);
        public override Task<bool> Initialize() => Task.FromResult(true);
        public override Task<TimeoutScenario> SetTimeout(TimeoutScenario scenario) => Task.FromResult(scenario);
        public override Task<byte?> ReadBroadcastState(byte command) => Task.FromResult<byte?>(null);
        public override string GetDeviceType() => "In-memory test only";
        public override Task<bool> CheckDeviceConnection() => Task.FromResult(true);
        public override Task<bool> SendMessage(Message message) { Sends++; Sent.Add(message.GetBytes()); return Task.FromResult(CanSend); }
        public override void ClearMessageBuffer() { }
        protected override Task<bool> SetVPWSpeedInternal(VPWSpeed speed) => Task.FromResult(true);
        protected override void Dispose(bool disposing) { }
        protected override Task Receive()
        {
            if (responses.Count > 0) { Reads++; Enqueue(responses.Dequeue()); }
            return Task.CompletedTask;
        }
    }

    private sealed class TestLogger : ILogger
    {
        public List<string> Debug { get; } = new List<string>();
        public List<string> User { get; } = new List<string>();
        public void AddDebugMessage(string message) => Debug.Add(message);
        public void AddUserMessage(string message) => User.Add(message);
        public void StatusUpdateActivity(string activity) { }
        public void StatusUpdateTimeRemaining(string remaining) { }
        public void StatusUpdatePercentDone(string percent) { }
        public void StatusUpdateRetryCount(string retries) { }
        public void StatusUpdateProgressBar(double completed, bool visible) { }
        public void StatusUpdateTransferRate(double? kbps) { }
        public void StatusUpdateReset() { }
    }
}
