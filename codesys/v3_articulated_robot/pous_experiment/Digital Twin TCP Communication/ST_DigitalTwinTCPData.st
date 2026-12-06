// ---- declaration ----
TYPE ST_DigitalTwinTCPData :
STRUCT
	uiNumberOfVariablesToSend		:	UINT;
	arDataVariablesToSend			:	ARRAY [1..GVL_DigitalTwinConstants.MaxNumberOfVariablesToSend] OF REAL;
	uiNumberOfVariablesToReceive	:	UINT;
	arDataVariablesToReceive		:	ARRAY [1..GVL_DigitalTwinConstants.MaxNumberOfVariablesToReceive] OF REAL;

	// ---- Experiment data, filled by FB_DigitalTwinTCPCommunication ----
	// CRD frame: header + N (1 byte) + seq (UDINT) + timestamp (UDINT, us) + N x REAL, little-endian
	udiSendSeq						:	UDINT;	// seq of the last CRD frame sent
	udiSendTimestampUs				:	UDINT;	// PLC clock (us, wraps every ~71 min) of the last CRD frame sent
	xNewEcho						:	BOOL;	// TRUE during the cycle a new echo frame arrived
	udiEchoSeq						:	UDINT;	// seq echoed back by Godot
	udiEchoTimestampUs				:	UDINT;	// timestamp echoed back by Godot
	udiEchoReceiveUs				:	UDINT;	// PLC clock when the echo arrived
	udiRttUs						:	UDINT;	// udiEchoReceiveUs - udiEchoTimestampUs
	udiEchoCount					:	UDINT;	// echo frames received since the application started
	udiConnectionCount				:	UDINT;	// accepted connections since the application started
	udiBytesDiscarded				:	UDINT;	// bytes skipped while resynchronising the stream

	// Commands received this cycle ("CMD" frames)
	uiCommandCount					:	UINT;
	ausiCommandId					:	ARRAY [1..GVL_DigitalTwinConstants.CommandQueueSize] OF USINT;
	arCommandValue					:	ARRAY [1..GVL_DigitalTwinConstants.CommandQueueSize] OF REAL;
END_STRUCT
END_TYPE
