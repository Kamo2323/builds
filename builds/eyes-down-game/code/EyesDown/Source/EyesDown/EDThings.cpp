#include "EDThings.h"
#include "EDCommon.h"
#include "EDCrowd.h"
#include "EDEye.h"
#include "EDSound.h"
#include "EDTime.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

// ------------------------------------------------------------------ props
AEDProp::AEDProp()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionProfileName(TEXT("PhysicsActor"));
	Mesh->SetNotifyRigidBodyCollision(true);
}

void AEDProp::BeginPlay()
{
	Super::BeginPlay();
	Mesh->OnComponentHit.AddDynamic(this, &AEDProp::OnBump);
	if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this))
	{
		Clock->OnFreezeChanged.AddUObject(this, &AEDProp::OnFreeze);
	}
}

void AEDProp::Setup(const TSharedPtr<FJsonObject>& Data)
{
	Home = ED::Xf(Data);
	Kind = ED::Str(Data, TEXT("sound"), TEXT("wood"));
	Mesh->SetStaticMesh(ED::Mesh(ED::Str(Data, TEXT("mesh"))));
	SetActorTransform(Home);
	Mesh->SetMassOverrideInKg(NAME_None, float(ED::Num(Data, TEXT("mass"), 5.0)), true);
	Mesh->SetSimulatePhysics(true);
	Mesh->PutRigidBodyToSleep();
}

void AEDProp::Reset()
{
	Mesh->SetSimulatePhysics(false);
	SetActorTransform(Home, false, nullptr, ETeleportType::TeleportPhysics);
	Mesh->SetSimulatePhysics(true);
	Mesh->PutRigidBodyToSleep();
	bHeld = false;
}

void AEDProp::OnFreeze(bool bFrozen)
{
	if (bFrozen)
	{
		bHeld = Mesh->RigidBodyIsAwake();
		if (bHeld)
		{
			HeldVelocity = Mesh->GetPhysicsLinearVelocity();
			HeldSpin = Mesh->GetPhysicsAngularVelocityInDegrees();
			Mesh->PutRigidBodyToSleep();
		}
	}
	else if (bHeld)
	{
		bHeld = false;
		// Untouched things carry on exactly as they were going.
		if (!Mesh->RigidBodyIsAwake())
		{
			Mesh->WakeRigidBody();
			Mesh->SetPhysicsLinearVelocity(HeldVelocity);
			Mesh->SetPhysicsAngularVelocityInDegrees(HeldSpin);
		}
	}
}

void AEDProp::OnBump(UPrimitiveComponent*, AActor*, UPrimitiveComponent*, FVector Impulse, const FHitResult& Hit)
{
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const float Speed = float(Impulse.Size()) / FMath::Max(Mesh->GetMass(), 0.1f);
	if (!Clock || Clock->RealTime() < QuietUntil || Speed < 70.f)
	{
		return;
	}
	QuietUntil = Clock->RealTime() + 0.22;
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		const TCHAR* Name = Kind == TEXT("metal") ? TEXT("F_prop_metal") : Kind == TEXT("can") ? TEXT("F_prop_can")
			: Kind == TEXT("glass") ? TEXT("F_shard") : TEXT("F_prop_wood");
		Sound->PlayAt(Name, Hit.ImpactPoint, FMath::Clamp(Speed / 500.f, 0.15f, 1.f), FMath::FRandRange(0.9f, 1.12f), 1800.f);
	}
}

// ------------------------------------------------------------------ glass
AEDGlass::AEDGlass()
{
	Pane = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pane"));
	RootComponent = Pane;
	Pane->SetMobility(EComponentMobility::Movable);
	Pane->SetCollisionProfileName(TEXT("BlockAll"));
}

void AEDGlass::BeginPlay()
{
	Super::BeginPlay();
	if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this))
	{
		Clock->OnFreezeChanged.AddUObject(this, &AEDGlass::OnFreeze);
	}
}

void AEDGlass::OnFreeze(bool bFrozen)
{
	bFrozen ? HoldShards() : ReleaseShards();
}

