#include "EDWorld.h"
#include "EDAir.h"
#include "EDCommon.h"
#include "EDCrowd.h"
#include "EDEye.h"
#include "EDSound.h"
#include "EDThings.h"
#include "EDTime.h"
#include "EyesDown.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AEDWorld::AEDWorld()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AEDWorld::Command(UWorld* World, const FString& Text)
{
	if (GEngine)
	{
		GEngine->Exec(World, *Text);
	}
}

void AEDWorld::BeginPlay()
{
	Super::BeginPlay();
	const double Start = FPlatformTime::Seconds();
	ApplyQuality();
	BuildGeometry();
	BuildBlockers();
	BuildLights();
	BuildAtmosphere();
	BuildWeather();
	SpawnResidents();
	UE_LOG(LogEyes, Display, TEXT("District built in %.2f s"), FPlatformTime::Seconds() - Start);
}

void AEDWorld::ApplyQuality()
{
	// 50 fps on an RTX 3060 Ti. A 200 Hz screen then shows every frame for exactly four refreshes.
	// Rendering runs at up to 85% of the screen's lines and TSR upscales it. A taller screen keeps the same
	// number of rendered lines, about 918, so the cost does not grow with the display.
	int32 Scale = 85;
	if (GEngine && GEngine->GameViewport)
	{
		FVector2D Size = FVector2D::ZeroVector;
		GEngine->GameViewport->GetViewportSize(Size);
		if (Size.Y > 1080.0)
		{
			Scale = FMath::Max(50, FMath::RoundToInt32(85.0 * 1080.0 / Size.Y));
		}
	}
	const bool bFixedScale = FParse::Value(FCommandLine::Get(), TEXT("EDScale="), Scale);
	int32 Cap = 50;
	FParse::Value(FCommandLine::Get(), TEXT("EDFps="), Cap);
	const TCHAR* Groups[] = { TEXT("ViewDistance"), TEXT("AntiAliasing"), TEXT("Shadow"), TEXT("GlobalIllumination"),
		TEXT("Reflection"), TEXT("PostProcess"), TEXT("Texture"), TEXT("Effects"), TEXT("Shading") };
	for (const TCHAR* Group : Groups)
	{
		Command(GetWorld(), FString::Printf(TEXT("sg.%sQuality 3"), Group));
	}
	Command(GetWorld(), FString::Printf(TEXT("r.ScreenPercentage %d"), Scale));
	Command(GetWorld(), FString::Printf(TEXT("t.MaxFPS %d"), Cap));
	// Heavy views, or other programs using the graphics card, lower the rendered resolution while they last.
	// The budget leaves a tenth of the frame spare. -EDScale=<percent> fixes the resolution instead.
	if (!bFixedScale)
	{
		Command(GetWorld(), FString::Printf(TEXT("r.DynamicRes.MinScreenPercentage %d"), FMath::RoundToInt32(Scale * 70.0 / 85.0)));
		Command(GetWorld(), FString::Printf(TEXT("r.DynamicRes.MaxScreenPercentage %d"), Scale));
		Command(GetWorld(), FString::Printf(TEXT("r.DynamicRes.FrameTimeBudget %.1f"), Cap > 0 ? 900.f / Cap : 18.f));
		Command(GetWorld(), TEXT("r.DynamicRes.OperationMode 2"));
	}
	// Measured on the 3060 Ti: half-resolution reflections save about 2 ms a frame and a smaller upscaler
	// history about 0.4 ms, and neither is easy to see in side by side stills.
	Command(GetWorld(), TEXT("r.Lumen.Reflections.DownsampleFactor 2"));
	Command(GetWorld(), TEXT("r.TSR.History.ScreenPercentage 100"));
	Command(GetWorld(), TEXT("r.Lumen.TranslucencyReflections.FrontLayer.EnableForProject 1"));
	Command(GetWorld(), TEXT("r.VolumetricFog.GridPixelSize 8"));
	Command(GetWorld(), TEXT("r.Streaming.PoolSize 1000"));
	// The high presets reserve far more shadow pages and mesh streaming memory than this district uses. On an
	// 8 GB card with other programs open that pushed the game over its video memory budget.
	Command(GetWorld(), TEXT("r.Shadow.Virtual.MaxPhysicalPages 2048"));
	Command(GetWorld(), TEXT("r.Nanite.Streaming.StreamingPoolSize 192"));
	// For measuring: -EDCmds="name value,name value" runs extra console commands after the settings above.
	FString Extra;
	if (FParse::Value(FCommandLine::Get(), TEXT("EDCmds="), Extra, false))
	{
		TArray<FString> Lines;
		Extra.ParseIntoArray(Lines, TEXT(","));
		for (const FString& Line : Lines) { Command(GetWorld(), Line); }
	}
}

