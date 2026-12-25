#include "EDAir.h"
#include "EDCommon.h"
#include "EDSound.h"
#include "EDTime.h"

#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"

AEDAir::AEDAir()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

USceneComponent* AEDAir::Group(const TCHAR* Prefix, int32 Index)
{
	USceneComponent* C = NewObject<USceneComponent>(this, *FString::Printf(TEXT("%s%d"), Prefix, Index));
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	return C;
}

UStaticMeshComponent* AEDAir::Part(USceneComponent* Parent, const FString& Mesh, const FVector& At)
{
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetStaticMesh(ED::Mesh(Mesh));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetupAttachment(Parent);
	C->SetRelativeLocation(At);
	C->RegisterComponent();
	return C;
}

void AEDAir::BeginPlay()
{
	Super::BeginPlay();
	int32 Index = 0;
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("drone")))
	{
		FDrone D;
		D.Centre = ED::Xf(A).GetLocation();
		D.Radius = float(ED::Num(A, TEXT("radius"), 4)) * 100.f;
		D.Speed = float(ED::Num(A, TEXT("speed"), 0.2));
		D.Phase = float(ED::Num(A, TEXT("phase")));
		D.Root = Group(TEXT("Drone"), Index++);
		Part(D.Root, TEXT("SM_drone"), FVector::ZeroVector);
		Part(D.Root, TEXT("SM_drone_beacon"), FVector::ZeroVector);
		for (int32 X = -1; X <= 1; X += 2)
		{
			for (int32 Y = -1; Y <= 1; Y += 2)
			{
				D.Rotors.Add(Part(D.Root, TEXT("SM_drone_rotor"), ED::P(X * 0.55, Y * 0.46, 0.06)));
			}
		}
		if (ED::Flag(A, TEXT("sweep")))
		{
			USpotLightComponent* S = NewObject<USpotLightComponent>(this);
			S->SetMobility(EComponentMobility::Movable);
			S->SetupAttachment(D.Root);
			S->IntensityUnits = ELightUnits::Lumens;
			S->SetIntensity(1400.f);
			S->SetLightColor(FLinearColor(0.86f, 0.92f, 1.f));
			S->SetOuterConeAngle(13.f);
			S->SetInnerConeAngle(4.f);
			S->SetAttenuationRadius(2600.f);
			S->VolumetricScatteringIntensity = 1.5f;
			S->SetCastShadows(false);
			S->SetRelativeLocation(FVector(0, 0, -30));
			S->RegisterComponent();
			D.Search = S;
		}
		if (AEDSound* Sound = AEDSound::Get(this))
		{
			Sound->Attach(TEXT("S_drone_loop"), D.Root, 0.55f, 2600.f);
		}
		Drones.Add(D);
	}

	Index = 0;
	for (const TSharedPtr<FJsonObject>& A : ED::Actors(TEXT("aircraft")))
	{
		FShip S;
		const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
		if (A->TryGetArrayField(TEXT("path"), Points))
		{
			for (const TSharedPtr<FJsonValue>& V : *Points)
			{
				const TArray<TSharedPtr<FJsonValue>>& P = V->AsArray();
				S.Path.Add(ED::P(P[0]->AsNumber(), P[1]->AsNumber(), P[2]->AsNumber()));
			}
		}
		for (int32 I = 1; I < S.Path.Num(); ++I)
		{
			S.Length += float(FVector::Dist(S.Path[I - 1], S.Path[I]));
		}
		S.Speed = float(ED::Num(A, TEXT("speed"), 19)) * 100.f;
		S.Delay = float(ED::Num(A, TEXT("delay")));
		S.Period = float(ED::Num(A, TEXT("period"), 60));
		S.Root = Group(TEXT("Ship"), Index++);
		Part(S.Root, TEXT("SM_gunship"), FVector::ZeroVector);
		S.Rotors.Add(Part(S.Root, TEXT("SM_ship_rotor_big"), ED::P(-6.1, 0.1, 0.2)));
		S.Rotors.Add(Part(S.Root, TEXT("SM_ship_rotor_big"), ED::P(6.1, 0.1, 0.2)));
		S.Rotors.Add(Part(S.Root, TEXT("SM_ship_rotor_small"), ED::P(-3.15, -5.5, 0.65)));
		S.Rotors.Add(Part(S.Root, TEXT("SM_ship_rotor_small"), ED::P(3.15, -5.5, 0.65)));
		USpotLightComponent* Lamp = NewObject<USpotLightComponent>(this);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetupAttachment(S.Root);
		Lamp->SetRelativeLocationAndRotation(FVector(500, 0, -150), FRotator(-55, 0, 0));
		Lamp->IntensityUnits = ELightUnits::Lumens;
		Lamp->SetIntensity(6000.f);
		Lamp->SetOuterConeAngle(9.f);
		Lamp->SetInnerConeAngle(3.f);
		Lamp->SetAttenuationRadius(9000.f);
		Lamp->VolumetricScatteringIntensity = 1.2f;
		Lamp->SetCastShadows(false);
		Lamp->RegisterComponent();
		if (AEDSound* Sound = AEDSound::Get(this))
		{
			Sound->Attach(TEXT("S_aircraft_loop"), S.Root, 1.f, 9000.f);
		}
		Ships.Add(S);
	}

	const TArray<TSharedPtr<FJsonObject>> Falls = ED::Actors(TEXT("paperfall"));
	if (!Falls.IsEmpty())
	{
		const FVector Extent = ED::Vec(Falls[0], TEXT("extent"), FVector(5, 30, 13));
		const FVector Base = ED::Design(ED::Xf(Falls[0]).GetLocation());
		LeafTop = float(Extent.Z) * 100.f;
		Paper = NewObject<UInstancedStaticMeshComponent>(this);
		Paper->SetStaticMesh(ED::Mesh(TEXT("SM_leaflet")));
		Paper->SetMobility(EComponentMobility::Movable);
		Paper->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Paper->SetCastShadow(false);
		Paper->SetupAttachment(RootComponent);
		Paper->RegisterComponent();
		FRandomStream Random(77);
		const int32 Count = int32(ED::Num(Falls[0], TEXT("count"), 150));
		for (int32 I = 0; I < Count; ++I)
		{
			FLeaf L;
			L.X = float(Base.X + Random.FRandRange(-1.f, 1.f) * Extent.X);
			L.Y = float(Base.Y + Random.FRandRange(-0.5f, 0.5f) * Extent.Y);
			L.Phase = Random.FRandRange(0.f, 1000.f);
			L.Fall = Random.FRandRange(45.f, 95.f);
			L.Sway = Random.FRandRange(18.f, 60.f);
			L.Spin = Random.FRandRange(-160.f, 160.f);
			Leaves.Add(L);
			Paper->AddInstance(FTransform::Identity, true);
		}
		PlaceLeaves(11.f);
	}
}

