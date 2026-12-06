using Godot;
using System;

public partial class ObjectPickHandler : EventSubscriber
{
	[Export]
	public Node3D robotTcpNode;
	[Export]
	public RigidBody3D rigidBody;

	private float pickDistanceThreshold = 1.0f;
	private bool objectPickedFlag = false;

	const int PickEventId = 1;
	const int PlaceEventId = 2;

	private Vector3 robotTcpStartPickPosition, objectStartPickPosition;


	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
		base._Ready();
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
		if (objectPickedFlag)
		{
			rigidBody.GlobalPosition = robotTcpNode.GlobalPosition - robotTcpStartPickPosition + objectStartPickPosition;
		}
	}

    public override void Notify(int eventId)
    {
		GD.Print("Event Notified: "+eventId.ToString());
		if (eventId == PickEventId && ((robotTcpNode.GlobalPosition - rigidBody.GlobalPosition).Length() <= pickDistanceThreshold) && !objectPickedFlag)
		{
			objectPickedFlag = true;
			robotTcpStartPickPosition = robotTcpNode.GlobalPosition;
			objectStartPickPosition = rigidBody.GlobalPosition;
		}
		else if (eventId == PlaceEventId && objectPickedFlag)
		{
			objectPickedFlag = false;
			rigidBody.GravityScale = 1.0f;
		}
    }



}
