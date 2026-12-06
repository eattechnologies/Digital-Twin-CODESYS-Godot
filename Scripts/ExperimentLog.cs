using System;
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using System.Threading;

// CSV log for the experiments. Any thread can write; a background thread does the file I/O.
// Columns: t_godot_us,dir,seq,plc_ts_us,info,f1..f22
//   RX   frame from the PLC: seq, PLC timestamp, f1..f22 = variables sent by the PLC
//   TX   echo sent to the PLC: seq and timestamp echoed, f1..f8 = presence, 6 joints applied, state shown
//   CMD  command sent: info = command id, f1 = value
//   EVT  event from the PLC: info = event id
//   MARK note: info = text (no commas)
public static class ExperimentLog
{
	public const int MaxFields = 22;
	public const string Header = "t_godot_us,dir,seq,plc_ts_us,info,f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13,f14,f15,f16,f17,f18,f19,f20,f21,f22";

	private static readonly long t0 = Stopwatch.GetTimestamp();
	private static readonly double usPerTick = 1e6 / Stopwatch.Frequency;

	private class Session
	{
		public readonly BlockingCollection<string> Lines = new BlockingCollection<string>(new ConcurrentQueue<string>());
		public Thread Writer;
		public StreamWriter File;
		public long Dropped;
	}

	private static volatile Session current;
	private static readonly object openLock = new object();

	public static bool IsOpen => current != null;
	public static string CurrentPath { get; private set; }

	// Microseconds on the Godot PC clock since the program started
	public static long NowUs => (long)((Stopwatch.GetTimestamp() - t0) * usPerTick);

	public static void Open(string path)
	{
		lock (openLock)
		{
			Close();
			Directory.CreateDirectory(Path.GetDirectoryName(path));
			var s = new Session();
			s.File = new StreamWriter(path, false, new UTF8Encoding(false), 1 << 16);
			s.File.WriteLine(Header);
			s.Writer = new Thread(() =>
			{
				foreach (string line in s.Lines.GetConsumingEnumerable())
					s.File.WriteLine(line);
				s.File.Flush();
				s.File.Dispose();
			});
			s.Writer.IsBackground = true;
			s.Writer.Start();
			CurrentPath = path;
			current = s;
		}
	}

	public static void Close()
	{
		lock (openLock)
		{
			Session s = current;
			if (s == null) return;
			current = null;
			s.Lines.CompleteAdding();
			s.Writer.Join(10000);
			CurrentPath = null;
		}
	}

	private static void Add(string line)
	{
		Session s = current;
		if (s == null) return;
		try { s.Lines.Add(line); }
		catch (InvalidOperationException) { s.Dropped++; } // closed while writing
	}

	public static void Frame(string dir, uint seq, uint plcTsUs, float[] values, int count)
	{
		if (current == null) return;
		var sb = new StringBuilder(256);
		sb.Append(NowUs.ToString(CultureInfo.InvariantCulture)).Append(',').Append(dir).Append(',')
			.Append(seq.ToString(CultureInfo.InvariantCulture)).Append(',')
			.Append(plcTsUs.ToString(CultureInfo.InvariantCulture)).Append(',');
		AppendFields(sb, values, count);
		Add(sb.ToString());
	}

	public static void Event(string dir, int id, float value)
	{
		if (current == null) return;
		var sb = new StringBuilder(128);
		sb.Append(NowUs.ToString(CultureInfo.InvariantCulture)).Append(',').Append(dir).Append(",,,")
			.Append(id.ToString(CultureInfo.InvariantCulture));
		AppendFields(sb, new[] { value }, 1);
		Add(sb.ToString());
	}

	public static void Mark(string text)
	{
		if (current == null) return;
		Add(NowUs.ToString(CultureInfo.InvariantCulture) + ",MARK,,," + text.Replace(',', ';') + new string(',', MaxFields));
	}

	private static void AppendFields(StringBuilder sb, float[] values, int count)
	{
		for (int i = 0; i < MaxFields; i++)
		{
			sb.Append(',');
			if (i < count)
				sb.Append(values[i].ToString("G9", CultureInfo.InvariantCulture));
		}
	}
}
