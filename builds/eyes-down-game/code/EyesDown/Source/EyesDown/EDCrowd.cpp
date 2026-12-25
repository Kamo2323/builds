#include "EDCrowd.h"
#include "EDCommon.h"
#include "EDSound.h"
#include "EDTime.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	const FTransform Hidden(FRotator::ZeroRotator, FVector(0, 0, -100000), FVector::ZeroVector);
}

AEDCrowd::AEDCrowd()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

UInstancedStaticMeshComponent* AEDCrowd::Batch(const FString& Mesh, bool bShadow)
{
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this);
	C->SetStaticMesh(ED::Mesh(Mesh));
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bShadow);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	return C;
}

void AEDCrowd::BeginPlay()
{
	Super::BeginPlay();
	for (int32 I = 0; I < 4; ++I)
	{
		Bodies.Add(Batch(FString::Printf(TEXT("SM_cit_body%d"), I), true));
		NearPonchos.Add(Batch(FString::Printf(TEXT("SM_cit_poncho%d"), I), true));
		FarPonchos.Add(Batch(FString::Printf(TEXT("SM_cit_poncho_far%d"), I), true));
	}
	for (int32 I = 0; I < 6; ++I)
	{
		Heads.Add(Batch(FString::Printf(TEXT("SM_cit_head%d"), I), false));
		Glints.Add(Batch(FString::Printf(TEXT("SM_cit_glint%d"), I), false));
		NearHoods.Add(Batch(FString::Printf(TEXT("SM_cit_hood%d"), I), true));
		FarHoods.Add(Batch(FString::Printf(TEXT("SM_cit_hood_far%d"), I), false));
	}

	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("citizen")))
	{
		FPerson P;
		P.Base = ED::Xf(A);
		P.Body = int32(ED::Num(A, TEXT("body"))) % 4;
		P.Head = int32(ED::Num(A, TEXT("head"))) % 6;
		P.Bow = float(ED::Num(A, TEXT("bow"), 30));
		P.Phase = float(ED::Num(A, TEXT("phase")));
		P.Pitch = P.Bow;
		P.BodyAt = Bodies[P.Body]->AddInstance(P.Base, true);
		P.NearAt = NearPonchos[P.Body]->AddInstance(Hidden, true);
		P.FarAt = FarPonchos[P.Body]->AddInstance(P.Base, true);
		P.HeadAt = Heads[P.Head]->AddInstance(P.Base, true);
		Glints[P.Head]->AddInstance(P.Base, true);
		NearHoods[P.Head]->AddInstance(Hidden, true);
		FarHoods[P.Head]->AddInstance(P.Base, true);

		UCapsuleComponent* Capsule = NewObject<UCapsuleComponent>(this);
		Capsule->SetCapsuleSize(21.f, 88.f);
		Capsule->SetWorldLocation(P.Base.GetLocation() + FVector(0, 0, 88));
		Capsule->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Capsule->SetCollisionObjectType(ECC_WorldDynamic);
		Capsule->SetCollisionResponseToAllChannels(ECR_Block);
		Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Capsule->SetupAttachment(RootComponent);
		Capsule->RegisterComponent();
		Capsules.Add(Capsule);
		People.Add(P);
		Write(People.Last());
	}
}

void AEDCrowd::Write(FPerson& P)
{
	const FTransform Neck(FRotator(P.Pitch, P.Yaw, 0.f), FVector(0.0, 0.0, 150.5));
	const FTransform Head = Neck * P.Base;
	auto Set = [this](UInstancedStaticMeshComponent* C, int32 At, const FTransform& Where)
	{
		C->UpdateInstanceTransform(At, Where, true, false, true);
		Dirty.Add(C);
	};
	// Head-batch indices are shared by the glint and hood batches because all were filled in step.
	Set(Heads[P.Head], P.HeadAt, Head);
	Set(Glints[P.Head], P.HeadAt, Head);
	Set(NearHoods[P.Head], P.HeadAt, P.bNear ? Head : Hidden);
	Set(FarHoods[P.Head], P.HeadAt, P.bNear ? Hidden : Head);
	Set(NearPonchos[P.Body], P.NearAt, P.bNear ? P.Base : Hidden);
	Set(FarPonchos[P.Body], P.FarAt, P.bNear ? Hidden : P.Base);
}

