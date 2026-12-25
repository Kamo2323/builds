#include "EDPlayer.h"
#include "EDCommon.h"
#include "EDCrowd.h"
#include "EDEye.h"
#include "EDSound.h"
#include "EDThings.h"
#include "EDTime.h"
#include "EyesDown.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"

namespace
{
	// View-model anchors in camera space (cm), matching tools/bl/kit_player.py.
	const FVector Grip = ED::P(0.165, 0.43, -0.205);
	const FVector ElbowR = ED::P(0.34, 0.11, -0.40);
	const FVector WristR = Grip + ED::P(0.046, -0.082, -0.058);
	const FVector WristL = ED::P(-0.20, 0.40, -0.235);
	const FVector ElbowL = ED::P(-0.36, 0.14, -0.42);
	const FVector Muzzle = Grip + ED::P(0.0, 0.246, 0.074);
	constexpr float ViewScale = 0.62f;       // shrinking about the eye looks identical and clips walls less
	constexpr float ForearmLength = 30.f;
}

AEDPlayer::AEDPlayer()
{
	PrimaryActorTick.bCanEverTick = true;
	SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	bUseControllerRotationYaw = true;

	GetCapsuleComponent()->InitCapsuleSize(30.f, 90.f);
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->GetNavAgentPropertiesRef().bCanCrouch = true;
	Move->SetCrouchedHalfHeight(56.f);
	Move->MaxWalkSpeed = 265.f;
	Move->MaxWalkSpeedCrouched = 140.f;
	Move->MaxAcceleration = 1700.f;
	Move->BrakingDecelerationWalking = 1600.f;
	Move->GroundFriction = 7.f;
	Move->JumpZVelocity = 430.f;
	Move->AirControl = 0.35f;
	Move->GravityScale = 1.15f;
	Move->MaxStepHeight = 45.f;
	Move->SetWalkableFloorAngle(50.f);
	Move->bEnablePhysicsInteraction = true;
	Move->PushForceFactor = 320000.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(GetCapsuleComponent());
	Camera->SetRelativeLocation(FVector(0, 0, 74));
	Camera->bUsePawnControlRotation = false;
	Camera->FieldOfView = 90.f;

	Arms = CreateDefaultSubobject<USceneComponent>(TEXT("Arms"));
	Arms->SetupAttachment(Camera);
	Body = CreateDefaultSubobject<USceneComponent>(TEXT("Body"));
	Body->SetupAttachment(GetCapsuleComponent());
}

UStaticMeshComponent* AEDPlayer::Piece(const TCHAR* Name, USceneComponent* Parent, bool bShadow)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(ED::Mesh(Name));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bShadow);
	C->bVisibleInRayTracing = false;
	C->SetupAttachment(Parent);
	C->RegisterComponent();
	return C;
}

