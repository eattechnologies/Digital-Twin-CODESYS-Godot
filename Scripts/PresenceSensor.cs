using Godot;
using System;
using System.Net.WebSockets;

public partial class PresenceSensor : Node3D
{
	[Export]
	CommData commData;

	[Export]
	int variableIndex;

	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
	}

    public override void _PhysicsProcess(double delta)
    {
		var spaceState = GetWorld3D().DirectSpaceState;
		var query = PhysicsRayQueryParameters3D.Create(this.Position, new Vector3(50,0,0));
		var result = spaceState.IntersectRay(query);
		commData.SendVariables[variableIndex] = result.Count > 0 ? 1.0f : 0.0f;

        base._PhysicsProcess(delta);
    }
}