void AEDCrowd::Disturb(const UPrimitiveComponent* Capsule)
{
	const int32 Index = Capsules.IndexOfByKey(Capsule);
	if (People.IsValidIndex(Index))
	{
		People[Index].Alert = 3.5f;
	}
}

void AEDCrowd::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (!Camera || !Clock)
	{
		return;
	}
	const FVector View = Camera->GetCameraLocation();
	const FVector Look = Camera->GetCameraRotation().Vector();
	const bool bHeld = Clock->IsFrozen();
	const float CosView = FMath::Cos(FMath::DegreesToRadians(Camera->GetFOVAngle() * 0.5f + 12.f));
	SnapSoundIn = FMath::Max(0.f, SnapSoundIn - DeltaTime);

	for (FPerson& P : People)
	{
		const FVector At = P.Base.GetLocation() + FVector(0, 0, 155);
		const FVector To = View - At;
		const float Distance = float(To.Size());
		bool bChanged = false;

		const bool bNear = P.bNear ? Distance < 2000.f : Distance < 1700.f;
		if (bNear != P.bNear)
		{
			P.bNear = bNear;
			bChanged = true;
		}

		// The face looks along local -X.
		const FVector Local = P.Base.InverseTransformVectorNoScale(To).GetSafeNormal();
		const float FaceYaw = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(float(-Local.Y), float(-Local.X))), -50.f, 50.f);
		const float Elevation = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(float(Local.Z), -1.f, 1.f)));
		const float FacePitch = FMath::Clamp(-Elevation, -25.f, 30.f);

		if (bHeld)
		{
			// Heads turn only when nobody is looking, and turn again if the player has moved on since.
			const bool bSeen = FVector::DotProduct(-To.GetSafeNormal(), Look) > CosView;
			const bool bStale = !P.bSnapped || FMath::Abs(FaceYaw - P.Yaw) > 20.f || FMath::Abs(FacePitch - P.Pitch) > 20.f;
			if (!bSeen && Distance < 2600.f && bStale)
			{
				P.Yaw = FaceYaw;
				P.Pitch = FacePitch;
				P.bSnapped = true;
				bChanged = true;
				if (Distance < 500.f && SnapSoundIn <= 0.f)
				{
					SnapSoundIn = 0.6f;
					if (AEDSound* Sound = AEDSound::Get(this))
					{
						Sound->PlayAt(TEXT("F_headsnap"), At, 0.8f, FMath::FRandRange(0.85f, 1.1f), 900.f);
					}
				}
			}
		}
		else
		{
			P.bSnapped = false;
			P.Alert = FMath::Max(0.f, P.Alert - DeltaTime);
			const bool bNoticed = P.Alert > 0.f || (Distance < 290.f && Local.X < 0.25f);
			const float WantYaw = bNoticed ? FaceYaw : FMath::Sin(Clock->Now() * 0.23f + P.Phase) * 2.0f;
			const float WantPitch = bNoticed ? FacePitch : P.Bow + FMath::Sin(Clock->Now() * 0.9f + P.Phase * 2.f) * 0.8f;
			const float Speed = P.Alert > 0.f ? 7.f : 1.6f;
			const float Yaw = FMath::FInterpTo(P.Yaw, WantYaw, DeltaTime, Speed);
			const float Pitch = FMath::FInterpTo(P.Pitch, WantPitch, DeltaTime, Speed);
			// Far heads are still; the small breathing motion is only worth writing up close.
			const float Threshold = Distance < 1200.f ? 0.04f : 1.5f;
			if (FMath::Abs(Yaw - P.Yaw) > Threshold * 0.5f || FMath::Abs(Pitch - P.Pitch) > Threshold * 0.5f)
			{
				P.Yaw = Yaw;
				P.Pitch = Pitch;
				bChanged = true;
			}
		}
		if (bChanged)
		{
			Write(P);
		}
	}
	for (UInstancedStaticMeshComponent* C : Dirty)
	{
		C->MarkRenderInstancesDirty();
	}
	Dirty.Reset();
}
