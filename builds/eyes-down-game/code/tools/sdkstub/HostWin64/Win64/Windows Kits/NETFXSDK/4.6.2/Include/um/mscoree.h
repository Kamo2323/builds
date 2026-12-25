// Placeholder written for the EYES DOWN build. This is NOT the .NET Framework SDK.
//
// UnrealBuildTool refuses to plan any editor build unless it can find a NETFXSDK folder,
// because the engine's SwarmInterface rule checks for one. SwarmInterface ships
// precompiled with the installed engine and this project never compiles or links it,
// so only the folder's presence matters. tools\build.ps1 points UE_SDKS_ROOT here for its
// own process when no real SDK is installed. Nothing is installed or registered.
#error EYES DOWN placeholder: install the real .NET Framework SDK before compiling code that needs mscoree.h
