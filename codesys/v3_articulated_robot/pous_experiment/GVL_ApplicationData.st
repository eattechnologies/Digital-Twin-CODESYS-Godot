// ---- declaration ----
{attribute 'qualified_only'}
VAR_GLOBAL
	RobotJointPositions			:	ARRAY 	[1..6] OF REAL;
	xPresenceSensor				:	BOOL;
	xPickObject					:	BOOL;

	// Operator commands from Godot: set by TCP_Communication, consumed (reset) by PLC_PRG
	xCmdStart					:	BOOL;
	xCmdStop					:	BOOL;
	xCmdEmergency				:	BOOL;
	xCmdReset					:	BOOL;
	xCmdInjectFault				:	BOOL;

	// Experiment configuration
	uiTrajectory				:	UINT	:=	1;		// 1 = pick and place (T1), 2 = 30 deg sweep per joint (T2)
	uiSendPeriodMs				:	UINT	:=	10;		// CRD send period to Godot

	// Machine state sent to Godot (GVL_DigitalTwinConstants.State*)
	usiStateCode				:	USINT;
END_VAR
