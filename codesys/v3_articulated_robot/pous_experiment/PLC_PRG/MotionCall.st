// ---- declaration ----

// ---- implementation ----

stPosTarget1.c.X := 300.0;
stPosTarget1.c.Y := 300.0;
stPosTarget1.c.Z := 50.0;
stPosTarget1.c.a := 0.0;
stPosTarget1.c.b := 180.0;
stPosTarget1.c.c := 0.0;

stPosTarget2.c.X := 300.0;
stPosTarget2.c.Y := 300.0;
stPosTarget2.c.Z := 150.0;
stPosTarget2.c.a := 0.0;
stPosTarget2.c.b := 180.0;
stPosTarget2.c.c := 0.0;

stPosTarget3.c.X := -300.0;
stPosTarget3.c.Y := 300.0;
stPosTarget3.c.Z := 150.0;
stPosTarget3.c.a := 0.0;
stPosTarget3.c.b := 180.0;
stPosTarget3.c.c := 0.0;

stPosTarget4.c.X := -300.0;
stPosTarget4.c.Y := 300.0;
stPosTarget4.c.Z := 00.0;
stPosTarget4.c.a := 0.0;
stPosTarget4.c.b := 180.0;
stPosTarget4.c.c := 0.0;
	
fbGroupEnable(
	AxisGroup:= AxisGroup, 
	Execute:= , 
	CompatibilityOptions:= , 
	Done=> , 
	Busy=> , 
	Error=> , 
	ErrorID=> );
	
fbGroupPower(
	AxisGroup:= AxisGroup, 
	Enable:= , 
	bRegulatorOn:= , 
	bDriveStart:= , 
	Status=> , 
	Busy=> , 
	Error=> , 
	ErrorID=> );
	
fbMoveOut(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveOut, 
	Position:= stMoveOutTarget, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveLinearAbsolute1(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveLinearAbsolute1, 
	Position:= stPosTarget1, 
	Velocity:= lrVelocity, 
	Acceleration:= lrAcceleration, 
	Deceleration:= lrDeceleration, 
	Jerk:= lrJerk, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	OrientationMode:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveLinearAbsolute2(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveLinearAbsolute2, 
	Position:= stPosTarget2, 
	Velocity:= lrVelocity, 
	Acceleration:= lrAcceleration, 
	Deceleration:= lrDeceleration, 
	Jerk:= lrJerk, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	OrientationMode:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveDirectAbsolute2(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveDirectAbsolute2, 
	Position:= stPosTarget2, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveLinearAbsolute3(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveLinearAbsolute3, 
	Position:= stPosTarget3, 
	Velocity:= lrVelocity, 
	Acceleration:= lrAcceleration, 
	Deceleration:= lrDeceleration, 
	Jerk:= lrJerk, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	OrientationMode:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveDirectAbsolute3(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveDirectAbsolute3, 
	Position:= stPosTarget3, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbMoveLinearAbsolute4(
	AxisGroup:= AxisGroup, 
	Execute:= xStartMoveLinearAbsolute4, 
	Position:= stPosTarget4, 
	Velocity:= lrVelocity, 
	Acceleration:= lrAcceleration, 
	Deceleration:= lrDeceleration, 
	Jerk:= lrJerk, 
	CoordSystem:= eCoordSystem, 
	BufferMode:= , 
	TransitionMode:= , 
	TransitionParameter:= , 
	OrientationMode:= , 
	VelFactor:= , 
	AccFactor:= , 
	JerkFactor:= , 
	Done=> , 
	Busy=> , 
	Active=> , 
	CommandAborted=> , 
	CommandAccepted=> , 
	Error=> , 
	ErrorID=> , 
	MovementId=> );
	
fbReadActualPosition(
	AxisGroup:= AxisGroup, 
	Enable:= TRUE, 
	CoordSystem:= eCoordSystem, 
	Valid=> , 
	Busy=> , 
	Error=> , 
	ErrorID=> , 
	Position=> , 
	KinematicConfig=> );
	
fbReadActualVelocity(
	AxisGroup:= AxisGroup, 
	Enable:= TRUE, 
	CoordSystem:= eCoordSystem, 
	Valid=> , 
	Busy=> , 
	Error=> , 
	ErrorID=> , 
	Velocity=> );

//** Experiment: T2 joint sweep (axis coordinates) and stop / emergency / reset **//
fbMoveJointOut(
	AxisGroup:= AxisGroup,
	Execute:= xStartMoveJointOut,
	Position:= stJointTarget,
	CoordSystem:= SMC_COORD_SYSTEM.ACS);

fbMoveJointBack(
	AxisGroup:= AxisGroup,
	Execute:= xStartMoveJointBack,
	Position:= stJointBase,
	CoordSystem:= SMC_COORD_SYSTEM.ACS);

fbGroupHalt(
	AxisGroup:= AxisGroup,
	Deceleration:= lrDeceleration,
	Jerk:= lrJerk);

fbGroupStop(
	AxisGroup:= AxisGroup,
	Deceleration:= lrDeceleration,
	Jerk:= lrJerk);

fbGroupReset(
	AxisGroup:= AxisGroup);