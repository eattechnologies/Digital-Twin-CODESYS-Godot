using Godot;
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Text;

// Holds the data exchanged with the PLC.
// Frames (both directions, little-endian):
//   "CRD" + N (1 byte) + N x REAL32                          -> TimestampedFrames = false (v2 cartesian PLC)
//   "CRD" + N (1 byte) + seq UDINT + ts UDINT + N x REAL32   -> TimestampedFrames = true (v3 experiment PLC)
//   "EVT" + event id (1 byte)                                -> PLC to Godot only (see GVL_DigitalTwinConstants.EventId*)
// With TimestampedFrames the frame sent back is an echo of the last applied frame:
//   seq and ts of that frame + [0] presence sensor, [1..6] joints applied, [7] state code shown.
public partial class CommData : Node
{
	public const int EventPickObject = 1;
	public const int EventPlaceObject = 2;

	// Indexes in ReceiveVariables (0-based) of the experiment PLC frame
	public const int RxStateIndex = 6;
	public const int RxTrajectoryIndex = 16;
	public const int RxSendPeriodIndex = 17;

	[Export]
	private String dataHeader = "CRD";
	[Export]
	private String eventHeader = "EVT";
	[Export]
	private String commandHeader = "CMD";

	[Export]
	public bool TimestampedFrames = false;

	[Export]
	public byte[] ReceiveBytes = new byte[1024];

	// Values applied this frame. With TimestampedFrames it is a snapshot taken at the start of the frame,
	// so every node reads the same PLC frame.
	[Export]
	public float[] ReceiveVariables = new float[64];

	public byte[] SendBytes = new byte[1024];

	[Export]
	public float[] SendVariables = new float[64];
	[Export]
	public int NumberOfSendVariables = 1;

	// Bytes of the CRD frame to send
	public int SendLength => dataHeader.Length + 1 + (TimestampedFrames ? 8 : 0) + NumberOfSendVariables * 4;

	// Experiment frame applied this Godot frame
	public uint AppliedSeq { get; private set; }
	public uint AppliedTimestampUs { get; private set; }
	public bool HasNewApplied { get; set; }
	public long FramesReceived { get; private set; }

	private readonly List<EventSubscriber> eventSubscribers = new List<EventSubscriber>();
	private readonly ConcurrentQueue<int> pendingEvents = new ConcurrentQueue<int>();
	private readonly object parseLock = new object();
	private readonly byte[] streamBuffer = new byte[4096];
	private int streamCount = 0;

	// Latest frame from the receive thread, guarded by parseLock
	private readonly float[] latestVariables = new float[64];
	private int latestCount;
	private uint latestSeq, latestTs;
	private bool latestNew;

	public override void _Ready()
	{
		// Snapshot before any node reads ReceiveVariables in this frame
		ProcessPriority = -100;
	}

	// Called from the receive thread with whatever the socket delivered.
	// TCP is a byte stream: a read may hold several frames or part of one,
	// so frames are parsed out of an accumulating buffer.
	public void Feed(byte[] data, int length)
	{
		lock (parseLock)
		{
			if (length > streamBuffer.Length - streamCount)
				streamCount = 0; // overflow, resync on the next frame
			Buffer.BlockCopy(data, 0, streamBuffer, streamCount, length);
			streamCount += length;

			int pos = 0;
			while (true)
			{
				int frameSize = TryParseFrame(pos);
				if (frameSize == 0) break;                     // incomplete, wait for more bytes
				if (frameSize < 0) { pos++; continue; }        // garbage, resync one byte at a time
				pos += frameSize;
			}

			if (pos > 0)
			{
				streamCount -= pos;
				Buffer.BlockCopy(streamBuffer, pos, streamBuffer, 0, streamCount);
			}
		}
	}

	// Drops any partial frame, for a new connection
	public void ResetStream()
	{
		lock (parseLock) { streamCount = 0; }
	}