void AEDPlayer::BeginPlay()
{
	Super::BeginPlay();

	const TSharedPtr<FJsonObject> Root = ED::Layout();
	const TSharedPtr<FJsonObject>* At = nullptr;
	if (Root.IsValid() && Root->TryGetObjectField(TEXT("spawn"), At))
	{
		const FVector P = ED::Vec(*At, TEXT("p"));
		Spawn = FTransform(FRotator(0.f, float(ED::Num(*At, TEXT("yaw"))), 0.f), ED::P(P.X, P.Y, P.Z) + FVector(0, 0, 92));
		SpawnPitch = float(ED::Num(*At, TEXT("pitch")));
	}
	else
	{
		Spawn = FTransform(FVector(100, 0, 92));
	}

	GloveR = Piece(TEXT("SM_glove_r"), Arms, false);
	GloveL = Piece(TEXT("SM_glove_l"), Arms, false);
	ForeR = Piece(TEXT("SM_forearm"), Arms, false);
	ForeL = Piece(TEXT("SM_forearm"), Arms, false);
	Gun = Piece(TEXT("SM_gun"), Arms, false);
	GunRing = Piece(TEXT("SM_gun_ring"), Gun, false);
	GloveR->SetRelativeLocation(Grip);
	Gun->SetRelativeLocation(Grip);
	GunRing->SetRelativeLocation(ED::P(0.0, 0.215, 0.074));
	auto Forearm = [](UStaticMeshComponent* C, const FVector& Elbow, const FVector& Wrist)
	{
		const FVector Along = Wrist - Elbow;
		C->SetRelativeLocationAndRotation(Elbow, FRotationMatrix::MakeFromXZ(Along, FVector::UpVector).Rotator());
		C->SetRelativeScale3D(FVector(Along.Size() / ForearmLength, 1.0, 1.0));
	};
	Forearm(ForeR, ElbowR, WristR);
	Forearm(ForeL, ElbowL, WristL);
	GloveL->SetRelativeLocationAndRotation(WristL, FRotationMatrix::MakeFromXZ(WristL - ElbowL, FVector::UpVector).Rotator());

	Coat = Piece(TEXT("SM_coat"), Body, true);
	Coat->SetRelativeLocation(FVector(-8, 0, 94));
	for (int32 S = -1; S <= 1; S += 2)
	{
		UStaticMeshComponent* Thigh = Piece(TEXT("SM_thigh"), Body, true);
		Thigh->SetRelativeLocation(FVector(-4, S * 10, 97));
		UStaticMeshComponent* Shin = Piece(TEXT("SM_shin"), Thigh, true);
		Shin->SetRelativeLocation(FVector(0, 0, -44));
		UStaticMeshComponent* Boot = Piece(TEXT("SM_boot"), Shin, true);
		Boot->SetRelativeLocation(FVector(0, 0, -43));
		Thighs.Add(Thigh);
		Shins.Add(Shin);
		Boots.Add(Boot);
	}

	// A faint fill that reaches only the legs and coat, so looking down shows your feet on a dark street.
	TArray<UStaticMeshComponent*> Lower = { Coat };
	Lower.Append(Thighs);
	Lower.Append(Shins);
	Lower.Append(Boots);
	for (UStaticMeshComponent* C : Lower)
	{
		C->LightingChannels.bChannel1 = true;
		C->MarkRenderStateDirty();
	}
	UPointLightComponent* BodyFill = NewObject<UPointLightComponent>(this);
	BodyFill->SetMobility(EComponentMobility::Movable);
	BodyFill->SetupAttachment(Body);
	BodyFill->SetRelativeLocation(FVector(62, 0, 45));
	BodyFill->IntensityUnits = ELightUnits::Lumens;
	BodyFill->SetIntensity(6.f);
	BodyFill->SetAttenuationRadius(150.f);
	BodyFill->SetLightColor(FLinearColor(0.6f, 0.75f, 0.95f));
	BodyFill->SetCastShadows(false);
	BodyFill->VolumetricScatteringIntensity = 0.f;
	BodyFill->LightingChannels.bChannel0 = false;
	BodyFill->LightingChannels.bChannel1 = true;
	BodyFill->RegisterComponent();

	MuzzleLight = NewObject<UPointLightComponent>(this);
	MuzzleLight->SetMobility(EComponentMobility::Movable);
	MuzzleLight->SetupAttachment(Arms);
	MuzzleLight->SetRelativeLocation(Muzzle);
	MuzzleLight->IntensityUnits = ELightUnits::Lumens;
	MuzzleLight->SetIntensity(1.6f);
	MuzzleLight->SetAttenuationRadius(420.f);
	MuzzleLight->SetLightColor(FLinearColor(0.32f, 0.8f, 1.f));
	MuzzleLight->SetCastShadows(false);
	// The idle glow lights the gun and hands only. On the world it bleached any face the player walked up to.
	MuzzleLight->LightingChannels.bChannel0 = false;
	MuzzleLight->LightingChannels.bChannel1 = true;
	MuzzleLight->RegisterComponent();

	// The flash of a shot does reach the world.
	MuzzleFlash = NewObject<UPointLightComponent>(this);
	MuzzleFlash->SetMobility(EComponentMobility::Movable);
	MuzzleFlash->SetupAttachment(Arms);
	MuzzleFlash->SetRelativeLocation(Muzzle);
	MuzzleFlash->IntensityUnits = ELightUnits::Lumens;
	MuzzleFlash->SetIntensity(0.f);
	MuzzleFlash->SetAttenuationRadius(420.f);
	MuzzleFlash->SetLightColor(FLinearColor(0.32f, 0.8f, 1.f));
	MuzzleFlash->SetCastShadows(false);
	MuzzleFlash->RegisterComponent();

	for (UStaticMeshComponent* C : { GloveR.Get(), GloveL.Get(), ForeR.Get(), ForeL.Get(), Gun.Get(), GunRing.Get() })
	{
		C->LightingChannels.bChannel1 = true;
		C->MarkRenderStateDirty();
	}

	// A whisper of light so gloves stay readable in the deepest shadow.
	ViewFill = NewObject<UPointLightComponent>(this);
	ViewFill->SetMobility(EComponentMobility::Movable);
	ViewFill->SetupAttachment(Camera);
	ViewFill->SetRelativeLocation(FVector(-5, -18, 14));
	ViewFill->IntensityUnits = ELightUnits::Lumens;
	ViewFill->SetIntensity(3.f);
	ViewFill->SetAttenuationRadius(140.f);
	ViewFill->SetLightColor(FLinearColor(0.6f, 0.75f, 0.95f));
	ViewFill->SetCastShadows(false);
	ViewFill->VolumetricScatteringIntensity = 0.f;
	ViewFill->LightingChannels.bChannel0 = false;
	ViewFill->LightingChannels.bChannel1 = true;
	ViewFill->RegisterComponent();

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->bShowMouseCursor = false;
	}
	Respawn();
}

