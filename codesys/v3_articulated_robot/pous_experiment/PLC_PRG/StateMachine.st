// ---- declaration ----

// ---- implementation ----
//** Commands and faults that act in any state **//
IF GVL_ApplicationData.xCmdInjectFault THEN
	xFaultInjected := TRUE;
END_IF
xFault := xFaultInjected OR fbGroupPower.Error OR fbGroupEnable.Error
	OR fbMoveLinearAbsolute1.Error OR fbMoveLinearAbsolute2.Error OR fbMoveLinearAbsolute3.Error OR fbMoveLinearAbsolute4.Error
	OR fbMoveDirectAbsolute2.Error OR fbMoveDirectAbsolute3.Error OR fbMoveJointOut.Error OR fbMoveJointBack.Error;

IF GVL_ApplicationData.xCmdEmergency AND uiState <> 300 THEN
	xClearMotionStarts := TRUE;
	uiState := 300;
ELSIF xFault AND uiState <> 300 AND uiState <> 400 AND uiState <> 410 THEN
	xClearMotionStarts := TRUE;
	// Diagnostics: which block raised the fault and its ErrorID (sent to Godot as variables 21 and 22)
	IF xFaultInjected THEN							uiFaultSource := 1;		udiFaultErrorId := 0;
	ELSIF fbGroupPower.Error THEN					uiFaultSource := 2;		udiFaultErrorId := TO_UDINT(fbGroupPower.ErrorID);
	ELSIF fbGroupEnable.Error THEN					uiFaultSource := 3;		udiFaultErrorId := TO_UDINT(fbGroupEnable.ErrorID);
	ELSIF fbMoveLinearAbsolute1.Error THEN			uiFaultSource := 4;		udiFaultErrorId := TO_UDINT(fbMoveLinearAbsolute1.ErrorID);
	ELSIF fbMoveLinearAbsolute2.Error THEN			uiFaultSource := 5;		udiFaultErrorId := TO_UDINT(fbMoveLinearAbsolute2.ErrorID);
	ELSIF fbMoveLinearAbsolute3.Error THEN			uiFaultSource := 6;		udiFaultErrorId := TO_UDINT(fbMoveLinearAbsolute3.ErrorID);
	ELSIF fbMoveLinearAbsolute4.Error THEN			uiFaultSource := 7;		udiFaultErrorId := TO_UDINT(fbMoveLinearAbsolute4.ErrorID);
	ELSIF fbMoveDirectAbsolute2.Error THEN			uiFaultSource := 8;		udiFaultErrorId := TO_UDINT(fbMoveDirectAbsolute2.ErrorID);
	ELSIF fbMoveDirectAbsolute3.Error THEN			uiFaultSource := 9;		udiFaultErrorId := TO_UDINT(fbMoveDirectAbsolute3.ErrorID);
	ELSIF fbMoveJointOut.Error THEN					uiFaultSource := 10;	udiFaultErrorId := TO_UDINT(fbMoveJointOut.ErrorID);
	ELSIF fbMoveJointBack.Error THEN				uiFaultSource := 11;	udiFaultErrorId := TO_UDINT(fbMoveJointBack.ErrorID);
	END_IF
	uiFaultState := uiState;
	uiState := 400;
ELSIF GVL_ApplicationData.xCmdStop AND uiState >= 10 AND uiState < 300 AND uiState <> 90 THEN
	xClearMotionStarts := TRUE;
	uiState := 90;
END_IF

