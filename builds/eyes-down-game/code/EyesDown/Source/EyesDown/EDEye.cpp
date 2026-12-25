#include "EDEye.h"
#include "EDCommon.h"
#include "EDSound.h"
#include "EDTime.h"
#include "EyesDown.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

AEDEye::AEDEye()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	auto Part = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		C->SetCollisionObjectType(ECC_WorldDynamic);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		return C;
	};
	Ball = Part(TEXT("Ball"));
	LidUpper = Part(TEXT("LidUpper"));
	LidLower = Part(TEXT("LidLower"));
	Socket = Part(TEXT("Socket"));
	Ring = Part(TEXT("Ring"));
	Beam = CreateDefaultSubobject<USpotLightComponent>(TEXT("Beam"));
	Beam->SetupAttachment(RootComponent);
	Tags.Add(TEXT("Eye"));
}

AEDEye* AEDEye::Get(const UObject* Context)
{
	return Cast<AEDEye>(UGameplayStatics::GetActorOfClass(Context, AEDEye::StaticClass()));
}

void AEDEye::BeginPlay()
{
	Super::BeginPlay();
	const TArray<TSharedPtr<FJsonObject>> Found = ED::Actors(TEXT("eye"));
	if (Found.IsEmpty())
	{
		return;
	}
	const TSharedPtr<FJsonObject> Data = Found[0];
	SetActorTransform(ED::Xf(Data));
	EyeRadius = float(ED::Num(Data, TEXT("radius"), 13.0)) * 100.f;
	const TSharedPtr<FJsonObject>* Parts = nullptr;
	if (Data->TryGetObjectField(TEXT("parts"), Parts))
	{
		Ball->SetStaticMesh(ED::Mesh(ED::Str(*Parts, TEXT("ball"))));
		LidUpper->SetStaticMesh(ED::Mesh(ED::Str(*Parts, TEXT("lid_upper"))));
		LidLower->SetStaticMesh(ED::Mesh(ED::Str(*Parts, TEXT("lid_lower"))));
		Socket->SetStaticMesh(ED::Mesh(ED::Str(*Parts, TEXT("socket"))));
		Ring->SetStaticMesh(ED::Mesh(ED::Str(*Parts, TEXT("ring"))));
		// The ring sits a little behind the lids. Local +Y is design +X, local +X is design +Y (backwards).
		Ring->SetRelativeLocation(FVector(60.0, 0.0, 0.0));
	}
	if (Ball->GetStaticMesh())
	{
		const int32 Slot = Ball->GetStaticMesh()->GetStaticMaterials().Num() ? 0 : -1;
		if (Slot >= 0)
		{
			Skin = Ball->CreateAndSetMaterialInstanceDynamic(Slot);
		}
	}

	Beam->SetMobility(EComponentMobility::Movable);
	Beam->IntensityUnits = ELightUnits::Lumens;
	Beam->SetIntensity(700.f); // a narrow cone concentrates the lumens: 1.8 degrees here
	Beam->SetLightColor(FLinearColor(0.92f, 0.95f, 1.0f));
	Beam->SetOuterConeAngle(1.8f);
	Beam->SetInnerConeAngle(0.8f);
	Beam->SetAttenuationRadius(16000.f);
	Beam->VolumetricScatteringIntensity = 2.5f;
	Beam->SetCastShadows(false);
	BeamTarget = ED::P(0, 45, 0);
}

FVector AEDEye::Centre() const
{
	return GetActorLocation();
}

void AEDEye::ToggleLatch()
{
	UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (Clock && Clock->IsFrozen())
	{
		bLatched = !bLatched;
		LostFor = 0.f;
	}
}

void AEDEye::Flinch()
{
	Blink = 1.f;
	Squint = 1.f;
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		Sound->PlayAt(TEXT("S_eye_loop"), Centre(), 1.6f, 0.6f, 30000.f);
	}
}