	// Returns frame size when a frame was consumed, 0 if more bytes are needed, -1 if no header matches.
	private int TryParseFrame(int pos)
	{
		int available = streamCount - pos;

		if (HeaderAt(pos, dataHeader))
		{
			int countIndex = pos + dataHeader.Length;
			if (available < dataHeader.Length + 1) return 0;
			int n = streamBuffer[countIndex];
			if (n > ReceiveVariables.Length) return -1;
			int extra = TimestampedFrames ? 8 : 0;
			int size = dataHeader.Length + 1 + extra + n * 4;
			if (available < size) return 0;
			if (TimestampedFrames)
			{
				latestSeq = BitConverter.ToUInt32(streamBuffer, countIndex + 1);
				latestTs = BitConverter.ToUInt32(streamBuffer, countIndex + 5);
				Buffer.BlockCopy(streamBuffer, countIndex + 9, latestVariables, 0, n * 4);
				latestCount = n;
				latestNew = true;
				FramesReceived++;
				ExperimentLog.Frame("RX", latestSeq, latestTs, latestVariables, n);
			}
			else
			{
				Buffer.BlockCopy(streamBuffer, countIndex + 1, ReceiveVariables, 0, n * 4);
			}
			return size;
		}

		if (HeaderAt(pos, eventHeader))
		{
			int size = eventHeader.Length + 1;
			if (available < size) return 0;
			int eventId = streamBuffer[pos + eventHeader.Length];
			pendingEvents.Enqueue(eventId);
			ExperimentLog.Event("EVT", eventId, 0f);
			return size;
		}

		// A partial header at the end of the buffer may still become a valid one
		if (available < Math.Max(dataHeader.Length, eventHeader.Length)
			&& (PartialHeaderAt(pos, dataHeader) || PartialHeaderAt(pos, eventHeader)))
			return 0;

		return -1;
	}

	private bool HeaderAt(int pos, String header)
	{
		if (streamCount - pos < header.Length) return false;
		for (int i = 0; i < header.Length; i++)
			if (streamBuffer[pos + i] != (byte)header[i]) return false;
		return true;
	}

	private bool PartialHeaderAt(int pos, String header)
	{
		int n = streamCount - pos;
		for (int i = 0; i < n; i++)
			if (streamBuffer[pos + i] != (byte)header[i]) return false;
		return true;
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
		if (TimestampedFrames)
		{
			lock (parseLock)
			{
				if (latestNew)
				{
					Array.Copy(latestVariables, ReceiveVariables, latestCount);
					AppliedSeq = latestSeq;
					AppliedTimestampUs = latestTs;
					latestNew = false;
					HasNewApplied = true;
				}
			}
		}

		while (pendingEvents.TryDequeue(out int eventId))
		{
			GD.Print("Event Received " + eventId.ToString());
			foreach (EventSubscriber eventSubscriber in eventSubscribers)
				eventSubscriber.Notify(eventId);
		}

		AssemblySendBytes();
	}

	public void Subscribe(EventSubscriber eventSubscriber)
	{
		eventSubscribers.Add(eventSubscriber);
	}

	private void AssemblySendBytes()
	{
		int offset = dataHeader.Length;
		for (int i = 0; i < dataHeader.Length; i++)
		{
			SendBytes[i] = (byte) dataHeader[i];
		}
		if (TimestampedFrames)
		{
			// [0] presence sensor is written by PresenceSensor
			NumberOfSendVariables = 8;
			for (int i = 0; i < 6; i++)
				SendVariables[1 + i] = ReceiveVariables[i];
			SendVariables[7] = ReceiveVariables[RxStateIndex];
			SendBytes[offset] = (byte) NumberOfSendVariables;
			BitConverter.TryWriteBytes(new Span<byte>(SendBytes, offset + 1, 4), AppliedSeq);
			BitConverter.TryWriteBytes(new Span<byte>(SendBytes, offset + 5, 4), AppliedTimestampUs);
			Buffer.BlockCopy(SendVariables, 0, SendBytes, offset + 9, NumberOfSendVariables * 4);
		}
		else
		{
			SendBytes[offset] = (byte) NumberOfSendVariables;
			Buffer.BlockCopy(SendVariables, 0, SendBytes, offset + 1, NumberOfSendVariables * 4);
		}
	}

	// "CMD" + id (1 byte) + value (REAL32)
	public byte[] BuildCommand(byte id, float value)
	{
		byte[] frame = new byte[commandHeader.Length + 5];
		for (int i = 0; i < commandHeader.Length; i++)
			frame[i] = (byte) commandHeader[i];
		frame[commandHeader.Length] = id;
		BitConverter.TryWriteBytes(new Span<byte>(frame, commandHeader.Length + 1, 4), value);
		return frame;
	}
}
