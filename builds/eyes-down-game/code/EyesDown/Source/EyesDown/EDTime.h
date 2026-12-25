#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "EDTime.generated.h"

class UMaterialParameterCollection;

/**
 * The city's clock. Everything that belongs to the city animates from Now() (materials read it from
 * MPC_World.WorldTime), so stopping this one number holds the whole city still. The player, the eye and
 * anything the player sets moving run on real time.
 */
UCLASS()
class UEDTimeSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UEDTimeSubsystem* Get(const UObject* Context);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	void SetFrozen(bool bNewFrozen);
	bool IsFrozen() const { return bFrozen; }

	/** City time in seconds; does not advance while frozen. */
	float Now() const { return float(CityTime); }
	/** City delta; zero while frozen. */
	float Delta() const { return CityDelta; }
	float RealTime() const { return float(Real); }
	/** 0 when the city runs, 1 when held; eased over a fraction of a second. */
	float FreezeAlpha() const { return Alpha; }
	float SinceToggle() const { return float(Real - ToggledAt); }
	int32 FreezeCount() const { return Freezes; }

	/** A ripple the player caused. It spreads in real time even while the city is held. */
	void AddRipple(const FVector& Position, float Strength);
	void SetViewPosition(const FVector& Position);
	/** The player's rain switch. The amount eases between 0 and 1, so rain thins out rather than blinking away. */
	void SetRaining(bool bOn) { bRaining = bOn; }
	bool IsRaining() const { return bRaining; }
	float RainAmount() const { return Rain; }
	void SetLightning(float Amount);
	/** Where the eye is and how it looks right now, for the water that mirrors it. */
	void SetEye(const FVector& Centre, float Radius, const FVector& Gaze, float Closed, float Pupil, float Glow);

	DECLARE_MULTICAST_DELEGATE_OneParam(FFreezeEvent, bool);
	FFreezeEvent OnFreezeChanged;

private:
	void SetScalar(FName Name, float Value);
	void SetVector(FName Name, const FVector4& Value);

	UPROPERTY() TObjectPtr<UMaterialParameterCollection> Collection;

	double CityTime = 11.0;
	double Real = 0.0;
	double ToggledAt = -100.0;
	float CityDelta = 0.f;
	float Alpha = 0.f;
	float Rain = 1.f;
	bool bRaining = true;
	int32 NextRipple = 0;
	int32 Freezes = 0;
	bool bFrozen = false;
};
