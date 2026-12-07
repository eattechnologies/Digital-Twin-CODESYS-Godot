using Godot;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Threading.Tasks;

// Runs the experiment matrix against the experiment PLC project and writes one CSV per run.
// Command line (arguments after "--"):
//   --experiment=matrix  [--trajectories=1,2] [--periods=10,20,50,100] [--runs=10] [--duration=60] [--first-run=1]
//   --experiment=long    [--trajectory=1] [--period=20] [--duration=7200]
//   --out=<folder>       (default res://data/runs)
//   --quit               quit Godot when done
// Matrix runs follow the event schedule below (times scaled to --duration, 60 s = as written).
// Operator panel buttons (top right) or keys: F1 start, F2 stop, F3 emergency, F4 reset, F5 inject fault.
public partial class ExperimentRunner : Node
{
	// Same ids as GVL_DigitalTwinConstants in the experiment PLC project
	public const byte CmdStart = 1, CmdStop = 2, CmdEmergency = 3, CmdReset = 4, CmdInjectFault = 5;
	public const byte CmdSetTrajectory = 10, CmdSetSendPeriod = 11;

	[Export] private CommData commData;
	[Export] private TCPCommunication tcp;
	// Used when the command line has no --experiment (e.g. running from the editor). Empty = manual.
	[Export] private string autoExperiment = "";

	private static readonly (double time, byte cmd)[] Schedule60 =
	{
		(0, CmdStart), (30, CmdInjectFault), (33, CmdReset), (35, CmdStart),
		(45, CmdEmergency), (48, CmdReset), (50, CmdStart), (60, CmdStop),
	};
	private const double TailSeconds = 3.0;   // keep logging after the last command

	private Dictionary<string, string> args;
	private bool busy;

	public override void _Ready()
	{
		args = ParseArgs(OS.GetCmdlineUserArgs());
		BuildControlPanel();
		string experiment = args.TryGetValue("experiment", out var e) ? e : autoExperiment;
		if (experiment == "matrix" || experiment == "long")
			_ = RunExperiment(experiment);
		else if (args.TryGetValue("screenshot", out var shot))
			_ = TakeScreenshots(shot);
	}

	// --screenshot=<folder> [--trajectory=1] [--shots=4] [--interval=2.5]
	// Starts the robot and saves the rendered viewport (only Godot's own image, not the desktop).
	private async Task TakeScreenshots(string folder)
	{
		try
		{
			System.IO.Directory.CreateDirectory(folder);
			await EnsureConnected(30);
			tcp.SendCommand(CmdStop);
			await Wait(0.5);
			tcp.SendCommand(CmdReset);
			await WaitUntil(() => State() == 0, 15);
			tcp.SendCommand(CmdSetTrajectory, IntArg("trajectory", 1));
			tcp.SendCommand(CmdSetSendPeriod, 20);
			await Wait(1.0);
			tcp.SendCommand(CmdStart);
			await Wait(6.0);
			int shots = IntArg("shots", 4);
			double interval = DoubleArg("interval", 2.5);
			for (int i = 1; i <= shots; i++)
			{
				await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
				string path = System.IO.Path.Combine(folder, $"cena_{i:00}.png");
				GetViewport().GetTexture().GetImage().SavePng(path);
				GD.Print("[Screenshot] saved " + path);
				await Wait(interval);
			}
			if (args.ContainsKey("fault"))
			{
				tcp.SendCommand(CmdInjectFault);
				await Wait(1.5);
				await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
				GetViewport().GetTexture().GetImage().SavePng(System.IO.Path.Combine(folder, "cena_falha.png"));
				GD.Print("[Screenshot] saved fault");
				tcp.SendCommand(CmdReset);
			}
			tcp.SendCommand(CmdStop);
			await Wait(1.0);
		}
		catch (Exception ex)
		{
			GD.PrintErr("[Screenshot] aborted: " + ex.Message);
		}
		GetTree().Quit();
	}

