// ---- declaration ----
PROGRAM PLC_PRG
VAR
	xStart						:	BOOL;
	uiState						:	UINT;
	xProductSensor				:	BOOL;

	fbGroupEnable				:	MC_GroupEnable;
	fbGroupPower				:	SMC_GroupPower;
	eSmcMovementType			:	SMC_PTP_MOVEMENT_TYPE;
	eCoordSystem				:	SMC_COORD_SYSTEM	:=	SMC_COORD_SYSTEM.WCS;
	fbMoveOut					:	MC_MoveDirectAbsolute;
	xStartMoveOut				:	BOOL;
	stMoveOutTarget				:	SMC_POS_REF;
	fbMoveLinearAbsolute1		:	MC_MoveLinearAbsolute;
	xStartMoveLinearAbsolute1	:	BOOL;
	stPosTarget1				:	SMC_POS_REF;
	fbMoveLinearAbsolute2		:	MC_MoveLinearAbsolute;
	xStartMoveLinearAbsolute2	:	BOOL;
	fbMoveDirectAbsolute2		:	MC_MoveDirectAbsolute;
	xStartMoveDirectAbsolute2	:	BOOL;
	stPosTarget2				:	SMC_POS_REF;
	fbMoveLinearAbsolute3		:	MC_MoveLinearAbsolute;
	xStartMoveLinearAbsolute3	:	BOOL;
	fbMoveDirectAbsolute3		:	MC_MoveDirectAbsolute;
	xStartMoveDirectAbsolute3	:	BOOL;
	stPosTarget3				:	SMC_POS_REF;
	fbMoveLinearAbsolute4		:	MC_MoveLinearAbsolute;
	xStartMoveLinearAbsolute4	:	BOOL;
	stPosTarget4				:	SMC_POS_REF;
	fbReadActualPosition		:	MC_GroupReadActualPosition;
	fbReadActualVelocity		:	MC_GroupReadActualVelocity;
	lrVelocity					:	LREAL	:=	500.0;
	lrAcceleration				:	LREAL	:=	1000.0;
	lrDeceleration				:	LREAL	:=	1000.0;
	lrJerk						:	LREAL	:=	10000.0;
	lrTransitionZone			:	LREAL	:=	100.0;

	// ---- Experiment: T2 sweep, stop, emergency and fault handling ----
	uiActiveTrajectory			:	UINT;
	fbMoveJointOut				:	MC_MoveDirectAbsolute;
	xStartMoveJointOut			:	BOOL;
	fbMoveJointBack				:	MC_MoveDirectAbsolute;
	xStartMoveJointBack			:	BOOL;
	stJointBase					:	SMC_POS_REF;
	stJointTarget				:	SMC_POS_REF;
	iSweepJoint					:	INT;
	lrSweepAngle				:	LREAL	:=	30.0;
	fbGroupHalt					:	MC_GroupHalt;
	fbGroupStop					:	MC_GroupStop;
	fbGroupReset				:	MC_GroupReset;
	xFault						:	BOOL;
	xFaultInjected				:	BOOL;
	xClearMotionStarts			:	BOOL;
	uiFaultSource				:	UINT;	// 1 injected, 2 power, 3 enable, 4..7 MoveLinear1..4, 8..9 MoveDirect2..3, 10..11 joint sweep
	udiFaultErrorId				:	UDINT;	// ErrorID (SMC_ERROR) of that block
	uiFaultState				:	UINT;	// uiState when the fault happened
	xGroupEnabled				:	BOOL;	// group stays enabled (standby) after stop/reset; enabling again gives SMC_AXIS_GROUP_WRONG_STATE (11000)
END_VAR
// ---- implementation ----
StateMachine();
MotionCall();

GVL_ApplicationData.RobotJointPositions[1] := LREAL_TO_REAL(Axis_A1.fActPosition);
GVL_ApplicationData.RobotJointPositions[2] := LREAL_TO_REAL(Axis_A2.fActPosition);
GVL_ApplicationData.RobotJointPositions[3] := LREAL_TO_REAL(Axis_A3.fActPosition);
GVL_ApplicationData.RobotJointPositions[4] := LREAL_TO_REAL(Axis_A4.fActPosition);
GVL_ApplicationData.RobotJointPositions[5] := LREAL_TO_REAL(Axis_A5.fActPosition);
GVL_ApplicationData.RobotJointPositions[6] := LREAL_TO_REAL(Axis_A6.fActPosition);

CASE uiState OF
	0:
		GVL_ApplicationData.usiStateCode := GVL_DigitalTwinConstants.StateIdle;
	300:
		GVL_ApplicationData.usiStateCode := GVL_DigitalTwinConstants.StateEmergency;
	400, 410:
		GVL_ApplicationData.usiStateCode := GVL_DigitalTwinConstants.StateFault;
ELSE
	GVL_ApplicationData.usiStateCode := GVL_DigitalTwinConstants.StateCycle;
END_CASE
