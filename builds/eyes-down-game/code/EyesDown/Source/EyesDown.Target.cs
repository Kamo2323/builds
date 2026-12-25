using UnrealBuildTool;

public class EyesDownTarget : TargetRules
{
	public EyesDownTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("EyesDown");
	}
}
