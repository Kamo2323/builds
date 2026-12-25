#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "EDPlayer.generated.h"

class UCameraComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * First-person body: walk, sprint, jump, crouch, mantle; gloves and a pulse gun in view; coat, legs and
 * boots when you look down. Input is read directly from the keys so there are no input assets.
 */
UCLASS()
class AEDPlayer : public ACharacter
{
	GENERATED_BODY()

public:
	AEDPlayer();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void Landed(const FHitResult& Hit) override;

	void Respawn();
	void ResetWorld();

	// The test driver plays through these, the same code paths as the keys.
	bool bScripted = false;
	void DriveMove(const FVector& Direction, bool bRun) { Wish = Direction; bWishSprint = bRun; }
	void DriveJump() { StartJump(); }
	void DriveCrouch(bool bDown) { bWishCrouch = bDown; }
	void DriveFire() { Fire(); }
	void DriveZoom(bool bIn) { bWishZoom = bIn; }
	// Turns the view the way the mouse does, so the hands sway with it.
	void DriveLook(const FRotator& Aim);
	// Where the eyes are, without the head bob, for aiming the scripted view.
	FVector SteadyEye() const;
	bool bFilm = false; // a recorded take: show the dot and the held note a player would see
	bool IsMantling() const { return MantleTime >= 0.f; }
	bool bShowHelp = true;
	bool bShowStats = false;
	float HelpFor = 16.f;

private:
	void ReadInput(float DeltaTime);
	void StartJump();
	bool TryMantle();
	void UpdateMantle(float DeltaTime);
	void UpdateView(float DeltaTime);
	void UpdateArms(float DeltaTime);
	void UpdateLegs(float DeltaTime);
	void Footstep(float Strength, bool bLanding);
	void Fire();
	UStaticMeshComponent* Piece(const TCHAR* Name, USceneComponent* Parent, bool bShadow);

	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<USceneComponent> Arms;
	UPROPERTY() TObjectPtr<USceneComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GloveR;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GloveL;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ForeR;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> ForeL;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Gun;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GunRing;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Coat;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Thighs;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Shins;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Boots;
	UPROPERTY() TObjectPtr<UPointLightComponent> MuzzleLight;
	UPROPERTY() TObjectPtr<UPointLightComponent> ViewFill;
	UPROPERTY() TObjectPtr<UPointLightComponent> MuzzleFlash;

	FVector Wish = FVector::ZeroVector;
	FVector2D Sway = FVector2D::ZeroVector;
	FVector2D LookDelta = FVector2D::ZeroVector;
	FVector2D ScriptLook = FVector2D::ZeroVector;
	FVector MantleFrom = FVector::ZeroVector;
	FVector MantleTo = FVector::ZeroVector;
	FTransform Spawn;
	float SpawnPitch = 0.f;
	float Sensitivity = 1.f;
	float Stride = 0.f;
	float Phase = 0.f;
	float Gait = 0.f;
	float Dip = 0.f;
	float DipSpeed = 0.f;
	float EyeHeight = 164.f;
	float Recoil = 0.f;
	float FlashScale = 1.f;
	float Cooldown = 0.f;
	float RingSpin = 0.f;
	float Lean = 0.f;
	float MantleTime = -1.f;
	double QuitArmedUntil = 0.0;
	bool bWishSprint = false;
	bool bWishCrouch = false;
	bool bWishZoom = false;
};
