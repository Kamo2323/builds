#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InputCoreTypes.h"
#include "EDTest.generated.h"

class AEDPlayer;

/**
 * Plays the build without a person, from the command line:
 *   -EDShots=<dir>   screenshots from fixed viewpoints, including before, during and after a freeze
 *   -EDBench=<file>  walks the busiest views, moving and held, and writes per-frame times
 *   -EDClip=<dir>    plays one uncut take for a screen capture and records its sound into <dir>
 *                    (-EDPeek=<seconds> also saves a picture that often, to rehearse without a window)
 *   -EDRoute         walks a route through every area, breaks glass, freezes and releases, respawns
 * It drives the same player functions and the same gaze rule a person does.
 */
UCLASS()
class AEDTest : public AActor
{
	GENERATED_BODY()

public:
	AEDTest();
	static bool IsRequested();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

private:
	struct FStep
	{
		FString Name;
		float Seconds = 1.f;
		TFunction<void(float Elapsed, float DeltaTime)> Run;
		TFunction<void()> Enter;
		TFunction<void()> Exit;
	};

	void Add(const FString& Name, float Seconds, TFunction<void()> Enter, TFunction<void(float, float)> Run = nullptr, TFunction<void()> Exit = nullptr);
	void Place(const FVector& DesignFeet);
	void LookAt(const FVector& DesignPoint);
	void LookAtEye();
	void Shot(const FString& Name);
	void Key(const FKey& Which, bool bDown); // a key event as if from the keyboard
	bool WalkTo(const FVector& DesignFeet, bool bRun, float DeltaTime);
	void Check(bool bOk, const FString& What);

	// The recorded take is played the way a person plays: a hand that moves the mouse and settles, and feet
	// that are either walking somewhere or not.
	struct FCue
	{
		float At = 0.f;
		TFunction<void()> Do;
	};
	void Beat(const FString& Name, float Seconds, TArray<FCue> Cues = {}, bool bUntilThere = false);
	void Glance(const FVector& DesignPoint, float Seconds = 0.f);
	void Go(const FVector& DesignFeet, bool bRun = false);
	void HandTick(float DeltaTime);
	void PlanShots();
	void PlanBench();
	void PlanRoute();
	void PlanClip();
	void Finish();

	UPROPERTY() TObjectPtr<AEDPlayer> Player;
	TArray<FStep> Steps;
	TArray<FString> Report;
	TArray<FString> Frames;
	FString ShotDir;
	FString BenchFile;
	FString ClipDir;
	FVector HandAim = FVector::ZeroVector; // what is being looked at, in design metres
	FVector WalkGoal = FVector::ZeroVector;
	FRotator HandFrom = FRotator::ZeroRotator;
	FRotator HandNow = FRotator::ZeroRotator; // the view before the hand's small drift is added
	float HandTime = 0.f;
	float HandSpan = 0.6f;
	float HandOver = 0.f;
	float HandTurn = 0.f; // yaw still being travelled, so a half turn does not change its mind
	float HandClock = 0.f;
	float PeekEvery = 0.f;
	int32 Peeks = 0;
	bool bWalking = false;
	bool bWalkRun = false;
	FString Section = TEXT("warmup");
	float StepTime = 0.f;
	float Warmup = 8.f;
	float StuckFor = 0.f;
	FVector LastSpot = FVector::ZeroVector;
	int32 Step = 0;
	int32 Failures = 0;
	int32 Stucks = 0;
	bool bEntered = false;
	bool bRecording = false;
	bool bDone = false;
};
