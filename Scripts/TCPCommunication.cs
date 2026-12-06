using Godot;
using System;
using System.Net.Sockets;
using System.Threading;

public partial class TCPCommunication : Node
{
	// TCP
	private TcpClient socketConnection;
	private NetworkStream stream;
	private Thread clientReceiveThread;

	// UI Elements
	[Export]
	private TextEdit serverIpAddressText, serverPortText;
	[Export]
	private Button connectButton, disconnectButton;
	[Export]
	public String serverIpAddress = "127.0.0.1";
	[Export]
	public int serverPort = 50003;
	private volatile bool isConnected;
	private volatile bool closingByUser;

	public bool Connected => isConnected;
	public int ConnectionCount { get; private set; }
	public int DisconnectionCount { get; private set; }

	// Seconds between CRD frames sent to the PLC (only without CommData.TimestampedFrames;
	// with it, one echo is sent per PLC frame applied)
	[Export]
	public float sendTime = 0.05f;
	private double sendTimer;

	[Export]
	private CommData commData;

	private void SetServerIpAddress() {serverIpAddress = serverIpAddressText.Text;}
	private void SetServerPort()
	{
		if (int.TryParse(serverPortText.Text, out int port)) serverPort = port;
	}


	public void ConnectToTcpServer()
	{
		if (isConnected)
			return;
		closingByUser = false;
		try
		{

			socketConnection = new TcpClient(serverIpAddress, serverPort);
			socketConnection.ReceiveBufferSize = 1024;
			socketConnection.NoDelay = true;
			commData.ResetStream();

			clientReceiveThread = new Thread(new ThreadStart(ListenForData));
			clientReceiveThread.IsBackground = true;
			clientReceiveThread.Start();

			isConnected = true;
			ConnectionCount++;
			ExperimentLog.Mark("connect");
		}
		catch(Exception e)
		{
			isConnected = false;
			GD.Print($"TCP connect to {serverIpAddress}:{serverPort} failed: {e.Message}. Is the PLC application in Run?");
		}
	}

	public void CloseConnection()
	{
		if (!isConnected)
			return;
		closingByUser = true;
		stream?.Close();
		socketConnection?.Close();
		isConnected = false;
		ExperimentLog.Mark("disconnect_by_user");
	}

	private void ListenForData()
	{
		byte[] buffer = new byte[1024];
		try
		{
			using (stream = socketConnection.GetStream())
			{
				int length;
				while ((length = stream.Read(buffer, 0, buffer.Length)) != 0)
				{
					commData.Feed(buffer, length);
				}
			}
			// Server closed the connection
			LostConnection("closed_by_plc");
		} catch (Exception e)
		{
			// Closing the socket on Disconnect aborts the blocking Read; that is expected
			if (!closingByUser)
			{
				GD.Print(e);
				LostConnection("receive_error");
			}
			isConnected = false;
		}
	}

	private void LostConnection(string reason)
	{
		if (closingByUser || !isConnected) { isConnected = false; return; }
		isConnected = false;
		DisconnectionCount++;
		ExperimentLog.Mark("disconnect " + reason);
	}

	private void Write(byte[] data, int length)
	{
		try
		{
			socketConnection.GetStream().Write(data, 0, length);
		}
		catch (Exception e)
		{
			if (!closingByUser)
			{
				GD.Print($"TCP send failed: {e.Message}");
				LostConnection("send_error");
			}
			isConnected = false;
		}
	}

	private void SendData()
	{
		Write(commData.SendBytes, commData.SendLength);
		if (commData.TimestampedFrames)
			ExperimentLog.Frame("TX", commData.AppliedSeq, commData.AppliedTimestampUs, commData.SendVariables, commData.NumberOfSendVariables);
	}

	// Command to the PLC: see GVL_DigitalTwinConstants.Cmd* in the experiment project
	public void SendCommand(byte id, float value = 0f)
	{
		ExperimentLog.Event("CMD", id, value);
		if (!isConnected)
		{
			ExperimentLog.Mark("command_not_sent_disconnected");
			return;
		}
		byte[] frame = commData.BuildCommand(id, value);
		Write(frame, frame.Length);
	}

	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
		// After CommData and every node that applies the received values
		ProcessPriority = 100;
		serverIpAddressText.Text = serverIpAddress;
		serverPortText.Text = serverPort.ToString();
		ConnectToTcpServer();
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
		connectButton.Visible = !isConnected;
		disconnectButton.Visible = isConnected;

		if (!isConnected)
			return;

		if (commData.TimestampedFrames)
		{
			// Echo once per PLC frame applied in this Godot frame
			if (commData.HasNewApplied)
			{
				commData.HasNewApplied = false;
				SendData();
			}
			return;
		}

		sendTimer += delta;
		if (sendTimer >= sendTime)
		{
			sendTimer = 0;
			SendData();
		}
	}

	public override void _ExitTree()
	{
		CloseConnection();
	}
}