void AEDPlayer::Respawn()
{
	if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this))
	{
		Clock->SetFrozen(false);
	}
	MantleTime = -1.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	GetCharacterMovement()->StopMovementImmediately();
	UnCrouch();
	TeleportTo(Spawn.GetLocation(), Spawn.Rotator(), false, true);
	if (AController* C = GetController())
	{
		C->SetControlRotation(FRotator(SpawnPitch, Spawn.Rotator().Yaw, 0.f));
	}
}

void AEDPlayer::ResetWorld()
{
	for (TActorIterator<AEDProp> It(GetWorld()); It; ++It) { It->Reset(); }
	for (TActorIterator<AEDGlass> It(GetWorld()); It; ++It) { It->Reset(); }
}

void AEDPlayer::ReadInput(float DeltaTime)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}
	float DX = 0.f, DY = 0.f;
	PC->GetInputMouseDelta(DX, DY);
	const float Zoom = Camera->FieldOfView / 90.f;
	LookDelta = FVector2D(DX, DY) * Sensitivity * Zoom;
	FRotator R = PC->GetControlRotation();
	R.Yaw += LookDelta.X;
	R.Pitch = FMath::Clamp(FRotator::NormalizeAxis(R.Pitch) + LookDelta.Y, -86.0, 86.0);
	R.Roll = 0.f;
	PC->SetControlRotation(R);

	auto Down = [PC](const FKey& K) { return PC->IsInputKeyDown(K); };
	auto Pressed = [PC](const FKey& K) { return PC->WasInputKeyJustPressed(K); };
	const FRotator Flat(0.f, R.Yaw, 0.f);
	const float Forward = (Down(EKeys::W) || Down(EKeys::Up) ? 1.f : 0.f) - (Down(EKeys::S) || Down(EKeys::Down) ? 1.f : 0.f);
	const float Right = (Down(EKeys::D) || Down(EKeys::Right) ? 1.f : 0.f) - (Down(EKeys::A) || Down(EKeys::Left) ? 1.f : 0.f);
	Wish = (FRotationMatrix(Flat).GetUnitAxis(EAxis::X) * Forward + FRotationMatrix(Flat).GetUnitAxis(EAxis::Y) * Right).GetClampedToMaxSize(1.f);
	bWishSprint = Down(EKeys::LeftShift) && Forward > 0.f;
	bWishCrouch = Down(EKeys::LeftControl) || Down(EKeys::C);
	bWishZoom = Down(EKeys::RightMouseButton);
	if (Pressed(EKeys::SpaceBar)) { StartJump(); }
	if (Down(EKeys::LeftMouseButton)) { Fire(); }
	if (Pressed(EKeys::F))
	{
		if (AEDEye* Eye = AEDEye::Get(this)) { Eye->ToggleLatch(); }
	}
	if (Pressed(EKeys::G))
	{
		if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this)) { Clock->SetRaining(!Clock->IsRaining()); }
	}
	if (Pressed(EKeys::R)) { Respawn(); }
	if (Pressed(EKeys::T)) { ResetWorld(); }
	if (Pressed(EKeys::F1)) { bShowHelp = !(bShowHelp && HelpFor > 0.f); HelpFor = bShowHelp ? 1.0e6f : 0.f; }
	if (Pressed(EKeys::F2)) { bShowStats = !bShowStats; }
	if (Pressed(EKeys::LeftBracket)) { Sensitivity = FMath::Max(0.2f, Sensitivity * 0.85f); }
	if (Pressed(EKeys::RightBracket)) { Sensitivity = FMath::Min(4.f, Sensitivity * 1.18f); }
	if (Pressed(EKeys::Escape))
	{
		// Twice within two seconds, so one stray press does not lose the session.
		const double Now = FPlatformTime::Seconds();
		if (Now < QuitArmedUntil)
		{
			UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, false);
		}
		QuitArmedUntil = Now + 2.0;
	}
}