UStaticMeshComponent* AEDWorld::AddMesh(const FString& Name, const FTransform& Where, bool bShadow)
{
	UStaticMesh* Mesh = ED::Mesh(Name);
	if (!Mesh)
	{
		return nullptr;
	}
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Mesh);
	C->SetWorldTransform(Where);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bShadow);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	return C;
}

void AEDWorld::BuildGeometry()
{
	const TSharedPtr<FJsonObject> Root = ED::Layout();
	if (!Root.IsValid())
	{
		return;
	}
	TMap<FString, TArray<FTransform>> Batches;
	TMap<FString, FString> BatchMesh, BatchGroup;
	TSet<FString> Unshadowed;
	for (const TSharedPtr<FJsonObject>& I : ED::Entries(TEXT("instances")))
	{
		const FString Name = ED::Str(I, TEXT("mesh"));
		const FString Group = ED::Str(I, TEXT("group"));
		const bool bShadow = ED::Flag(I, TEXT("shadow"), true);
		const bool bFar = Group == TEXT("far");
		const FString Key = FString::Printf(TEXT("%s|%d|%d"), *Name, bShadow ? 1 : 0, bFar ? 1 : 0);
		Batches.FindOrAdd(Key).Add(ED::Xf(I));
		BatchMesh.Add(Key, Name);
		BatchGroup.Add(Key, Group);
		if (!bShadow) { Unshadowed.Add(Key); }
	}

	int32 Total = 0;
	for (const TPair<FString, TArray<FTransform>>& Batch : Batches)
	{
		UStaticMesh* Mesh = ED::Mesh(BatchMesh[Batch.Key]);
		if (!Mesh)
		{
			continue;
		}
		const bool bFar = BatchGroup[Batch.Key] == TEXT("far");
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
		C->SetStaticMesh(Mesh);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCastShadow(!Unshadowed.Contains(Batch.Key));
		if (bFar)
		{
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->bAffectDistanceFieldLighting = false;
			C->bVisibleInRayTracing = false;
		}
		else
		{
			// Seen by traces (pulse hits, the gaze test) but never stands in the player's way.
			C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			C->SetCollisionObjectType(ECC_WorldDynamic);
			C->SetCollisionResponseToAllChannels(ECR_Ignore);
			C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		}
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		C->AddInstances(Batch.Value, false, true);
		Total += Batch.Value.Num();
	}
	UE_LOG(LogEyes, Display, TEXT("Placed %d instances in %d batches"), Total, Batches.Num());
}

void AEDWorld::BuildBlockers()
{
	for (const TSharedPtr<FJsonObject>& B : ED::Entries(TEXT("blockers")))
	{
		const FVector Size = ED::Vec(B, TEXT("size"));
		FTransform Where = ED::Xf(B);
		Where.SetScale3D(FVector::OneVector);
		UBoxComponent* Box = NewObject<UBoxComponent>(this);
		Box->SetBoxExtent(FVector(Size.Y, Size.X, Size.Z) * 50.0, false);
		Box->SetWorldTransform(Where);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Box->ComponentTags.Add(FName(*ED::Str(B, TEXT("surface"), TEXT("stone"))));
		Box->SetupAttachment(RootComponent);
		Box->RegisterComponent();
	}
}