void AEDGlass::HoldShards()
{
	if (!bBroken || !Held.IsEmpty())
	{
		return;
	}
	for (UStaticMeshComponent* Shard : Shards)
	{
		Held.Emplace(Shard->GetPhysicsLinearVelocity(), Shard->GetPhysicsAngularVelocityInDegrees());
		Shard->SetSimulatePhysics(false);
	}
}

void AEDGlass::ReleaseShards()
{
	GetWorldTimerManager().ClearTimer(HoldSoon);
	for (int32 I = 0; I < Held.Num() && I < Shards.Num(); ++I)
	{
		Shards[I]->SetSimulatePhysics(true);
		Shards[I]->SetPhysicsLinearVelocity(Held[I].Key);
		Shards[I]->SetPhysicsAngularVelocityInDegrees(Held[I].Value);
	}
	Held.Reset();
}

FVector AEDGlass::ShardCentre() const
{
	FVector Sum = FVector::ZeroVector;
	for (const UStaticMeshComponent* Shard : Shards)
	{
		Sum += Shard->GetComponentLocation();
	}
	return Shards.IsEmpty() ? GetActorLocation() : Sum / Shards.Num();
}

void AEDGlass::Setup(const TSharedPtr<FJsonObject>& Data)
{
	Pane->SetMobility(EComponentMobility::Movable);
	Pane->SetStaticMesh(ED::Mesh(TEXT("SM_glasspane")));
	FTransform Where = ED::Xf(Data);
	const float W = float(ED::Num(Data, TEXT("w"), 1.4));
	const float H = float(ED::Num(Data, TEXT("h"), 1.5));
	Where.SetScale3D(FVector(W / 1.4f, 1.f, H / 1.5f));
	SetActorTransform(Where);
}

void AEDGlass::Shatter(const FVector& Where, const FVector& Direction)
{
	if (bBroken)
	{
		return;
	}
	bBroken = true;
	Pane->SetVisibility(false);
	Pane->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const FTransform Frame = GetActorTransform();
	const TArray<TSharedPtr<FJsonObject>> List = ED::Entries(TEXT("shards"));
	for (const TSharedPtr<FJsonObject>& Entry : List)
	{
		const FVector Offset = ED::Vec(Entry, TEXT("offset"));
		const FVector Local(Offset.Y * 100.0, Offset.X * 100.0, Offset.Z * 100.0);
		UStaticMeshComponent* Shard = NewObject<UStaticMeshComponent>(this);
		Shard->SetStaticMesh(ED::Mesh(ED::Str(Entry, TEXT("mesh"))));
		Shard->SetMobility(EComponentMobility::Movable);
		Shard->SetWorldTransform(FTransform(Frame.GetRotation(), Frame.TransformPosition(Local), Frame.GetScale3D()));
		Shard->SetCollisionProfileName(TEXT("PhysicsActor"));
		Shard->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Shard->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Shard->RegisterComponent();
		Shard->SetSimulatePhysics(true);
		const FVector Away = Shard->GetComponentLocation() - Where;
		const float Near = FMath::Clamp(1.f - float(Away.Size()) / 160.f, 0.1f, 1.f);
		Shard->AddImpulse(Direction * (90.f + 330.f * Near) + Away.GetSafeNormal() * 120.f * Near + FVector(0, 0, FMath::FRandRange(-20.f, 90.f)), NAME_None, true);
		Shard->AddAngularImpulseInDegrees(FMath::VRand() * 260.f * Near, NAME_None, true);
		Shards.Add(Shard);
	}
	// Broken while the city is held: let the pieces part for a moment, then hang them in the air.
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (Clock && Clock->IsFrozen())
	{
		GetWorldTimerManager().SetTimer(HoldSoon, this, &AEDGlass::HoldShards, 0.08f, false);
	}
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		Sound->PlayAt(FMath::RandBool() ? TEXT("F_glass_break_1") : TEXT("F_glass_break_2"), Where, 1.f, FMath::FRandRange(0.94f, 1.06f), 3500.f);
	}
}

