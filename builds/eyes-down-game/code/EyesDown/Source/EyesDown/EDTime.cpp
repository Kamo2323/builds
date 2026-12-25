#include "EDTime.h"
#include "EyesDown.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

UEDTimeSubsystem* UEDTimeSubsystem::Get(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UEDTimeSubsystem>() : nullptr;
}

void UEDTimeSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Collection = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/EyesDown/Materials/MPC_World.MPC_World"));
	int32 Wanted = 1; // -EDRain=0 starts the game dry
	FParse::Value(FCommandLine::Get(), TEXT("EDRain="), Wanted);
	bRaining = Wanted != 0;
	Rain = bRaining ? 1.f : 0.f;
}

TStatId UEDTimeSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UEDTimeSubsystem, STATGROUP_Tickables);
}

void UEDTimeSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Real += DeltaTime;
	CityDelta = bFrozen ? 0.f : DeltaTime;
	CityTime += CityDelta;
	Alpha = FMath::FInterpConstantTo(Alpha, bFrozen ? 1.f : 0.f, DeltaTime, bFrozen ? 4.0f : 2.4f);

	SetScalar(TEXT("WorldTime"), float(CityTime));
	SetScalar(TEXT("RealTime"), float(Real));
	SetScalar(TEXT("Freeze"), Alpha);
	Rain = FMath::FInterpConstantTo(Rain, bRaining ? 1.f : 0.f, DeltaTime, 1.4f);
	SetScalar(TEXT("Rain"), Rain);
	SetScalar(TEXT("ReleaseAge"), bFrozen ? 100.f : SinceToggle());
}

void UEDTimeSubsystem::SetFrozen(bool bNewFrozen)
{
	if (bNewFrozen == bFrozen)
	{
		return;
	}
	bFrozen = bNewFrozen;
	ToggledAt = Real;
	CityDelta = bFrozen ? 0.f : CityDelta;
	Freezes += bFrozen ? 1 : 0;
	UE_LOG(LogEyes, Display, TEXT("City %s at city time %.2f"), bFrozen ? TEXT("HELD") : TEXT("RELEASED"), CityTime);
	OnFreezeChanged.Broadcast(bFrozen);
}

void UEDTimeSubsystem::AddRipple(const FVector& Position, float Strength)
{
	const FName Name(*FString::Printf(TEXT("Ripple%d"), NextRipple));
	NextRipple = (NextRipple + 1) % 8;
	SetVector(Name, FVector4(Position.X, Position.Y, Real, Strength));
}

void UEDTimeSubsystem::SetViewPosition(const FVector& Position)
{
	SetVector(TEXT("ViewPos"), FVector4(Position.X, Position.Y, Position.Z, 0));
}

void UEDTimeSubsystem::SetLightning(float Amount)
{
	SetScalar(TEXT("Lightning"), Amount);
}

void UEDTimeSubsystem::SetEye(const FVector& Centre, float Radius, const FVector& Gaze, float Closed, float Pupil, float Glow)
{
	SetVector(TEXT("EyeCentre"), FVector4(Centre.X, Centre.Y, Centre.Z, Radius));
	SetVector(TEXT("EyeGaze"), FVector4(Gaze.X, Gaze.Y, Gaze.Z, Closed));
	SetScalar(TEXT("EyePupil"), Pupil);
	SetScalar(TEXT("EyeGlow"), Glow);
}

void UEDTimeSubsystem::SetScalar(FName Name, float Value)
{
	if (UWorld* World = GetWorld(); World && Collection)
	{
		if (UMaterialParameterCollectionInstance* Instance = World->GetParameterCollectionInstance(Collection))
		{
			Instance->SetScalarParameterValue(Name, Value);
		}
	}
}

void UEDTimeSubsystem::SetVector(FName Name, const FVector4& Value)
{
	if (UWorld* World = GetWorld(); World && Collection)
	{
		if (UMaterialParameterCollectionInstance* Instance = World->GetParameterCollectionInstance(Collection))
		{
			Instance->SetVectorParameterValue(Name, FLinearColor(float(Value.X), float(Value.Y), float(Value.Z), float(Value.W)));
		}
	}
}
