using Godot;
using System;

public partial class BoxObjectInstantiation : Node
{
	[Export]
	private float spawnTime = 5f;
	private Timer timer;
	[Export]
	private Node3D robotTcpNode;
	[Export]
	private CommData commData;

	private PackedScene boxObjectScene;


	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
		timer = new Timer();
		timer.Autostart = true;
		timer.WaitTime = spawnTime;
		timer.Timeout += () => AddObject();
		AddChild(timer);
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
	}

	private void AddObject()
	{
		boxObjectScene = GD.Load<PackedScene>("res://scene_objects/box_object.tscn");
		var instance = boxObjectScene.Instantiate();
		ObjectPickHandler objectPickHandler = (ObjectPickHandler) instance.GetNode("ObjectPickHandlerScript");
		objectPickHandler.robotTcpNode = robotTcpNode;
		objectPickHandler.commData = commData;
		AddChild(instance);
	}
}