	// Operator push-button panel (top right). Same commands as F1 to F5.
	private void BuildControlPanel()
	{
		var layer = new CanvasLayer();
		AddChild(layer);
		var box = new VBoxContainer();
		box.SetAnchorsPreset(Control.LayoutPreset.TopRight);
		box.OffsetLeft = -230; box.OffsetTop = 20; box.OffsetRight = -20;
		box.AddThemeConstantOverride("separation", 8);
		layer.AddChild(box);
		var title = new Label { Text = "Botoeira do operador", HorizontalAlignment = HorizontalAlignment.Center };
		box.AddChild(title);
		(string text, byte cmd, Color color)[] buttons =
		{
			("Partida (F1)", CmdStart, new Color(0.18f, 0.6f, 0.25f)),
			("Parada (F2)", CmdStop, new Color(0.35f, 0.35f, 0.35f)),
			("EMERGÊNCIA (F3)", CmdEmergency, new Color(0.8f, 0.1f, 0.1f)),
			("Rearme (F4)", CmdReset, new Color(0.15f, 0.4f, 0.75f)),
			("Injetar falha (F5)", CmdInjectFault, new Color(0.85f, 0.55f, 0.1f)),
		};
		foreach (var (text, cmd, color) in buttons)
		{
			var b = new Button { Text = text, CustomMinimumSize = new Vector2(210, 44), FocusMode = Control.FocusModeEnum.None };
			var normal = new StyleBoxFlat { BgColor = color, CornerRadiusTopLeft = 8, CornerRadiusTopRight = 8, CornerRadiusBottomLeft = 8, CornerRadiusBottomRight = 8 };
			var hover = (StyleBoxFlat)normal.Duplicate(); hover.BgColor = color.Lightened(0.2f);
			var pressed = (StyleBoxFlat)normal.Duplicate(); pressed.BgColor = color.Darkened(0.3f);
			b.AddThemeStyleboxOverride("normal", normal);
			b.AddThemeStyleboxOverride("hover", hover);
			b.AddThemeStyleboxOverride("pressed", pressed);
			b.AddThemeColorOverride("font_color", Colors.White);
			b.AddThemeColorOverride("font_hover_color", Colors.White);
			b.AddThemeColorOverride("font_pressed_color", Colors.White);
			b.Pressed += () => tcp.SendCommand(cmd);
			box.AddChild(b);
		}
	}

	public override void _UnhandledInput(InputEvent @event)
	{
		if (@event is not InputEventKey key || !key.Pressed || key.Echo) return;
		switch (key.Keycode)
		{
			case Key.F1: tcp.SendCommand(CmdStart); break;
			case Key.F2: tcp.SendCommand(CmdStop); break;
			case Key.F3: tcp.SendCommand(CmdEmergency); break;
			case Key.F4: tcp.SendCommand(CmdReset); break;
			case Key.F5: tcp.SendCommand(CmdInjectFault); break;
		}
	}

	private async Task RunExperiment(string experiment)
	{
		if (busy) return;
		busy = true;
		string outDir = args.TryGetValue("out", out var o) ? o : ProjectSettings.GlobalizePath("res://data/runs");
		try
		{
			if (experiment == "matrix")
			{
				int[] trajectories = IntList("trajectories", "1,2");
				int[] periods = IntList("periods", "10,20,50,100");
				int runs = IntArg("runs", 10);
				int firstRun = IntArg("first-run", 1);
				double duration = DoubleArg("duration", 60);
				int total = trajectories.Length * periods.Length * (runs - firstRun + 1), done = 0;
				for (int r = firstRun; r <= runs; r++)          // run index outermost: a stop halfway still covers every case
					foreach (int t in trajectories)
						foreach (int p in periods)
						{
							done++;
							GD.Print($"[Experiment] run {done}/{total}: T{t} P{p} R{r:00}");
							string file = $"T{t}_P{p}_R{r:00}_{Stamp()}.csv";
							await RunOne(t, p, duration, true, System.IO.Path.Combine(outDir, file));
						}
			}
			else
			{
				int t = IntArg("trajectory", 1);
				int p = IntArg("period", 20);
				double duration = DoubleArg("duration", 7200);
				string file = $"LONG_T{t}_P{p}_{Stamp()}.csv";
				await RunOne(t, p, duration, false, System.IO.Path.Combine(outDir, file));
			}
			GD.Print("[Experiment] finished");
		}
		catch (Exception ex)
		{
			GD.PrintErr("[Experiment] aborted: " + ex.Message);
			ExperimentLog.Mark("aborted " + ex.Message);
			ExperimentLog.Close();
		}
		busy = false;
		if (args.ContainsKey("quit"))
			GetTree().Quit();
	}

