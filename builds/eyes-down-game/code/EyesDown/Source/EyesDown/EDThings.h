#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDThings.generated.h"

class FJsonObject;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** A loose object. While the city is held it hangs where it is until something the player does wakes it. */
UCLASS()
class AEDProp : public AActor
{
	GENERATED_BODY()

public:
	AEDProp();
	virtual void BeginPlay() override;
	void Setup(const TSharedPtr<FJsonObject>& Data);
	void Reset();

private:
	void OnFreeze(bool bFrozen);
	UFUNCTION() void OnBump(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* Theirs, FVector Impulse, const FHitResult& Hit);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	FTransform Home;
	FVector HeldVelocity = FVector::ZeroVector;
	FVector HeldSpin = FVector::ZeroVector;
	FString Kind = TEXT("wood");
	double QuietUntil = 0.0;
	bool bHeld = false;
};

/** A pane that shatters into pre-cut pieces. */
UCLASS()
class AEDGlass : public AActor
{
	GENERATED_BODY()

public:
	AEDGlass();
	virtual void BeginPlay() override;
	void Setup(const TSharedPtr<FJsonObject>& Data);
	void Shatter(const FVector& Where, const FVector& Direction);
	void Reset();
	bool IsBroken() const { return bBroken; }
	/** The middle of the broken pieces, for the tests. */
	FVector ShardCentre() const;

private:
	void OnFreeze(bool bFrozen);
	void HoldShards();
	void ReleaseShards();

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Pane;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Shards;
	/** Speed and spin of each shard while it hangs, in the order of Shards. */
	TArray<TPair<FVector, FVector>> Held;
	FTimerHandle HoldSoon;
	bool bBroken = false;
};

/** A public display that notices the player. */
UCLASS()
class AEDScreen : public AActor
{
	GENERATED_BODY()

public:
	AEDScreen();
	virtual void Tick(float DeltaTime) override;
	void Setup(const TSharedPtr<FJsonObject>& Data);
	void Hit();

private:
	void Show(const FString& Image);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<UPointLightComponent> Spill;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Display;
	FString Idle = TEXT("eyesdown");
	FString Current;
	float Think = 0.f;
	float Glitch = 0.f;
};

/** One bolt of light from the pulse gun. */
UCLASS()
class AEDPulse : public AActor
{
	GENERATED_BODY()

public:
	AEDPulse();
	virtual void Tick(float DeltaTime) override;
	void Launch(const FVector& Direction, AActor* Shooter, float Light);

private:
	void Strike(const FHitResult& Hit);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Core;
	UPROPERTY() TObjectPtr<UPointLightComponent> Glow;
	UPROPERTY() TObjectPtr<AActor> Source;
	FVector Heading = FVector::ForwardVector;
	float Travelled = 0.f;
};

/** Pooled short-lived effects: impact rings, droplet bursts and light flashes. All run on real time. */
UCLASS()
class AEDFx : public AActor
{
	GENERATED_BODY()

public:
	AEDFx();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	static AEDFx* Get(const UObject* Context);

	void Ring(const FVector& Where, const FVector& Normal, float Size, float Strength);
	void Burst(const FVector& Where, const FVector& Normal, float Size, float Strength);
	void Flash(const FVector& Where, const FLinearColor& Colour, float Lumens);

private:
	UStaticMeshComponent* Make(UStaticMesh* Mesh, UMaterialInterface* Material);

	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rings;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Bursts;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lights;
	TArray<float> LightAge;
	TArray<float> LightPeak;
	int32 NextRing = 0;
	int32 NextBurst = 0;
	int32 NextLight = 0;
};