void AEDAir::PlaceLeaves(float Time)
{
	if (!Paper)
	{
		return;
	}
	for (int32 I = 0; I < Leaves.Num(); ++I)
	{
		const FLeaf& L = Leaves[I];
		// Falls, then lies on the water for a while before returning to the top.
		const float Cycle = LeafTop * 1.35f;
		const float Down = FMath::Fmod(Time * L.Fall + L.Phase * 10.f, Cycle);
		const float Height = FMath::Max(1.2f, LeafTop - Down);
		const bool bLanded = Height <= 1.5f;
		const float S = bLanded ? (Down - LeafTop) / L.Fall : 0.f;
		const float T = bLanded ? Time - S : Time;
		FVector At = ED::P(L.X, L.Y, 0.0) + FVector(FMath::Cos(T * 0.9f + L.Phase) * L.Sway, FMath::Sin(T * 1.3f + L.Phase * 2.f) * L.Sway, Height);
		const FRotator Turn = bLanded ? FRotator(0.f, L.Phase * 57.f, 0.f)
			: FRotator(FMath::Sin(Time * 2.1f + L.Phase) * 70.f, Time * L.Spin * 0.4f + L.Phase * 57.f, FMath::Cos(Time * 1.7f + L.Phase) * 80.f);
		Paper->UpdateInstanceTransform(I, FTransform(Turn, At), true, false, true);
	}
	Paper->MarkRenderInstancesDirty();
}

void AEDAir::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	if (!Clock || Clock->Delta() <= 0.f)
	{
		return;   // held: everything stays exactly where it is
	}
	const float T = Clock->Now();

	for (FDrone& D : Drones)
	{
		const float A = T * D.Speed + D.Phase;
		const FVector At = D.Centre + FVector(FMath::Sin(A) * D.Radius * 1.4f, FMath::Cos(A) * D.Radius * 0.55f,
			FMath::Sin(T * 0.8f + D.Phase) * 45.f);
		const FVector Heading(FMath::Cos(A) * 1.4f * FMath::Sign(D.Speed), -FMath::Sin(A) * 0.55f * FMath::Sign(D.Speed), 0);
		FRotator Face = Heading.Rotation();
		Face.Pitch = -6.f;
		Face.Roll = FMath::Sin(A * 2.f) * 7.f;
		D.Root->SetWorldLocationAndRotation(At, Face);
		for (int32 I = 0; I < D.Rotors.Num(); ++I)
		{
			D.Rotors[I]->SetRelativeRotation(FRotator(0.f, FMath::Fmod(T * 2900.f * (I % 2 ? 1.f : -1.f), 360.f), 0.f));
		}
		if (D.Search)
		{
			D.Search->SetRelativeRotation(FRotator(-72.f + FMath::Sin(T * 0.6f + D.Phase) * 14.f, FMath::Sin(T * 0.37f + D.Phase) * 60.f, 0.f));
		}
	}

	for (FShip& S : Ships)
	{
		const float Since = T - S.Delay;
		const float Along = Since < 0.f ? -1.f : FMath::Fmod(Since, S.Period) * S.Speed;
		const bool bShow = Along >= 0.f && Along < S.Length && S.Path.Num() > 1;
		S.Root->SetVisibility(bShow, true);
		if (!bShow)
		{
			continue;
		}
		float Left = Along;
		int32 Segment = 0;
		float Span = float(FVector::Dist(S.Path[0], S.Path[1]));
		while (Left > Span && Segment < S.Path.Num() - 2)
		{
			Left -= Span;
			++Segment;
			Span = float(FVector::Dist(S.Path[Segment], S.Path[Segment + 1]));
		}
		const float U = FMath::Clamp(Left / FMath::Max(Span, 1.f), 0.f, 1.f);
		auto At = [&S](int32 I) { return S.Path[FMath::Clamp(I, 0, S.Path.Num() - 1)]; };
		auto Curve = [&](float V) { return FMath::CubicCRSplineInterp(At(Segment - 1), At(Segment), At(Segment + 1), At(Segment + 2), 0.f, 1.f, 2.f, 3.f, 1.f + V); };
		const FVector Here = Curve(U);
		const FVector Ahead = Curve(U + 0.02f);
		FRotator Face = (Ahead - Here).Rotation();
		Face.Pitch *= 0.5f;
		S.Root->SetWorldLocationAndRotation(Here, Face);
		for (UStaticMeshComponent* Rotor : S.Rotors)
		{
			Rotor->SetRelativeRotation(FRotator(0.f, FMath::Fmod(T * 2100.f, 360.f), 0.f));
		}
	}

	PlaceLeaves(T);
}
