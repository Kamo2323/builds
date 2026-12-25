#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDAir.generated.h"

class UInstancedStaticMeshComponent;
class USpotLightComponent;
class UStaticMeshComponent;
class USceneComponent;

/** Things in the air: sentry drones, the gunship passes and the falling leaflets. All on city time. */
UCLASS()
class AEDAir : public AActor
{
	GENERATED_BODY()

public:
	AEDAir();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FDrone
	{
		USceneComponent* Root = nullptr;
		USpotLightComponent* Search = nullptr;
		TArray<UStaticMeshComponent*> Rotors;
		FVector Centre;
		float Radius = 400.f;
		float Speed = 0.2f;
		float Phase = 0.f;
	};
	struct FShip
	{
		USceneComponent* Root = nullptr;
		TArray<UStaticMeshComponent*> Rotors;
		TArray<FVector> Path;
		float Length = 0.f;
		float Speed = 1900.f;
		float Delay = 0.f;
		float Period = 60.f;
	};
	struct FLeaf
	{
		float X, Y, Phase, Fall, Sway, Spin;
	};

	USceneComponent* Group(const TCHAR* Prefix, int32 Index);
	UStaticMeshComponent* Part(USceneComponent* Parent, const FString& Mesh, const FVector& At);
	void PlaceLeaves(float Time);

	TArray<FDrone> Drones;
	TArray<FShip> Ships;
	TArray<FLeaf> Leaves;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Paper;
	float LeafTop = 1300.f;
};
