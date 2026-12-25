#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDWorld.generated.h"

class UInstancedStaticMeshComponent;
class ULocalLightComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UPostProcessComponent;
class USkyLightComponent;
class UStaticMeshComponent;

/** Builds the district from layout.json and runs what has no better home: weather, light flicker, grading. */
UCLASS()
class AEDWorld : public AActor
{
	GENERATED_BODY()

public:
	AEDWorld();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	static void Command(UWorld* World, const FString& Text);

private:
	void ApplyQuality();
	void BuildGeometry();
	void BuildBlockers();
	void BuildLights();
	void BuildAtmosphere();
	void BuildWeather();
	void SpawnResidents();
	UStaticMeshComponent* AddMesh(const FString& Name, const FTransform& Where, bool bShadow = false);

	struct FFlicker
	{
		TWeakObjectPtr<ULocalLightComponent> Light;
		float Base = 0.f;
		float Amount = 0.f;
		float Seed = 0.f;
	};
	TArray<FFlicker> Flickering;

	UPROPERTY() TObjectPtr<UDirectionalLightComponent> SkyFill;
	UPROPERTY() TObjectPtr<USkyLightComponent> Ambient;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Grade;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> CameraFields;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> RainMeshes;
	bool bRainShown = true;

	float Recapture = 0.6f;
	int32 Recaptures = 0;
	float NextStrike = 37.f;
	float Flash = 0.f;
};