void AEDWorld::BuildLights()
{
	int32 Index = 0;
	for (const TSharedPtr<FJsonObject>& L : ED::Entries(TEXT("lights")))
	{
		const FString Type = ED::Str(L, TEXT("type"));
		const FVector Color = ED::Vec(L, TEXT("color"), FVector::OneVector);
		const float Lumens = float(ED::Num(L, TEXT("lm"), 500));
		const float Radius = float(ED::Num(L, TEXT("radius"), 8)) * 100.f;
		const FVector Dir = ED::Vec(L, TEXT("dir"), FVector(0, 0, -1));
		const FRotator Aim = FVector(Dir.Y, Dir.X, Dir.Z).Rotation();

		ULocalLightComponent* Light = nullptr;
		if (Type == TEXT("spot"))
		{
			USpotLightComponent* S = NewObject<USpotLightComponent>(this);
			S->SetOuterConeAngle(FMath::Min(float(ED::Num(L, TEXT("cone"), 45)), 80.f));
			S->SetInnerConeAngle(float(ED::Num(L, TEXT("inner"), 20)));
			Light = S;
		}
		else if (Type == TEXT("rect"))
		{
			URectLightComponent* R = NewObject<URectLightComponent>(this);
			const TArray<TSharedPtr<FJsonValue>>* Size = nullptr;
			if (L->TryGetArrayField(TEXT("size"), Size) && Size->Num() == 2)
			{
				R->SetSourceWidth(float((*Size)[0]->AsNumber()) * 100.f);
				R->SetSourceHeight(float((*Size)[1]->AsNumber()) * 100.f);
			}
			Light = R;
		}
		else
		{
			UPointLightComponent* Point = NewObject<UPointLightComponent>(this);
			Point->SetSourceRadius(6.f);
			Light = Point;
		}

		Light->SetMobility(EComponentMobility::Movable);
		Light->SetWorldLocationAndRotation(ED::Point(L, TEXT("p")), Aim);
		Light->IntensityUnits = ELightUnits::Lumens;
		Light->SetIntensity(Lumens);
		Light->SetLightColor(FLinearColor(float(Color.X), float(Color.Y), float(Color.Z)));
		Light->SetAttenuationRadius(Radius);
		Light->SetCastShadows(ED::Flag(L, TEXT("shadows")));
		Light->VolumetricScatteringIntensity = float(ED::Num(L, TEXT("vol"), 1.0));
		Light->MaxDrawDistance = FMath::Max(Radius * 6.f, 6000.f);
		Light->MaxDistanceFadeRange = 1500.f;
		if (ED::Str(L, TEXT("tag")).StartsWith(TEXT("eye")))
		{
			Light->MaxDrawDistance = 0.f;
		}
		Light->SetupAttachment(RootComponent);
		Light->RegisterComponent();

		const float Flicker = float(ED::Num(L, TEXT("flicker")));
		if (Flicker > 0.f)
		{
			Flickering.Add({ Light, Lumens, Flicker, float(Index) * 7.31f });
		}
		++Index;
	}
}