void AEDGlass::Reset()
{
	for (UStaticMeshComponent* Shard : Shards)
	{
		if (Shard)
		{
			Shard->DestroyComponent();
		}
	}
	Shards.Reset();
	Held.Reset();
	GetWorldTimerManager().ClearTimer(HoldSoon);
	bBroken = false;
	Pane->SetVisibility(true);
	Pane->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
}

// ------------------------------------------------------------------ screens
AEDScreen::AEDScreen()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Mesh->SetCollisionObjectType(ECC_WorldDynamic);
	Mesh->SetCollisionResponseToAllChannels(ECR_Ignore);
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Spill = CreateDefaultSubobject<UPointLightComponent>(TEXT("Spill"));
	Spill->SetupAttachment(Mesh);
}

void AEDScreen::Setup(const TSharedPtr<FJsonObject>& Data)
{
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetStaticMesh(ED::Mesh(ED::Str(Data, TEXT("mesh"), TEXT("SM_screen"))));
	SetActorTransform(ED::Xf(Data));
	Idle = ED::Str(Data, TEXT("idle"), TEXT("eyesdown"));
	if (const UStaticMesh* Asset = Mesh->GetStaticMesh())
	{
		const TArray<FStaticMaterial>& Slots = Asset->GetStaticMaterials();
		for (int32 I = 0; I < Slots.Num(); ++I)
		{
			if (Slots[I].MaterialSlotName.ToString().StartsWith(TEXT("led")))
			{
				Display = Mesh->CreateAndSetMaterialInstanceDynamic(I);
				break;
			}
		}
	}
	// The screen faces local +Y. A short-range red light carries its glow onto the wet ground.
	Spill->SetMobility(EComponentMobility::Movable);
	Spill->IntensityUnits = ELightUnits::Lumens;
	Spill->SetRelativeLocation(FVector(0.0, 45.0, -20.0));
	Spill->SetIntensity(130.f);
	Spill->SetAttenuationRadius(520.f);
	Spill->SetLightColor(FLinearColor(1.f, 0.11f, 0.05f));
	Spill->SetCastShadows(false);
	Spill->MaxDrawDistance = 4500.f;
	Spill->MaxDistanceFadeRange = 800.f;
	Spill->VolumetricScatteringIntensity = 0.6f;
	Think = FMath::FRand() * 0.2f;
	Show(Idle);
}

void AEDScreen::Show(const FString& Image)
{
	if (Current == Image)
	{
		return;
	}
	Current = Image;
	if (Display)
	{
		if (UTexture2D* Texture = ED::Texture(FString::Printf(TEXT("T_led_%s_C"), *Image)))
		{
			Display->SetTextureParameterValue(TEXT("Image"), Texture);
		}
	}
}

void AEDScreen::Hit()
{
	Glitch = 2.2f;
	Think = 0.f;
}

void AEDScreen::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const bool bWasGlitching = Glitch > 0.f;
	Glitch = FMath::Max(0.f, Glitch - DeltaTime);
	if (Display && (bWasGlitching || Glitch > 0.f))
	{
		Display->SetScalarParameterValue(TEXT("Glitch"), FMath::Min(1.f, Glitch));
	}
	Think -= DeltaTime;
	if (Think > 0.f)
	{
		return;
	}
	Think = 0.2f;
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Clock || !Camera)
	{
		return;
	}
	const float Distance = float(FVector::Dist(Camera->GetCameraLocation(), GetActorLocation()));
	FString Want = Idle;
	if (Glitch > 0.f)
	{
		Want = TEXT("noshot");
	}
	else if (Clock->IsFrozen())
	{
		Want = TEXT("looked");
	}
	else if (Clock->FreezeCount() > 0 && Clock->SinceToggle() < 4.f)
	{
		Want = TEXT("release");
	}
	else if (Distance < 420.f)
	{
		Want = Distance < 250.f ? TEXT("you") : TEXT("seeyou");
	}
	Show(Want);
}

// ------------------------------------------------------------------ pulse
AEDPulse::AEDPulse()
{
	PrimaryActorTick.bCanEverTick = true;
	Core = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Core"));
	RootComponent = Core;
	Core->SetMobility(EComponentMobility::Movable);
	Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Core->SetCastShadow(false);
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Core);
}

