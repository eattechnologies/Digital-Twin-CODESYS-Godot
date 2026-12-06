// ---- declaration ----
FUNCTION_BLOCK FB_DigitalTwinTCPCommunication
// Frames (little-endian):
//   PLC -> Godot  "CRD" + N (1 byte) + seq (UDINT) + timestamp us (UDINT) + N x REAL
//   Godot -> PLC  "CRD" + N (1 byte) + echoed seq (UDINT) + echoed timestamp (UDINT) + N x REAL
//   PLC -> Godot  "EVT" + event id (1 byte)
//   Godot -> PLC  "CMD" + command id (1 byte) + value (REAL)
VAR_INPUT
	i_xEnable			:	BOOL;
	i_xPickObject		:	BOOL;
END_VAR
VAR_OUTPUT
END_VAR
VAR
	fbTcpServer			:	NBS.TCP_Server;
	fbTcpConnection		:	NBS.TCP_Connection;
	fbIpAddress			:	NBS.IPv4Address;
	xEnableConnection	:	BOOL;
	xWasActive			:	BOOL;
	abSendData			:	ARRAY [1..GVL_DigitalTwinConstants.ByteArraySize] OF BYTE;
	udiSendDataSize		:	UDINT;
	abReceiveData		:	ARRAY [1..GVL_DigitalTwinConstants.ByteArraySize] OF BYTE;
	udiReceiveDataSize	:	UDINT;
	abStream			:	ARRAY [1..GVL_DigitalTwinConstants.StreamBufferSize] OF BYTE;
	udiStreamCount		:	UDINT;
	iIndex				:	INT;
	fbPickEdge			:	R_TRIG;
	fbPlaceEdge			:	F_TRIG;
	udiNowUs			:	UDINT;	// PLC clock in us, read once per call
	udiNextSendUs		:	UDINT;
	udiPeriodUs			:	UDINT;
END_VAR
VAR_IN_OUT
	iq_stConfiguration	:	ST_DigitalTwinTCPConfiguration;
	iq_stData			:	ST_DigitalTwinTCPData;
END_VAR

// ---- implementation ----
udiNowUs := ULINT_TO_UDINT(LTIME_TO_ULINT(LTIME()) / 1000);
iq_stData.xNewEcho := FALSE;
iq_stData.uiCommandCount := 0;

// Handle Socket Closed
IF fbTcpConnection._xSocketClosed THEN
	xEnableConnection := FALSE;
ELSIF i_xEnable THEN
	xEnableConnection := TRUE;
ELSE
	xEnableConnection := FALSE;
END_IF

// Ip Address Assignment
IF fbIpAddress.ipAddress <> iq_stConfiguration.sIpAddress THEN
	fbIpAddress.SetInitialValue(ipAddress := iq_stConfiguration.sIpAddress);
END_IF

//** TCP FB Calls **//
fbTcpServer(
	xEnable:= i_xEnable,
	itfIPAddress:= fbIpAddress,
	uiPort:= iq_stConfiguration.uiPort);

fbTcpConnection(
	xEnable:= xEnableConnection,
	itfServer:= fbTcpServer);

//** New connection: empty the receive stream and send right away **//
IF fbTcpConnection.xActive AND NOT xWasActive THEN
	iq_stData.udiConnectionCount := iq_stData.udiConnectionCount + 1;
	udiStreamCount := 0;
	udiNextSendUs := udiNowUs;
END_IF
xWasActive := fbTcpConnection.xActive;

//** Send Data to the Connected Client, one frame per send period, without drift **//
udiPeriodUs := TIME_TO_UDINT(iq_stConfiguration.timSendDataTime) * 1000;
IF udiPeriodUs = 0 THEN
	udiPeriodUs := 10000;
END_IF
IF fbTcpConnection.xActive AND UDINT_TO_DINT(udiNowUs - udiNextSendUs) >= 0 THEN
	// More than one period late (or the period changed): restart the schedule from now
	IF udiNowUs - udiNextSendUs >= udiPeriodUs THEN
		udiNextSendUs := udiNowUs;
	END_IF
	udiNextSendUs := udiNextSendUs + udiPeriodUs;
	BuildSendData();
	fbTcpConnection.Write(pData := ADR(abSendData), udiSize := udiSendDataSize);
END_IF

//** Receive data from the Connected Client, every cycle **//
// TCP is a byte stream: one read can hold several frames or part of one,
// so the bytes are appended to abStream and whole frames are parsed out of it.
IF fbTcpConnection.xActive THEN
	fbTcpConnection.Read(pData:= ADR(abReceiveData), udiSize:= SIZEOF(abReceiveData), udiCount=> udiReceiveDataSize);
	IF udiReceiveDataSize > 0 THEN
		IF udiStreamCount + udiReceiveDataSize > SIZEOF(abStream) THEN
			iq_stData.udiBytesDiscarded := iq_stData.udiBytesDiscarded + udiStreamCount;
			udiStreamCount := 0;
		END_IF
		MEMUtils.MemCpy(ADR(abStream[udiStreamCount + 1]), ADR(abReceiveData[1]), udiReceiveDataSize);
		udiStreamCount := udiStreamCount + udiReceiveDataSize;
		THIS^.ParseStream(i_udiNowUs := udiNowUs);
	END_IF
END_IF

//** Send Events (pick on rising edge, place on falling edge) **//
fbPickEdge(CLK := i_xPickObject);
fbPlaceEdge(CLK := i_xPickObject);
IF fbTcpConnection.xActive THEN
	IF fbPickEdge.Q THEN
		THIS^.SendEvent(i_usiEventId := GVL_DigitalTwinConstants.EventIdPickObject);
	ELSIF fbPlaceEdge.Q THEN
		THIS^.SendEvent(i_usiEventId := GVL_DigitalTwinConstants.EventIdPlaceObject);
	END_IF
END_IF
