// ---- declaration ----
{attribute 'qualified_only'}
VAR_GLOBAL CONSTANT
	MaxNumberOfVariablesToSend			:	UINT	:=	22;
	MaxNumberOfVariablesToReceive		:	UINT	:=	16;
	ByteArraySize						:	UINT	:= 	1024;
	StreamBufferSize					:	UINT	:=	4096;
	CommandQueueSize					:	UINT	:=	8;

	EventIdPickObject					:	USINT	:= 1;
	EventIdPlaceObject					:	USINT	:= 2;

	// Operator and experiment commands (Godot -> PLC frame "CMD" + id (1 byte) + value (REAL))
	CmdStart							:	USINT	:= 1;
	CmdStop								:	USINT	:= 2;
	CmdEmergency						:	USINT	:= 3;
	CmdReset							:	USINT	:= 4;
	CmdInjectFault						:	USINT	:= 5;
	CmdSetTrajectory					:	USINT	:= 10;
	CmdSetSendPeriod					:	USINT	:= 11;

	// Machine state codes sent to Godot
	StateIdle							:	USINT	:= 0;
	StateCycle							:	USINT	:= 1;
	StateFault							:	USINT	:= 2;
	StateEmergency						:	USINT	:= 3;
END_VAR
