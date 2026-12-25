#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDEye.generated.h"

class UMaterialInstanceDynamic;
class USpotLightComponent;
class UStaticMeshComponent;

/**
 * The watching eye, and the rule it enforces: look straight at it and the city is held; lose sight of it
 * and the city runs again. The eye runs on real time, so it keeps blinking and tracking while all else waits.
 */
UCLASS()
class AEDEye : public AActor
{
	GENERATED_BODY()

public:
	AEDEye();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	static AEDEye* Get(const UObject* Context);

	FVector Centre() const;
	float Radius() const { return EyeRadius; }
	/** Keeps the city held even when the eye is out of view (the F key). */
	void ToggleLatch();
	bool IsLatched() const { return bLatched; }
	/** A pulse struck it. */
	void Flinch();

private:
	bool CanSee(const class APlayerCameraManager* Camera) const;
	void UpdateGaze(float DeltaTime, const class APlayerCameraManager* Camera);
	void Animate(float DeltaTime, const class APlayerCameraManager* Camera);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ball;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> LidUpper;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> LidLower;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Socket;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ring;
	UPROPERTY() TObjectPtr<USpotLightComponent> Beam;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Skin;

	float EyeRadius = 1300.f;
	float GazeHeld = 0.f;
	float LostFor = 0.f;
	float Blink = 0.f;
	float NextBlink = 4.f;
	float Dart = 0.f;
	float Pupil = 0.5f;
	float Squint = 0.f;
	FVector2D Saccade = FVector2D::ZeroVector;
	FRotator BallAim = FRotator::ZeroRotator;
	FVector BeamTarget = FVector::ZeroVector;
	bool bArmed = true;
	bool bLatched = false;
};