void AEDPlayer::DriveLook(const FRotator& Aim)
{
	if (AController* C = GetController())
	{
		const FRotator Was = C->GetControlRotation();
		ScriptLook += FVector2D(FRotator::NormalizeAxis(Aim.Yaw - Was.Yaw), FRotator::NormalizeAxis(Aim.Pitch - Was.Pitch));
		C->SetControlRotation(Aim);
	}
}

FVector AEDPlayer::SteadyEye() const
{
	return GetActorLocation() + FVector(0, 0, EyeHeight - GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

void AEDPlayer::StartJump()
{
	if (MantleTime >= 0.f || TryMantle())
	{
		return;
	}
	if (bIsCrouched)
	{
		UnCrouch();
		return;
	}
	if (CanJump())
	{
		Jump();
		if (AEDSound* Sound = AEDSound::Get(this))
		{
			Sound->Play2D(FString::Printf(TEXT("F_cloth_%d"), FMath::RandRange(1, 3)), 0.5f, FMath::FRandRange(0.95f, 1.05f));
		}
	}
}

bool AEDPlayer::TryMantle()
{
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Feet = GetActorLocation() - FVector(0, 0, Half);
	const FVector Forward = FRotator(0.f, GetControlRotation().Yaw, 0.f).Vector();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EDMantle), false, this);
	FCollisionObjectQueryParams Solid;
	Solid.AddObjectTypesToQuery(ECC_WorldStatic);
	Solid.AddObjectTypesToQuery(ECC_PhysicsBody);

	// Is there something in the way at knee-to-chest height?
	FHitResult Wall;
	bool bWall = false;
	for (float Height : { 60.f, 100.f, 140.f })
	{
		const FVector From = Feet + FVector(0, 0, Height);
		if (GetWorld()->LineTraceSingleByObjectType(Wall, From, From + Forward * 85.f, Solid, Params))
		{
			bWall = true;
			break;
		}
	}
	if (!bWall)
	{
		return false;
	}
	const FVector Over = FVector(Wall.ImpactPoint.X, Wall.ImpactPoint.Y, Feet.Z) + Forward * 38.f;
	FHitResult Top;
	if (!GetWorld()->LineTraceSingleByObjectType(Top, Over + FVector(0, 0, 215), Over + FVector(0, 0, 50), Solid, Params)
		|| Top.ImpactNormal.Z < 0.7f || Top.bStartPenetrating)
	{
		return false;
	}
	const float Rise = float(Top.ImpactPoint.Z - Feet.Z);
	if (Rise < 55.f || Rise > 195.f)
	{
		return false;
	}
	const FVector Stand = Top.ImpactPoint + FVector(0, 0, 58.f + 3.f);
	if (GetWorld()->OverlapBlockingTestByChannel(Stand, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(28.f, 54.f), Params))
	{
		return false;
	}
	Crouch();
	MantleFrom = GetActorLocation();
	MantleTo = Stand;
	MantleTime = 0.f;
	GetCharacterMovement()->SetMovementMode(MOVE_Flying);
	GetCharacterMovement()->StopMovementImmediately();
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		Sound->Play2D(TEXT("F_mantle"), 0.8f);
	}
	return true;
}

