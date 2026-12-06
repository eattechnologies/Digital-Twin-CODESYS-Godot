using Godot;
using System;

public partial class EventSubscriber : Node
{
	[Export]
	public CommData commData;
	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
		commData.Subscribe(this);
	}

	// Called every frame. 'delta' is the elapsed time since the previous frame.
	public override void _Process(double delta)
	{
	}

	public virtual void Notify(int eventId)
	{
	}
}
