using Godot;
using System;

public partial class LineDrawer : MeshInstance3D
{
	
	[Export]
	private Node3D objectToTrack;
	[Export( PropertyHint.None, "Components" )]
    private Material iMat;
    [Export( PropertyHint.None, "Components" )]
    private ImmediateMesh iMesh;
	[Export]
	private Vector3[] Points = new Vector3[400];
	[Export]
	private int NumberOfStoredPoints = 0;
	[Export]
	private int MaxNumberOfPoints = 200;
	[Export]
	private float RefreshRate = 0.02f;
	private Timer timer;
	[Export]
	private Color color = new Color("blue");

    public void DrawLine( Vector3 start, Vector3 end, Color? color = null )
    {

        iMesh.SurfaceBegin( Mesh.PrimitiveType.Lines );
        iMesh.SurfaceSetColor( color ?? new Color( 0, 0, 0, 1 ) );
        iMesh.SurfaceAddVertex( start );
        iMesh.SurfaceAddVertex( end );
        iMesh.SurfaceEnd();
    }

	// Called when the node enters the scene tree for the first time.
	public override void _Ready()
	{
        iMesh = new ImmediateMesh();
        iMat = new StandardMaterial3D();

        iMat.Set( "no_depth_test", false );
        iMat.Set( "shading_mode", (int)BaseMaterial3D.ShadingModeEnum.Unshaded );
        iMat.Set( "vertex_color_use_as_albedo", true );
        iMat.Set( "transparency", (int)BaseMaterial3D.TransparencyEnum.Alpha );

        this.Mesh = iMesh;
        this.MaterialOverride = iMat;

		timer = new Timer();
		timer.Autostart = true;
		timer.WaitTime = RefreshRate;
		timer.Timeout +=  () => AppendPoint();
		AddChild(timer);
	}

    public override void _Process( double delta )
    {
        iMesh.ClearSurfaces();
		// One surface for the whole trail (a mesh supports at most 256 surfaces)
		if (NumberOfStoredPoints < 2)
			return;
		iMesh.SurfaceBegin(Mesh.PrimitiveType.LineStrip);
		iMesh.SurfaceSetColor(color);
		for (int i = 0; i < NumberOfStoredPoints; i++)
			iMesh.SurfaceAddVertex(Points[i]);
		iMesh.SurfaceEnd();
    }

	public void AppendPoint()
	{
		if (Points.Length < MaxNumberOfPoints)
			Array.Resize(ref Points, MaxNumberOfPoints);
		if (NumberOfStoredPoints < MaxNumberOfPoints)
		{
			Points[NumberOfStoredPoints] = objectToTrack.GlobalPosition;
			NumberOfStoredPoints += 1;
		}
		else
		{
			for (int i = 0; i < NumberOfStoredPoints-1; i++)
			{
				Points[i] = Points[i+1];
			}
			Points[NumberOfStoredPoints-1] = objectToTrack.GlobalPosition;
		}

	}
}