void AEDPlayer::UpdateMantle(float DeltaTime)
{
	MantleTime += DeltaTime / 0.62f;
	const float U = FMath::Clamp(MantleTime, 0.f, 1.f);
	// Up first, then over.
	const float Lift = FMath::SmoothStep(0.f, 0.7f, U);
	const float Over = FMath::SmoothStep(0.45f, 1.f, U);
	const FVector At(FMath::Lerp(MantleFrom.X, MantleTo.X, Over), FMath::Lerp(MantleFrom.Y, MantleTo.Y, Over),
		FMath::Lerp(MantleFrom.Z, MantleTo.Z + 4.f, Lift));
	SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
	if (U >= 1.f)
	{
		MantleTime = -1.f;
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
		UnCrouch();
	}
}

void AEDPlayer::Footstep(float Strength, bool bLanding)
{
	UWorld* World = GetWorld();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Feet = GetActorLocation() - FVector(0, 0, Half);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EDStep), false, this);
	FCollisionObjectQueryParams Solid;
	Solid.AddObjectTypesToQuery(ECC_WorldStatic);
	FName Surface = TEXT("stone");
	FHitResult Under;
	if (World->LineTraceSingleByObjectType(Under, Feet + FVector(0, 0, 30), Feet - FVector(0, 0, 40), Solid, Params)
		&& Under.GetComponent() && Under.GetComponent()->ComponentTags.Num())
	{
		Surface = Under.GetComponent()->ComponentTags[0];
	}
	const bool bCovered = ED::IsCovered(Feet + FVector(0, 0, 60));
	const bool bSplash = Surface == TEXT("water") && !bCovered;
	AEDSound* Sound = AEDSound::Get(this);
	if (Sound)
	{
		const FString Name = bLanding ? FString(bSplash ? TEXT("F_land_wet") : TEXT("F_land_dry"))
			: FString::Printf(TEXT("%s_%d"), bSplash ? TEXT("F_step_open") : TEXT("F_step_dry"), FMath::RandRange(1, 6));
		const float Pitch = FMath::FRandRange(0.93f, 1.07f) * (Surface == TEXT("metal") ? 1.18f : Surface == TEXT("wood") ? 0.86f : 1.f);
		Sound->Play2D(Name, Strength, Pitch);
		if (Surface == TEXT("metal"))
		{
			Sound->Play2D(TEXT("F_prop_metal"), Strength * 0.12f, 1.5f);
		}
		if (bSplash && Strength > 0.7f)
		{
			Sound->Play2D(FString::Printf(TEXT("F_splash_%d"), FMath::RandRange(1, 3)), Strength * 0.45f, FMath::FRandRange(0.9f, 1.1f));
		}
	}
	if (Surface == TEXT("water"))
	{
		const FVector Side = FRotationMatrix(FRotator(0, GetControlRotation().Yaw, 0)).GetUnitAxis(EAxis::Y);
		const FVector At = FVector(Feet.X, Feet.Y, Under.bBlockingHit ? Under.ImpactPoint.Z + 0.5 : Feet.Z) + Side * (FMath::Sin(Phase) >= 0 ? 11.f : -11.f);
		if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this))
		{
			Clock->AddRipple(At, bLanding ? 1.5f : 0.45f + Strength * 0.4f);
		}
		if (AEDFx* Fx = AEDFx::Get(this))
		{
			Fx->Burst(At, FVector::UpVector, bLanding ? 1.1f : 0.35f + Strength * 0.3f, bSplash ? 0.8f : 0.4f);
		}
	}
}