	private async Task RunOne(int trajectory, int periodMs, double duration, bool withEvents, string path)
	{
		await EnsureConnected(30);

		// Bring the PLC to idle with the run settings
		tcp.SendCommand(CmdStop);
		await Wait(0.5);
		tcp.SendCommand(CmdReset);
		if (!await WaitUntil(() => State() == 0, 15))
		{
			tcp.SendCommand(CmdReset);
			if (!await WaitUntil(() => State() == 0, 15))
				throw new Exception($"PLC did not reach idle (state {State()})");
		}
		tcp.SendCommand(CmdSetTrajectory, trajectory);
		tcp.SendCommand(CmdSetSendPeriod, periodMs);
		if (!await WaitUntil(() => (int)commData.ReceiveVariables[CommData.RxTrajectoryIndex] == trajectory
			&& (int)commData.ReceiveVariables[CommData.RxSendPeriodIndex] == periodMs, 10))
			throw new Exception("PLC did not accept trajectory/period");
		await Wait(1.0);

		ExperimentLog.Open(path);
		ExperimentLog.Mark($"run_start trajectory={trajectory} period_ms={periodMs} duration_s={duration} events={withEvents}");
		ExperimentLog.Mark($"godot_version={Engine.GetVersionInfo()["string"]} vsync={DisplayServer.WindowGetVsyncMode()} max_fps={Engine.MaxFps}");

		var schedule = withEvents
			? Schedule60.Select(s => (time: s.time * duration / 60.0, s.cmd)).ToList()
			: new List<(double time, byte cmd)> { (0, CmdStart), (duration, CmdStop) };
		int next = 0;
		double start = Now();
		double nextFps = 1, nextReconnect = 0;
		int framesAtStart = Engine.GetFramesDrawn();

		while (true)
		{
			double t = Now() - start;
			while (next < schedule.Count && t >= schedule[next].time)
			{
				tcp.SendCommand(schedule[next].cmd);
				next++;
			}
			if (t >= nextFps)
			{
				ExperimentLog.Mark($"fps={Engine.GetFramesPerSecond().ToString(CultureInfo.InvariantCulture)}");
				nextFps += 1;
			}
			if (!tcp.Connected && t >= nextReconnect)
			{
				tcp.ConnectToTcpServer();       // logs "connect" on success
				nextReconnect = t + 1;
			}
			if (next >= schedule.Count && t >= duration + TailSeconds)
				break;
			await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
		}

		ExperimentLog.Mark($"run_end frames_drawn={Engine.GetFramesDrawn() - framesAtStart} connections={tcp.ConnectionCount} disconnections={tcp.DisconnectionCount}");
		ExperimentLog.Close();
		GD.Print("[Experiment] saved " + path);
		await Wait(2.0);
	}

	private async Task EnsureConnected(double timeout)
	{
		double end = Now() + timeout;
		while (!tcp.Connected)
		{
			if (Now() > end) throw new Exception("no connection to the PLC");
			tcp.ConnectToTcpServer();
			if (!tcp.Connected) await Wait(1.0);
		}
		// wait for frames from this connection
		long frames = commData.FramesReceived;
		if (!await WaitUntil(() => commData.FramesReceived > frames + 5, 10))
			throw new Exception("connected but no frames from the PLC (is it the experiment project?)");
	}

	private int State() => (int)commData.ReceiveVariables[CommData.RxStateIndex];

	private static double Now() => ExperimentLog.NowUs / 1e6;

	private async Task Wait(double seconds)
	{
		await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
	}

	private async Task<bool> WaitUntil(Func<bool> condition, double timeout)
	{
		double end = Now() + timeout;
		while (!condition())
		{
			if (Now() > end) return false;
			await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
		}
		return true;
	}

	private static string Stamp() => DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture);

	private static Dictionary<string, string> ParseArgs(string[] raw)
	{
		var d = new Dictionary<string, string>();
		foreach (string a in raw)
		{
			string s = a.TrimStart('-');
			int eq = s.IndexOf('=');
			if (eq < 0) d[s] = "";
			else d[s.Substring(0, eq)] = s.Substring(eq + 1);
		}
		return d;
	}

	private int IntArg(string name, int def) => args.TryGetValue(name, out var v) ? int.Parse(v, CultureInfo.InvariantCulture) : def;
	private double DoubleArg(string name, double def) => args.TryGetValue(name, out var v) ? double.Parse(v, CultureInfo.InvariantCulture) : def;
	private int[] IntList(string name, string def) =>
		(args.TryGetValue(name, out var v) ? v : def).Split(',').Select(x => int.Parse(x.Trim(), CultureInfo.InvariantCulture)).ToArray();
}