CASE uiState OF
	0:	// Idle
		fbGroupHalt.Execute := FALSE;
		fbGroupStop.Execute := FALSE;
		fbGroupReset.Execute := FALSE;
		IF xStart OR GVL_ApplicationData.xCmdStart THEN
			xStart := FALSE;
			uiActiveTrajectory := GVL_ApplicationData.uiTrajectory;
			uiState := 10;
		END_IF

	10:
		fbGroupPower.Enable := TRUE;
		fbGroupPower.bRegulatorOn := TRUE;
		fbGroupPower.bDriveStart := TRUE;
		IF fbGroupPower.Status THEN
			uiState := 20;
		END_IF

	20:
		fbGroupEnable.Execute := NOT xGroupEnabled;
		IF fbGroupEnable.Done OR xGroupEnabled THEN
			fbGroupEnable.Execute := FALSE;
			xGroupEnabled := TRUE;
			IF uiActiveTrajectory = 2 THEN
				uiState := 200;
			ELSE
				uiState := 25;
			END_IF
		END_IF

	//** T1: pick and place **//
	25:
		fbMoveDirectAbsolute2.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveDirectAbsolute2.TransitionParameter[0] := lrTransitionZone;
		fbMoveDirectAbsolute2.BufferMode := MC_BUFFER_MODE.Aborting;
		xStartMoveDirectAbsolute2 := TRUE;
		IF fbMoveDirectAbsolute2.Done THEN
			uiState := 40;
		END_IF

	30:
		fbMoveLinearAbsolute2.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveLinearAbsolute2.TransitionParameter[0] := lrTransitionZone;
		fbMoveLinearAbsolute2.BufferMode := MC_BUFFER_MODE.Aborting;
		xStartMoveLinearAbsolute2 := TRUE;
		IF fbMoveLinearAbsolute2.Busy THEN
			uiState := 40;
		END_IF

	40:
		fbMoveDirectAbsolute3.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveDirectAbsolute3.TransitionParameter[0] := lrTransitionZone;
		fbMoveDirectAbsolute3.BufferMode := MC_BUFFER_MODE.BlendingPrevious;
		xStartMoveDirectAbsolute3 := TRUE;
		IF fbMoveDirectAbsolute3.Done AND GVL_ApplicationData.xPresenceSensor THEN
			uiState := 50;
		END_IF

	50:
		fbMoveLinearAbsolute4.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveLinearAbsolute4.TransitionParameter[0] := lrTransitionZone;
		fbMoveLinearAbsolute4.BufferMode := MC_BUFFER_MODE.BlendingPrevious;
		xStartMoveLinearAbsolute4 := TRUE;
		IF fbMoveLinearAbsolute4.Done THEN
			GVL_ApplicationData.xPickObject := TRUE;
			xClearMotionStarts := TRUE;
			uiState := 60;
		END_IF

	60:
		fbMoveLinearAbsolute3.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveLinearAbsolute3.TransitionParameter[0] := lrTransitionZone;
		fbMoveLinearAbsolute3.BufferMode := MC_BUFFER_MODE.BlendingPrevious;
		xStartMoveLinearAbsolute3 := TRUE;
		IF fbMoveLinearAbsolute3.Busy THEN
			uiState := 70;
		END_IF

	70:
		fbMoveDirectAbsolute2.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveDirectAbsolute2.TransitionParameter[0] := lrTransitionZone;
		fbMoveDirectAbsolute2.BufferMode := MC_BUFFER_MODE.BlendingPrevious;
		xStartMoveDirectAbsolute2 := TRUE;
		IF fbMoveDirectAbsolute2.Busy THEN
			uiState := 80;
		END_IF

	80:
		fbMoveLinearAbsolute1.TransitionMode := MC_TRANSITION_MODE.TMCornerDistance;
		fbMoveLinearAbsolute1.TransitionParameter[0] := lrTransitionZone;
		fbMoveLinearAbsolute1.BufferMode := MC_BUFFER_MODE.BlendingPrevious;
		xStartMoveLinearAbsolute1 := TRUE;
		IF fbMoveLinearAbsolute1.Done THEN
			GVL_ApplicationData.xPickObject := FALSE;
			xClearMotionStarts := TRUE;
			uiState := 30;
		END_IF

	//** Stop (parada): halt on the path, then idle **//
	90:
		fbGroupHalt.Execute := TRUE;
		IF fbGroupHalt.Done OR fbGroupHalt.Error THEN
			fbGroupHalt.Execute := FALSE;
			GVL_ApplicationData.xPickObject := FALSE;
			uiState := 0;
		END_IF

	//** T2: 30 deg sweep of one joint at a time, A1 to A6, around the start pose **//
	200:
		stJointBase.a.a0 := Axis_A1.fActPosition;
		stJointBase.a.a1 := Axis_A2.fActPosition;
		stJointBase.a.a2 := Axis_A3.fActPosition;
		stJointBase.a.a3 := Axis_A4.fActPosition;
		stJointBase.a.a4 := Axis_A5.fActPosition;
		stJointBase.a.a5 := Axis_A6.fActPosition;
		iSweepJoint := 0;
		uiState := 210;

	210:
		stJointTarget := stJointBase;
		CASE iSweepJoint OF
			0: stJointTarget.a.a0 := stJointBase.a.a0 + lrSweepAngle;
			1: stJointTarget.a.a1 := stJointBase.a.a1 + lrSweepAngle;
			2: stJointTarget.a.a2 := stJointBase.a.a2 + lrSweepAngle;
			3: stJointTarget.a.a3 := stJointBase.a.a3 + lrSweepAngle;
			4: stJointTarget.a.a4 := stJointBase.a.a4 + lrSweepAngle;
			5: stJointTarget.a.a5 := stJointBase.a.a5 + lrSweepAngle;
		END_CASE
		xStartMoveJointOut := TRUE;
		IF fbMoveJointOut.Done THEN
			xStartMoveJointOut := FALSE;
			uiState := 220;
		END_IF

	220:
		xStartMoveJointBack := TRUE;
		IF fbMoveJointBack.Done THEN
			xStartMoveJointBack := FALSE;
			iSweepJoint := (iSweepJoint + 1) MOD 6;
			uiState := 210;
		END_IF

	//** Emergency: stop the group and wait for reset **//
	300:
		fbGroupStop.Execute := TRUE;
		IF GVL_ApplicationData.xCmdReset AND (fbGroupStop.Done OR fbGroupStop.Error) THEN
			fbGroupStop.Execute := FALSE;
			GVL_ApplicationData.xPickObject := FALSE;
			uiState := 0;
		END_IF

	//** Fault: stop the robot, wait for reset, then reset the group **//
	400:
		fbGroupStop.Execute := TRUE;
		IF GVL_ApplicationData.xCmdReset AND (fbGroupStop.Done OR fbGroupStop.Error) THEN
			fbGroupStop.Execute := FALSE;
			xFaultInjected := FALSE;
			uiState := 410;
		END_IF

	410:
		fbGroupStop.Execute := FALSE;
		fbGroupReset.Execute := TRUE;
		IF fbGroupReset.Done OR fbGroupReset.Error THEN
			fbGroupReset.Execute := FALSE;
			GVL_ApplicationData.xPickObject := FALSE;
			uiState := 0;
		END_IF
END_CASE

IF xClearMotionStarts THEN
	xClearMotionStarts := FALSE;
	xStartMoveOut := FALSE;
	xStartMoveLinearAbsolute1 := FALSE;
	xStartMoveLinearAbsolute2 := FALSE;
	xStartMoveLinearAbsolute3 := FALSE;
	xStartMoveLinearAbsolute4 := FALSE;
	xStartMoveDirectAbsolute2 := FALSE;
	xStartMoveDirectAbsolute3 := FALSE;
	xStartMoveJointOut := FALSE;
	xStartMoveJointBack := FALSE;
	fbGroupEnable.Execute := FALSE;
END_IF

// Commands are pulses: consumed here
GVL_ApplicationData.xCmdStart := FALSE;
GVL_ApplicationData.xCmdStop := FALSE;
GVL_ApplicationData.xCmdEmergency := FALSE;
GVL_ApplicationData.xCmdReset := FALSE;
GVL_ApplicationData.xCmdInjectFault := FALSE;