void AEDPlayer::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	const float Speed = FMath::Abs(float(GetCharacterMovement()->Velocity.Z));
	DipSpeed -= FMath::Clamp(Speed * 0.16f, 20.f, 130.f);
	Footstep(FMath::Clamp(Speed / 600.f, 0.45f, 1.f), true);
}

void AEDPlayer::Fire()
{
	if (Cooldown > 0.f || MantleTime >= 0.f)
	{
		return;
	}
	Cooldown = 0.3f;
	Recoil = 1.f;
	const FVector Eye = Camera->GetComponentLocation();
	const FRotator Look = Camera->GetComponentRotation();
	FVector Aim = Eye + Look.Vector() * 8000.f;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EDAim), true, this);
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByChannel(Hit, Eye, Aim, ECC_Visibility, Params))
	{
		Aim = Hit.ImpactPoint;
	}
	// Dim this shot's light by how close the nearest thing ahead is.
	FHitResult Near;
	float Ahead = 320.f;
	if (GetWorld()->SweepSingleByChannel(Near, Eye, Eye + Look.Vector() * Ahead, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(35.f), Params))
	{
		Ahead = Near.Distance;
	}
	FlashScale = ED::FlashFade(Ahead);
	// Leave from where the muzzle appears to be.
	FVector From = Eye + Look.RotateVector(Muzzle * ViewScale);
	if (FVector::Dist(Eye, Aim) < 120.f)
	{
		From = Eye + Look.Vector() * 10.f;
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AEDPulse* Pulse = GetWorld()->SpawnActor<AEDPulse>(AEDPulse::StaticClass(), From, Look, SpawnParams))
	{
		Pulse->Launch(Aim - From, this, FlashScale);
	}
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		Sound->Play2D(FString::Printf(TEXT("F_pulse_fire_%d"), FMath::RandRange(1, 3)), 0.85f, FMath::FRandRange(0.96f, 1.04f));
	}
	if (AEDFx* Fx = AEDFx::Get(this))
	{
		Fx->Flash(From + Look.Vector() * 30.f, FLinearColor(0.32f, 0.8f, 1.f), 900.f * FlashScale);
	}
}