void AEDPulse::Launch(const FVector& Direction, AActor* Shooter, float Light)
{
	Source = Shooter;
	Heading = Direction.GetSafeNormal();
	Core->SetMobility(EComponentMobility::Movable);
	Core->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	if (UMaterialInterface* Material = ED::Material(TEXT("MI_gun_core")))
	{
		Core->SetMaterial(0, Material);
	}
	SetActorRotation(Heading.Rotation());
	SetActorScale3D(FVector(0.42, 0.055, 0.055));
	Glow->SetMobility(EComponentMobility::Movable);
	Glow->SetUsingAbsoluteScale(true);
	Glow->IntensityUnits = ELightUnits::Lumens;
	Glow->SetIntensity(520.f * Light);
	Glow->SetAttenuationRadius(700.f);
	Glow->SetLightColor(FLinearColor(0.32f, 0.8f, 1.f));
	Glow->SetCastShadows(false);
	Glow->VolumetricScatteringIntensity = 3.f;
}

void AEDPulse::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Step = 4200.f * DeltaTime;
	const FVector From = GetActorLocation();
	const FVector To = From + Heading * Step;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(EDPulse), true);
	Params.AddIgnoredActor(this);
	Params.AddIgnoredActor(Source);
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Params))
	{
		Strike(Hit);
		Destroy();
		return;
	}
	SetActorLocation(To);
	Travelled += Step;
	if (Travelled > 22000.f)
	{
		Destroy();
	}
}

void AEDPulse::Strike(const FHitResult& Hit)
{
	const FVector At = Hit.ImpactPoint + Hit.ImpactNormal * 2.f;
	UPrimitiveComponent* Part = Hit.GetComponent();
	AActor* Other = Hit.GetActor();
	UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const bool bGround = Hit.ImpactNormal.Z > 0.75f;
	const bool bWet = bGround && !ED::IsCovered(At + FVector(0, 0, 40));

	if (AEDFx* Fx = AEDFx::Get(this))
	{
		// Close to the viewer the ring and drops are smaller and the lamp is weaker and held further off the surface.
		const APlayerCameraManager* View = UGameplayStatics::GetPlayerCameraManager(this, 0);
		const float Seen = View ? float(FVector::Dist(View->GetCameraLocation(), At)) : 320.f;
		const float Fade = ED::FlashFade(Seen);
		const float Size = FMath::Clamp(Seen / 260.f, 0.3f, 1.f);
		Fx->Ring(At, Hit.ImpactNormal, (bGround ? 2.6f : 1.4f) * Size, 0.3f + 0.7f * Size);
		Fx->Burst(At, Hit.ImpactNormal, (bWet ? 1.3f : 0.8f) * Size, 1.f);
		Fx->Flash(At + Hit.ImpactNormal * FMath::Lerp(55.f, 25.f, Fade), FLinearColor(0.32f, 0.8f, 1.f), 620.f * Fade);
	}
	if (Clock && bGround)
	{
		Clock->AddRipple(At, 1.6f);
	}
	if (AEDSound* Sound = AEDSound::Get(this))
	{
		const TCHAR* Name = bWet ? TEXT("F_pulse_water") : nullptr;
		const FString Pick = FString::Printf(TEXT("F_pulse_hit_%d"), FMath::RandRange(1, 3));
		Sound->PlayAt(Name ? FString(Name) : Pick, At, 0.95f, FMath::FRandRange(0.92f, 1.08f), 4500.f);
	}
	if (Part && Part->IsSimulatingPhysics())
	{
		Part->AddImpulseAtLocation(Heading * 2600.f, At);
	}
	if (AEDGlass* Glass = Cast<AEDGlass>(Other))
	{
		Glass->Shatter(At, Heading);
	}
	else if (AEDScreen* Screen = Cast<AEDScreen>(Other))
	{
		Screen->Hit();
	}
	else if (AEDCrowd* Crowd = Cast<AEDCrowd>(Other))
	{
		Crowd->Disturb(Part);
	}
	else if (AEDEye* Eye = Cast<AEDEye>(Other))
	{
		Eye->Flinch();
	}
}

