// ---- declaration ----
PROGRAM TCP_Communication
// Variables sent to Godot (arDataVariablesToSend):
//   1..6   joint positions A1..A6 (deg)
//   7      state code (0 idle, 1 cycle, 2 fault, 3 emergency)
//   8      seq of the last echo received from Godot
//   9      RTT of that echo (ms, PLC clock)
//   10..15 joint error at echo arrival: current PLC position - position applied by Godot (deg)
//   16     echo frames received
//   17     trajectory (1 = T1, 2 = T2)
//   18     send period (ms)
//   19     latency of the last state transition until Godot echoed it (ms, -1 while waiting)
//   20     state transitions counted
//   21     last fault: source + 1000 x state machine step (diagnostics)
//   22     last fault: ErrorID
// Variables received from Godot (arDataVariablesToReceive):
//   1      presence sensor
//   2..7   joint positions applied by Godot in the frame it echoed
//   8      state code shown by Godot
VAR
	fbDigitalTwinTCPCommunication		:	FB_DigitalTwinTCPCommunication;
	stDigitalTwinConfiguration			:	ST_DigitalTwinTCPConfiguration;
	stDigitalTwinData					:	ST_DigitalTwinTCPData;
	xInitializationDone					:	BOOL;

	iJoint								:	INT;
	uiCmd								:	UINT;
	rCmdValue							:	REAL;
	udiNowUs							:	UDINT;
	usiLastStateCode					:	USINT;
	udiTransitionCount					:	UDINT;
	udiTransitionUs						:	UDINT;
	xAwaitTransitionEcho				:	BOOL;
	rTransitionLatencyMs				:	REAL;
	rRttMs								:	REAL;
	arJointErrorDeg						:	ARRAY [1..6] OF REAL;
END_VAR

// ---- implementation ----
IF NOT xInitializationDone THEN
	stDigitalTwinConfiguration.sIpAddress			:=	'127.0.0.1';
	stDigitalTwinConfiguration.uiPort				:=	50003;
	stDigitalTwinConfiguration.sDataHeader			:=	'CRD';
	stDigitalTwinConfiguration.sCommandHeader		:=	'CMD';
	xInitializationDone := TRUE;
END_IF
stDigitalTwinConfiguration.timSendDataTime := UDINT_TO_TIME(UINT_TO_UDINT(GVL_ApplicationData.uiSendPeriodMs));

//** State transitions, timed on the PLC clock **//
udiNowUs := ULINT_TO_UDINT(LTIME_TO_ULINT(LTIME()) / 1000);
IF GVL_ApplicationData.usiStateCode <> usiLastStateCode THEN
	usiLastStateCode := GVL_ApplicationData.usiStateCode;
	udiTransitionCount := udiTransitionCount + 1;
	udiTransitionUs := udiNowUs;
	xAwaitTransitionEcho := TRUE;
	rTransitionLatencyMs := -1.0;
END_IF

//** Data to Godot **//
stDigitalTwinData.uiNumberOfVariablesToSend := 22;
// 21 fault source + 1000 x uiState at the fault, 22 ErrorID (diagnostics, see PLC_PRG.uiFaultSource)
stDigitalTwinData.arDataVariablesToSend[21] := UINT_TO_REAL(PLC_PRG.uiFaultSource) + 1000.0 * UINT_TO_REAL(PLC_PRG.uiFaultState);
stDigitalTwinData.arDataVariablesToSend[22] := UDINT_TO_REAL(PLC_PRG.udiFaultErrorId);
FOR iJoint := 1 TO 6 DO
	stDigitalTwinData.arDataVariablesToSend[iJoint] := GVL_ApplicationData.RobotJointPositions[iJoint];
	stDigitalTwinData.arDataVariablesToSend[iJoint + 9] := arJointErrorDeg[iJoint];