void AEDPlayer::UpdateView(float DeltaTime)
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Speed = float(Move->Velocity.Size2D());
	const bool bGrounded = Move->IsMovingOnGround();
	Gait = FMath::FInterpTo(Gait, bGrounded ? FMath::Clamp(Speed / 265.f, 0.f, 2.1f) : 0.f, DeltaTime, 8.f);

	// One footfall every half turn of Phase.
	if (bGrounded && Speed > 40.f)
	{
		const float StepLength = Speed > 380.f ? 118.f : bIsCrouched ? 55.f : 76.f;
		const float Before = Phase;
		Phase += Speed * DeltaTime / StepLength * PI;
		if (FMath::FloorToInt(Before / PI) != FMath::FloorToInt(Phase / PI))
		{
			Footstep(bIsCrouched ? 0.3f : Speed > 380.f ? 1.f : 0.65f, false);
		}
		Phase = FMath::Fmod(Phase, 2.f * PI * 64.f);
	}

	// Landing spring.
	DipSpeed += (-Dip * 120.f - DipSpeed * 16.f) * DeltaTime;
	Dip = FMath::Clamp(Dip + DipSpeed * DeltaTime, -22.f, 8.f);

	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	EyeHeight = FMath::FInterpTo(EyeHeight, bIsCrouched ? 104.f : 165.f, DeltaTime, 11.f);
	const float Bob = FMath::Abs(FMath::Sin(Phase)) * 3.1f * Gait - 1.4f * Gait;
	const float Side = FMath::Sin(Phase) * 1.4f * Gait;

	const FRotator Control = GetControlRotation();
	const FRotator Flat(0.f, Control.Yaw, 0.f);
	const float Strafe = float(FVector::DotProduct(Move->Velocity, FRotationMatrix(Flat).GetUnitAxis(EAxis::Y))) / 540.f;
	Lean = FMath::FInterpTo(Lean, Strafe * 1.3f, DeltaTime, 6.f);
	const float Forward = 9.f * FMath::Clamp(float(-FRotator::NormalizeAxis(Control.Pitch)) / 60.f, 0.f, 1.f);
	Camera->SetRelativeLocation(FVector(Forward, Side, EyeHeight - Half + Bob + Dip));
	const float Pitch = float(FRotator::NormalizeAxis(Control.Pitch)) + FMath::Sin(Phase * 2.f) * 0.18f * Gait + Dip * 0.12f;
	Camera->SetRelativeRotation(FRotator(Pitch, 0.f, Lean + FMath::Sin(Phase) * 0.35f * Gait));

	const float WantFov = bWishZoom ? 52.f : 90.f + (Speed > 380.f ? 8.f : 0.f);
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, WantFov, DeltaTime, 9.f));
}

void AEDPlayer::UpdateArms(float DeltaTime)
{
	const float Speed = float(GetCharacterMovement()->Velocity.Size2D());
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const float T = Clock ? Clock->RealTime() : 0.f;
	Sway = FMath::Vector2DInterpTo(Sway, FVector2D(FMath::Clamp(float(LookDelta.X), -6.f, 6.f), FMath::Clamp(float(LookDelta.Y), -6.f, 6.f)), DeltaTime, 9.f);
	Recoil = FMath::FInterpTo(Recoil, 0.f, DeltaTime, 9.f);
	Cooldown = FMath::Max(0.f, Cooldown - DeltaTime);
	RingSpin += DeltaTime * (90.f + Recoil * 1500.f);

	const bool bRunning = Speed > 380.f && Recoil < 0.1f;
	const float Lower = bRunning ? 1.f : 0.f;
	static_assert(ViewScale > 0.f, "view model scale");
	FVector Offset(-Recoil * 6.f, -Sway.X * 0.35f, -Sway.Y * 0.28f);
	Offset.Y += FMath::Sin(Phase) * 0.9f * Gait;
	Offset.Z += FMath::Abs(FMath::Cos(Phase)) * -0.9f * Gait + FMath::Sin(T * 1.7f) * 0.22f;
	Offset += FVector(-2.f, -3.f, -4.f) * Lower;
	FRotator Turn(Recoil * 5.f - Sway.Y * 0.4f - 9.f * Lower, -Sway.X * 0.5f - 16.f * Lower, -Sway.X * 0.3f + 7.f * Lower);
	if (MantleTime >= 0.f)
	{
		// Hands go down to the ledge and push.
		const float K = FMath::Sin(FMath::Clamp(MantleTime, 0.f, 1.f) * PI);
		Offset += FVector(4.f, 0.f, -13.f) * K;
		Turn.Pitch += -28.f * K;
	}
	if (bWishZoom)
	{
		Offset += FVector(0.f, -5.f, 1.5f);
	}
	const FVector Where = FMath::VInterpTo(Arms->GetRelativeLocation(), Offset * ViewScale, DeltaTime, 16.f);
	Arms->SetRelativeLocationAndRotation(Where, FMath::RInterpTo(Arms->GetRelativeRotation(), Turn, DeltaTime, 12.f));
	Arms->SetRelativeScale3D(FVector(ViewScale));
	GunRing->SetRelativeRotation(FRotator(0.f, 0.f, RingSpin));
	MuzzleLight->SetIntensity(1.6f + Recoil * 60.f);
	MuzzleFlash->SetIntensity(Recoil * 70.f * FlashScale);
}

