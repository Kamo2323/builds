using UnrealBuildTool;

public class EyesDown : ModuleRules
{
	public EyesDown(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[]
		{
			"AudioMixer", "Core", "CoreUObject", "Engine", "InputCore", "Json", "RenderCore", "RHI"
		});
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