END_FOR
stDigitalTwinData.arDataVariablesToSend[7] := USINT_TO_REAL(GVL_ApplicationData.usiStateCode);
stDigitalTwinData.arDataVariablesToSend[8] := UDINT_TO_REAL(stDigitalTwinData.udiEchoSeq);
stDigitalTwinData.arDataVariablesToSend[9] := rRttMs;
stDigitalTwinData.arDataVariablesToSend[16] := UDINT_TO_REAL(stDigitalTwinData.udiEchoCount);
stDigitalTwinData.arDataVariablesToSend[17] := UINT_TO_REAL(GVL_ApplicationData.uiTrajectory);
stDigitalTwinData.arDataVariablesToSend[18] := UINT_TO_REAL(GVL_ApplicationData.uiSendPeriodMs);
stDigitalTwinData.arDataVariablesToSend[19] := rTransitionLatencyMs;
stDigitalTwinData.arDataVariablesToSend[20] := UDINT_TO_REAL(udiTransitionCount);

fbDigitalTwinTCPCommunication(i_xEnable:= TRUE, i_xPickObject:= GVL_ApplicationData.xPickObject, iq_stConfiguration:= stDigitalTwinConfiguration, iq_stData:= stDigitalTwinData);

GVL_ApplicationData.xPresenceSensor := stDigitalTwinData.arDataVariablesToReceive[1] <> 0;

//** Echo from Godot: RTT, joint error and state confirmation **//
IF stDigitalTwinData.xNewEcho THEN
	rRttMs := UDINT_TO_REAL(stDigitalTwinData.udiRttUs) / 1000.0;
	FOR iJoint := 1 TO 6 DO
		arJointErrorDeg[iJoint] := GVL_ApplicationData.RobotJointPositions[iJoint] - stDigitalTwinData.arDataVariablesToReceive[iJoint + 1];
	END_FOR
	// Godot shows the new state when it echoes a frame sent after the transition carrying that state
	IF xAwaitTransitionEcho
		AND REAL_TO_USINT(stDigitalTwinData.arDataVariablesToReceive[8]) = GVL_ApplicationData.usiStateCode
		AND UDINT_TO_DINT(stDigitalTwinData.udiEchoTimestampUs - udiTransitionUs) >= 0 THEN
		rTransitionLatencyMs := UDINT_TO_REAL(stDigitalTwinData.udiEchoReceiveUs - udiTransitionUs) / 1000.0;
		xAwaitTransitionEcho := FALSE;
	END_IF
END_IF

//** Commands from Godot **//
FOR uiCmd := 1 TO stDigitalTwinData.uiCommandCount DO
	rCmdValue := stDigitalTwinData.arCommandValue[uiCmd];
	CASE stDigitalTwinData.ausiCommandId[uiCmd] OF
		GVL_DigitalTwinConstants.CmdStart:
			GVL_ApplicationData.xCmdStart := TRUE;
		GVL_DigitalTwinConstants.CmdStop:
			GVL_ApplicationData.xCmdStop := TRUE;
		GVL_DigitalTwinConstants.CmdEmergency:
			GVL_ApplicationData.xCmdEmergency := TRUE;
		GVL_DigitalTwinConstants.CmdReset:
			GVL_ApplicationData.xCmdReset := TRUE;
		GVL_DigitalTwinConstants.CmdInjectFault:
			GVL_ApplicationData.xCmdInjectFault := TRUE;
		GVL_DigitalTwinConstants.CmdSetTrajectory:
			// only while idle, so a run never changes trajectory halfway
			IF GVL_ApplicationData.usiStateCode = GVL_DigitalTwinConstants.StateIdle AND (rCmdValue = 1.0 OR rCmdValue = 2.0) THEN
				GVL_ApplicationData.uiTrajectory := REAL_TO_UINT(rCmdValue);
			END_IF
		GVL_DigitalTwinConstants.CmdSetSendPeriod:
			IF rCmdValue >= 2.0 AND rCmdValue <= 1000.0 THEN
				GVL_ApplicationData.uiSendPeriodMs := REAL_TO_UINT(rCmdValue);
			END_IF
	END_CASE
END_FOR