bool AEDEye::CanSee(const APlayerCameraManager* Camera) const
{
	const FVector From = Camera->GetCameraLocation();
	const FVector To = Centre();
	const FVector Forward = (To - From).GetSafeNormal();
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Forward).GetSafeNormal();
	const FVector Up = FVector::CrossProduct(Forward, Right);
	const float R = EyeRadius * 0.45f;
	const FVector Points[] = { To, To + Right * R, To - Right * R, To + Up * R * 0.6f, To - Up * R * 0.6f };

	FCollisionQueryParams Params(SCENE_QUERY_STAT(EDGaze), true);
	if (const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		Params.AddIgnoredActor(Pawn);
	}
	for (const FVector& Point : Points)
	{
		FHitResult Hit;
		// The eyeball stands proud of its centre, so reaching the eye's own parts counts as seeing it.
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, Point, ECC_Visibility, Params) || Hit.GetActor() == this)
		{
			return true;
		}
	}
	return false;
}

void AEDEye::UpdateGaze(float DeltaTime, const APlayerCameraManager* Camera)
{
	UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (!Clock)
	{
		return;
	}
	const FVector ToEye = Centre() - Camera->GetCameraLocation();
	const float Distance = float(ToEye.Size());
	const float AngularRadius = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(EyeRadius * 0.62f / Distance, 0.f, 0.95f)));
	const FVector Local = Camera->GetCameraRotation().UnrotateVector(ToEye.GetSafeNormal());
	const float Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(Local.X), -1.f, 1.f)));

	if (!Clock->IsFrozen())
	{
		bLatched = false;
		// Entry needs a direct look. Re-arming needs a clear look elsewhere, so the edge cannot chatter.
		if (Off > AngularRadius + 7.f)
		{
			bArmed = true;
		}
		const bool bStaring = bArmed && Off < FMath::Max(AngularRadius * 0.85f, 3.f) && CanSee(Camera);
		GazeHeld = bStaring ? GazeHeld + DeltaTime : FMath::Max(0.f, GazeHeld - DeltaTime * 2.f);
		if (GazeHeld >= 0.4f)
		{
			GazeHeld = 0.f;
			LostFor = 0.f;
			bArmed = false;
			Clock->SetFrozen(true);
		}
		return;
	}

	// Held: it stays that way while the eye is anywhere on screen, so the player is free to look about.
	const float HalfH = Camera->GetFOVAngle() * 0.5f;
	const float HalfV = FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(HalfH)) * 9.f / 16.f));
	const float Yaw = FMath::Abs(FMath::RadiansToDegrees(FMath::Atan2(float(Local.Y), float(Local.X))));
	const float Pitch = FMath::Abs(FMath::RadiansToDegrees(FMath::Atan2(float(Local.Z), float(FVector2D(Local.X, Local.Y).Size()))));
	const bool bOnScreen = Local.X > 0 && Yaw < HalfH + AngularRadius * 0.8f && Pitch < HalfV + AngularRadius * 0.8f;
	const bool bHolding = bOnScreen && CanSee(Camera);

	LostFor = bHolding || bLatched ? 0.f : LostFor + DeltaTime;
	if (LostFor >= 0.55f)
	{
		LostFor = 0.f;
		bLatched = false;
		Clock->SetFrozen(false);
	}
}