// ------------------------------------------------------------------ effects
AEDFx::AEDFx()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AEDFx* AEDFx::Get(const UObject* Context)
{
	return Cast<AEDFx>(UGameplayStatics::GetActorOfClass(Context, AEDFx::StaticClass()));
}

UStaticMeshComponent* AEDFx::Make(UStaticMesh* Mesh, UMaterialInterface* Material)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(false);
	C->bVisibleInRayTracing = false;
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	if (Material)
	{
		C->SetMaterial(0, Material);
		C->CreateAndSetMaterialInstanceDynamic(0);
	}
	C->SetVisibility(false);
	return C;
}

void AEDFx::BeginPlay()
{
	Super::BeginPlay();
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UStaticMesh* Spray = ED::Mesh(TEXT("SM_fx_burst"));
	UMaterialInterface* RingMaterial = ED::Material(TEXT("M_Ring"));
	for (int32 I = 0; I < 24; ++I)
	{
		Rings.Add(Make(Plane, RingMaterial));
		Bursts.Add(Make(Spray, nullptr));
		Bursts.Last()->CreateAndSetMaterialInstanceDynamic(0);
		Bursts.Last()->SetBoundsScale(4.f);
	}
	for (int32 I = 0; I < 8; ++I)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(this);
		L->SetMobility(EComponentMobility::Movable);
		L->IntensityUnits = ELightUnits::Lumens;
		L->SetAttenuationRadius(650.f);
		L->SetCastShadows(false);
		L->SetIntensity(0.f);
		L->SetupAttachment(RootComponent);
		L->RegisterComponent();
		L->SetVisibility(false);
		Lights.Add(L);
		LightAge.Add(10.f);
		LightPeak.Add(0.f);
	}
}

namespace
{
	void Arm(UStaticMeshComponent* C, const FVector& Where, const FVector& Normal, const FVector& Scale, float Start, float Strength)
	{
		C->SetWorldLocationAndRotation(Where, FRotationMatrix::MakeFromZ(Normal).Rotator());
		C->SetWorldScale3D(Scale);
		C->SetVisibility(true);
		if (UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(C->GetMaterial(0)))
		{
			M->SetScalarParameterValue(TEXT("Start"), Start);
			M->SetScalarParameterValue(TEXT("Strength"), Strength);
		}
	}
}

void AEDFx::Ring(const FVector& Where, const FVector& Normal, float Size, float Strength)
{
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (Rings.IsEmpty() || !Clock)
	{
		return;
	}
	Arm(Rings[NextRing], Where, Normal, FVector(Size, Size, 1.f), Clock->RealTime(), Strength);
	NextRing = (NextRing + 1) % Rings.Num();
}

void AEDFx::Burst(const FVector& Where, const FVector& Normal, float Size, float Strength)
{
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (Bursts.IsEmpty() || !Clock)
	{
		return;
	}
	Arm(Bursts[NextBurst], Where, Normal, FVector(Size), Clock->RealTime(), Strength);
	NextBurst = (NextBurst + 1) % Bursts.Num();
}

void AEDFx::Flash(const FVector& Where, const FLinearColor& Colour, float Lumens)
{
	if (Lights.IsEmpty())
	{
		return;
	}
	UPointLightComponent* L = Lights[NextLight];
	L->SetWorldLocation(Where);
	L->SetLightColor(Colour);
	L->SetVisibility(true);
	LightAge[NextLight] = 0.f;
	LightPeak[NextLight] = Lumens;
	NextLight = (NextLight + 1) % Lights.Num();
}

void AEDFx::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (int32 I = 0; I < Lights.Num(); ++I)
	{
		if (LightAge[I] > 0.6f)
		{
			continue;
		}
		LightAge[I] += DeltaTime;
		const float K = FMath::Max(0.f, 1.f - LightAge[I] / 0.45f);
		Lights[I]->SetIntensity(LightPeak[I] * K * K);
		if (LightAge[I] > 0.6f)
		{
			Lights[I]->SetVisibility(false);
		}
	}
}