void AEDPlayer::UpdateLegs(float DeltaTime)
{
	const UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const bool bAir = !Move->IsMovingOnGround() && MantleTime < 0.f;
	const float Speed = float(Move->Velocity.Size2D());
	const float Reach = Speed > 380.f ? 38.f : 25.f;
	const float Amount = FMath::Clamp(Gait, 0.f, 1.f);
	const float CrouchK = FMath::Clamp((165.f - EyeHeight) / 61.f, 0.f, 1.f);
	// Feet stay on the floor while the hips drop for a crouch.
	Body->SetRelativeLocation(FVector(-CrouchK * 6.f, 0, -Half - CrouchK * 42.f + Dip * 0.6f));
	// Crouched, the eyes come down to the height of the collar, so the coat also drops and draws back.
	Coat->SetRelativeLocation(FVector(-8.f - CrouchK * 11.f, 0.f, 94.f - CrouchK * 17.f));
	Coat->SetRelativeRotation(FRotator(-CrouchK * 9.f, 0.f, 0.f));
	for (int32 I = 0; I < Thighs.Num(); ++I)
	{
		const float P = Phase + (I == 0 ? 0.f : PI);
		float Thigh = FMath::Sin(P) * Reach * Amount + 6.f;
		float Knee = -FMath::Max(0.f, FMath::Cos(P)) * Reach * 1.5f * Amount - 3.f;
		if (bAir)
		{
			Thigh = I == 0 ? 28.f : 8.f;
			Knee = I == 0 ? -55.f : -30.f;
		}
		Thigh += CrouchK * 74.f;
		Knee -= CrouchK * 118.f;
		Thighs[I]->SetRelativeRotation(FRotator(Thigh, 0.f, 0.f));
		Shins[I]->SetRelativeRotation(FRotator(Knee, 0.f, 0.f));
		Boots[I]->SetRelativeRotation(FRotator(FMath::Clamp(-(Thigh + Knee), -45.f, 45.f), 0.f, 0.f));
	}
}

void AEDPlayer::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bScripted)
	{
		ReadInput(DeltaTime);
	}
	else
	{
		LookDelta = ScriptLook;
		ScriptLook = FVector2D::ZeroVector;
	}
	HelpFor -= DeltaTime;

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = bWishSprint ? 540.f : 265.f;
	if (MantleTime >= 0.f)
	{
		UpdateMantle(DeltaTime);
	}
	else
	{
		if (bWishCrouch != bIsCrouched && Move->IsMovingOnGround())
		{
			bWishCrouch ? Crouch() : UnCrouch();
		}
		if (!Wish.IsNearlyZero())
		{
			AddMovementInput(Wish, 1.f);
		}
	}
	if (GetActorLocation().Z < -1500.f)
	{
		UE_LOG(LogEyes, Warning, TEXT("Fell out of the district at %s; respawning"), *GetActorLocation().ToString());
		Respawn();
	}
	UpdateView(DeltaTime);
	UpdateArms(DeltaTime);
	UpdateLegs(DeltaTime);
}