void AEDEye::Animate(float DeltaTime, const APlayerCameraManager* Camera)
{
	UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const bool bHeld = Clock && Clock->IsFrozen();
	const float Real = Clock ? Clock->RealTime() : 0.f;

	// The ball turns toward the player within the socket. Its local -X is the gaze direction.
	const FVector Local = GetActorTransform().InverseTransformVectorNoScale(Camera->GetCameraLocation() - Centre()).GetSafeNormal();
	FRotator Want = FRotationMatrix::MakeFromX(-Local).Rotator();
	Want.Yaw = FMath::Clamp(Want.Yaw, -13.0, 13.0);
	Want.Pitch = FMath::Clamp(Want.Pitch, -11.0, 11.0);
	Want.Roll = 0.f;

	Dart -= DeltaTime;
	if (Dart <= 0.f)
	{
		Dart = bHeld ? FMath::FRandRange(0.5f, 1.4f) : FMath::FRandRange(0.25f, 1.1f);
		const float Spread = bHeld ? 1.2f : 6.f;
		Saccade = FVector2D(FMath::FRandRange(-Spread, Spread), FMath::FRandRange(-Spread, Spread) * 0.6f);
	}
	Want.Yaw += float(Saccade.X);
	Want.Pitch += float(Saccade.Y);
	BallAim = FMath::RInterpTo(BallAim, Want, DeltaTime, bHeld ? 14.f : 7.f);
	const float Tremor = bHeld ? 0.16f : 0.05f;
	Ball->SetRelativeRotation(BallAim + FRotator(FMath::PerlinNoise1D(Real * 13.f) * Tremor, FMath::PerlinNoise1D(Real * 11.f + 40.f) * Tremor, 0.f));

	NextBlink -= DeltaTime;
	if (NextBlink <= 0.f)
	{
		NextBlink = FMath::FRandRange(3.5f, 9.f);
		Blink = 1.f;
	}
	Blink = FMath::Max(0.f, Blink - DeltaTime * 4.2f);
	Squint = FMath::Max(0.f, Squint - DeltaTime * 0.8f);
	const float Closed = FMath::Clamp(FMath::Sin(Blink * PI) * 1.05f + Squint * 0.3f - (bHeld ? 0.06f : 0.f), -0.08f, 1.f);
	LidUpper->SetRelativeRotation(FRotator(38.f * Closed, 0.f, 0.f));
	LidLower->SetRelativeRotation(FRotator(-16.f * Closed, 0.f, 0.f));

	Pupil = FMath::FInterpTo(Pupil, bHeld ? 0.16f : 0.5f + 0.1f * FMath::PerlinNoise1D(Real * 0.7f), DeltaTime, bHeld ? 9.f : 2.5f);
	if (Skin)
	{
		Skin->SetScalarParameterValue(TEXT("Pupil"), Pupil);
		Skin->SetScalarParameterValue(TEXT("Glow"), 1.f + 1.1f * (Clock ? Clock->FreezeAlpha() : 0.f));
	}

	// The beam sweeps the crowd; while the city is held it finds the player and stays.
	const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
	const float T = Clock ? Clock->Now() : 0.f;
	FVector Goal = ED::P(3.8 * FMath::Sin(T * 0.21f), 34.0 + 24.0 * FMath::Sin(T * 0.13f), 0.0);
	if (bHeld && Pawn)
	{
		// Land ahead of the player. The cone is about 5 m wide there, so aiming at their feet would put the
		// camera inside the beam and white out the screen.
		const FVector Feet = Pawn->GetActorLocation() - FVector(0, 0, 90.0);
		Goal = Feet + (Centre() - Feet).GetSafeNormal2D() * 900.0;
	}
	BeamTarget = FMath::VInterpTo(BeamTarget, Goal, DeltaTime, bHeld ? 2.2f : 1.2f);
	const FVector PupilPoint = Ball->GetComponentLocation() - Ball->GetForwardVector() * EyeRadius * 1.12f;
	Beam->SetWorldLocationAndRotation(PupilPoint, (BeamTarget - PupilPoint).Rotation());
	if (Clock)
	{
		Clock->SetEye(Ball->GetComponentLocation(), EyeRadius, -Ball->GetForwardVector(), Closed, Pupil, 1.f + 1.1f * Clock->FreezeAlpha());
	}
}

void AEDEye::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Camera)
	{
		return;
	}
	UpdateGaze(DeltaTime, Camera);
	Animate(DeltaTime, Camera);
}
