using UnrealBuildTool;

public class EyesDownEditorTarget : TargetRules
{
	public EyesDownEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("EyesDown");
	}
}
