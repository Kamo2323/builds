#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDSound.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;

/**
 * All sound. City loops crossfade with where the player stands (open rain, under cover, under cloth,
 * indoors, underground, up on the roof). Holding the city drops its sound away; letting go rushes back.
 * The player's own noises and the eye carry on throughout.
 */
UCLASS()
class AEDSound : public AActor
{
	GENERATED_BODY()

public:
	AEDSound();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	static AEDSound* Get(const UObject* Context);

	void Play2D(const FString& Name, float Volume = 1.f, float Pitch = 1.f);
	void PlayAt(const FString& Name, const FVector& Where, float Volume = 1.f, float Pitch = 1.f, float Reach = 2000.f);
	/** A positional loop that falls silent while the city is held. */
	void Attach(const FString& Name, USceneComponent* To, float Volume, float Reach);
	void Thunder();

private:
	USoundBase* Load(const FString& Name);
	USoundAttenuation* Falloff(float Reach);
	UAudioComponent* Loop(const FString& Name);
	void OnFreeze(bool bFrozen);

	struct FPlaced
	{
		TWeakObjectPtr<UAudioComponent> Voice;
		float Volume = 1.f;
		bool bCity = true;
		bool bRain = false; // goes quiet when the player turns the rain off
	};

	UPROPERTY() TMap<FString, TObjectPtr<USoundBase>> Cache;
	UPROPERTY() TMap<int32, TObjectPtr<USoundAttenuation>> Falloffs;
	UPROPERTY() TMap<FString, TObjectPtr<UAudioComponent>> Beds;
	TMap<FString, float> Levels;
	TArray<FPlaced> Placed;
	float NextEvent = 9.f;
	float ThunderIn = -1.f;
};