void AEDWorld::BuildAtmosphere()
{
	// Sky: a painted overcast dome far outside everything.
	UStaticMeshComponent* Dome = NewObject<UStaticMeshComponent>(this);
	Dome->SetMobility(EComponentMobility::Movable);
	Dome->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	Dome->SetWorldScale3D(FVector(6000.0));
	if (UMaterialInterface* Sky = ED::Material(TEXT("M_Sky")))
	{
		Dome->SetMaterial(0, Sky);
	}
	Dome->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Dome->SetCastShadow(false);
	Dome->bAffectDistanceFieldLighting = false;
	Dome->bVisibleInRayTracing = false;
	Dome->SetupAttachment(RootComponent);
	Dome->RegisterComponent();

	Ambient = NewObject<USkyLightComponent>(this);
	Ambient->SetMobility(EComponentMobility::Movable);
	Ambient->SourceType = SLS_CapturedScene;
	Ambient->SkyDistanceThreshold = 150000.f;
	Ambient->bLowerHemisphereIsBlack = false;
	Ambient->SetIntensity(1.7f);
	Ambient->SetupAttachment(RootComponent);
	Ambient->RegisterComponent();

	SkyFill = NewObject<UDirectionalLightComponent>(this);
	SkyFill->SetMobility(EComponentMobility::Movable);
	SkyFill->SetWorldRotation(FRotator(-58.f, 62.f, 0.f));
	SkyFill->SetIntensity(1.8f);
	SkyFill->SetLightColor(FLinearColor(0.52f, 0.68f, 0.88f));
	SkyFill->LightSourceAngle = 12.f;
	SkyFill->VolumetricScatteringIntensity = 0.7f;
	SkyFill->SetupAttachment(RootComponent);
	SkyFill->RegisterComponent();

	Fog = NewObject<UExponentialHeightFogComponent>(this);
	Fog->FogDensity = 0.016f;
	Fog->FogHeightFalloff = 0.015f;
	Fog->DirectionalInscatteringExponent = 6.f;
	Fog->bEnableVolumetricFog = true;
	Fog->VolumetricFogScatteringDistribution = 0.45f;
	Fog->VolumetricFogAlbedo = FColor(196, 214, 232);
	Fog->VolumetricFogExtinctionScale = 1.3f;
	Fog->VolumetricFogDistance = 7000.f;
	Fog->SetupAttachment(RootComponent);
	Fog->RegisterComponent();
	Fog->SetFogInscatteringColor(FLinearColor(0.055f, 0.100f, 0.150f));

	Grade = NewObject<UPostProcessComponent>(this);
	Grade->bUnbound = true;
	FPostProcessSettings& S = Grade->Settings;
	S.bOverride_AutoExposureMethod = true;
	S.AutoExposureMethod = AEM_Manual;
	S.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	S.AutoExposureApplyPhysicalCameraExposure = false;
	S.bOverride_AutoExposureBias = true;
	S.AutoExposureBias = 0.2f;
	S.bOverride_BloomIntensity = true;
	S.BloomIntensity = 0.75f;
	S.bOverride_VignetteIntensity = true;
	S.VignetteIntensity = 0.45f;
	S.bOverride_FilmGrainIntensity = true;
	S.FilmGrainIntensity = 0.16f;
	S.bOverride_ColorSaturation = true;
	S.bOverride_ColorContrast = true;
	S.ColorContrast = FVector4(1.06, 1.06, 1.07, 1.0);
	S.bOverride_ColorGainShadows = true;
	S.ColorGainShadows = FVector4(0.93, 1.0, 1.10, 1.0);
	S.bOverride_SceneFringeIntensity = true;
	S.bOverride_LumenSceneLightingQuality = true;
	S.LumenSceneLightingQuality = 1.0f;
	S.bOverride_LumenFinalGatherQuality = true;
	S.LumenFinalGatherQuality = 1.0f;
	S.bOverride_LumenMaxTraceDistance = true;
	S.LumenMaxTraceDistance = 12000.f;
	Grade->SetupAttachment(RootComponent);
	Grade->RegisterComponent();
}

void AEDWorld::BuildWeather()
{
	// Rain and splashes are single meshes of many quads; their material wraps them around the view.
	for (const TCHAR* Name : { TEXT("SM_fx_rain"), TEXT("SM_fx_rain_near"), TEXT("SM_fx_splash") })
	{
		if (UStaticMeshComponent* C = AddMesh(Name, FTransform::Identity))
		{
			C->SetBoundsScale(20.f);
			C->bVisibleInRayTracing = false;
			C->bAffectDistanceFieldLighting = false;
			C->MarkRenderStateDirty();
			CameraFields.Add(C);
			RainMeshes.Add(C);
		}
	}
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("steam")))
	{
		FTransform Where = ED::Xf(A);
		Where.SetRotation(FQuat::Identity);
		Where.SetScale3D(FVector(ED::Num(A, TEXT("size"), 1.0)));
		if (UStaticMeshComponent* C = AddMesh(TEXT("SM_fx_steam"), Where))
		{
			C->SetBoundsScale(3.f);
			C->bVisibleInRayTracing = false;
			C->MarkRenderStateDirty();
		}
	}
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("runoff")))
	{
		FTransform Where = ED::Xf(A);
		Where.SetRotation(FQuat::Identity);
		if (UStaticMeshComponent* C = AddMesh(TEXT("SM_fx_runoff"), Where))
		{
			RainMeshes.Add(C);
			C->SetBoundsScale(3.f);
			C->bVisibleInRayTracing = false;
			C->MarkRenderStateDirty();
		}
	}
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("drips")))
	{
		FTransform Where = ED::Xf(A);
		Where.SetRotation(FQuat::Identity);
		if (UStaticMeshComponent* C = AddMesh(TEXT("SM_fx_drips"), Where))
		{
			C->SetBoundsScale(6.f);
			C->bVisibleInRayTracing = false;
			C->MarkRenderStateDirty();
		}
	}
}

void AEDWorld::SpawnResidents()
{
	UWorld* World = GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	World->SpawnActor<AEDEye>(AEDEye::StaticClass(), FTransform::Identity, Params);
	World->SpawnActor<AEDCrowd>(AEDCrowd::StaticClass(), FTransform::Identity, Params);
	World->SpawnActor<AEDAir>(AEDAir::StaticClass(), FTransform::Identity, Params);
	World->SpawnActor<AEDSound>(AEDSound::StaticClass(), FTransform::Identity, Params);
	World->SpawnActor<AEDFx>(AEDFx::StaticClass(), FTransform::Identity, Params);

	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("screen")))
	{
		AEDScreen* Screen = World->SpawnActor<AEDScreen>(AEDScreen::StaticClass(), FTransform::Identity, Params);
		Screen->Setup(A);
	}
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("prop")))
	{
		AEDProp* Prop = World->SpawnActor<AEDProp>(AEDProp::StaticClass(), ED::Xf(A), Params);
		Prop->Setup(A);
	}
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("glass")))
	{
		AEDGlass* Glass = World->SpawnActor<AEDGlass>(AEDGlass::StaticClass(), ED::Xf(A), Params);
		Glass->Setup(A);
	}
	for (const TCHAR* Cloth : { TEXT("banner"), TEXT("canopy") })
	{
		for (const TSharedPtr<FJsonObject>& A : ED::Actors(Cloth))
		{
			if (UStaticMeshComponent* C = AddMesh(ED::Str(A, TEXT("mesh")), ED::Xf(A), true))
			{
				C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				C->SetCollisionObjectType(ECC_WorldDynamic);
				C->SetCollisionResponseToAllChannels(ECR_Ignore);
				C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
				C->SetBoundsScale(1.3f);
			}
		}
	}
}

void AEDWorld::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Clock || !Camera)
	{
		return;
	}
	const FVector View = Camera->GetCameraLocation();
	Clock->SetViewPosition(View);
	for (UStaticMeshComponent* C : CameraFields)
	{
		C->SetWorldLocation(View);
	}

	// With the rain switched off and faded out, stop drawing it altogether.
	const bool bWet = Clock->RainAmount() > 0.f;
	if (bWet != bRainShown)
	{
		bRainShown = bWet;
		for (UStaticMeshComponent* C : RainMeshes) { C->SetVisibility(bWet); }
	}

	const float T = Clock->Now();
	for (const FFlicker& F : Flickering)
	{
		if (ULocalLightComponent* Light = F.Light.Get())
		{
			const float Slow = FMath::PerlinNoise1D(T * 3.1f + F.Seed);
			const float Drop = FMath::PerlinNoise1D(T * 11.0f + F.Seed * 3.f) > 0.55f ? 1.f : 0.f;
			Light->SetIntensity(F.Base * FMath::Max(0.05f, 1.f + F.Amount * (Slow * 0.5f - Drop)));
		}
	}

	// Distant lightning, on city time so it cannot strike while the city is held.
	if (T > NextStrike)
	{
		NextStrike = T + FMath::FRandRange(34.f, 70.f);
		Flash = 1.f;
		if (AEDSound* Sound = AEDSound::Get(this))
		{
			Sound->Thunder();
		}
	}
	Flash = FMath::Max(0.f, Flash - Clock->Delta() * 2.6f);
	const float Strobe = Flash * (0.6f + 0.4f * FMath::PerlinNoise1D(T * 40.f));
	Clock->SetLightning(Strobe);
	SkyFill->SetIntensity(1.1f + Strobe * 7.f);

	// Holding the city drains a little colour and pushes it colder; letting go punches back.
	const float A = Clock->FreezeAlpha();
	const float Release = Clock->IsFrozen() ? 0.f : FMath::Max(0.f, 1.f - Clock->SinceToggle() / 0.9f) * (Clock->FreezeCount() > 0 ? 1.f : 0.f);
	const float Engage = Clock->IsFrozen() ? FMath::Max(0.f, 1.f - Clock->SinceToggle() / 0.7f) : 0.f;
	FPostProcessSettings& S = Grade->Settings;
	S.ColorSaturation = FVector4(1.0 - 0.14 * A, 1.0 - 0.10 * A, 1.0 - 0.02 * A, 1.0);
	S.SceneFringeIntensity = 0.25f + 2.2f * Engage + 2.6f * Release;
	S.AutoExposureBias = 0.2f + 0.25f * A - 0.2f * Engage;
	S.VignetteIntensity = 0.45f + 0.12f * A;

	if (Recaptures < 3)
	{
		Recapture -= DeltaTime;
		if (Recapture <= 0.f)
		{
			Ambient->RecaptureSky();
			Recapture = 2.0f;
			++Recaptures;
		}
	}
}
