#include "EDTest.h"
#include "EDCommon.h"
#include "EDEye.h"
#include "EDHUD.h"
#include "EDPlayer.h"
#include "EDThings.h"
#include "EDTime.h"
#include "EDWorld.h"
#include "EyesDown.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "AudioMixerBlueprintLibrary.h"
#include "Camera/PlayerCameraManager.h"
#include "DynamicRHI.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHI.h"
#include "RenderTimer.h"
#include "UnrealClient.h"

AEDTest::AEDTest()
{
	PrimaryActorTick.bCanEverTick = true;
}

bool AEDTest::IsRequested()
{
	FString Value;
	return FParse::Value(FCommandLine::Get(), TEXT("EDShots="), Value) || FParse::Value(FCommandLine::Get(), TEXT("EDBench="), Value)
		|| FParse::Value(FCommandLine::Get(), TEXT("EDClip="), Value) || FParse::Param(FCommandLine::Get(), TEXT("EDRoute"));
}

void AEDTest::Add(const FString& Name, float Seconds, TFunction<void()> Enter, TFunction<void(float, float)> Run, TFunction<void()> Exit)
{
	FStep S;
	S.Name = Name;
	S.Seconds = Seconds;
	S.Enter = MoveTemp(Enter);
	S.Run = MoveTemp(Run);
	S.Exit = MoveTemp(Exit);
	Steps.Add(MoveTemp(S));
}

void AEDTest::Place(const FVector& Feet)
{
	const FVector At = ED::P(Feet.X, Feet.Y, Feet.Z) + FVector(0, 0, 93);
	Player->GetCharacterMovement()->StopMovementImmediately();
	Player->SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
}

void AEDTest::LookAt(const FVector& DesignPoint)
{
	const FVector From = Player->GetActorLocation() + FVector(0, 0, 74);
	if (AController* C = Player->GetController())
	{
		C->SetControlRotation((ED::P(DesignPoint.X, DesignPoint.Y, DesignPoint.Z) - From).Rotation());
	}
}

void AEDTest::LookAtEye()
{
	LookAt(FVector(0, 90, 33));
}

void AEDTest::Glance(const FVector& DesignPoint, float Seconds)
{
	HandAim = DesignPoint;
	HandFrom = HandNow;
	const FRotator Want = (ED::P(HandAim.X, HandAim.Y, HandAim.Z) - Player->SteadyEye()).Rotation();
	HandTurn = float(FRotator::NormalizeAxis(Want.Yaw - HandFrom.Yaw));
	const float Far = FVector2D(HandTurn, FRotator::NormalizeAxis(Want.Pitch - HandFrom.Pitch)).Size();
	// Longer movements take longer, but not in proportion.
	HandSpan = Seconds > 0.f ? Seconds : 0.3f + 0.17f * FMath::Log2(1.f + Far / 10.f);
	HandTime = 0.f;
	// A big swing runs a little past the mark and comes back; how far differs from one to the next.
	HandOver = (Far > 22.f ? 0.035f : 0.012f) * (0.5f + 0.5f * FMath::Sin(HandClock * 7.3f));
}

void AEDTest::Go(const FVector& DesignFeet, bool bRun)
{
	WalkGoal = DesignFeet;
	bWalking = true;
	bWalkRun = bRun;
}

void AEDTest::HandTick(float DeltaTime)
{
	HandClock += DeltaTime;
	HandTime += DeltaTime;
	if (bWalking)
	{
		FVector Way = ED::P(WalkGoal.X, WalkGoal.Y, WalkGoal.Z) - Player->GetActorLocation();
		Way.Z = 0;
		if (Way.Size2D() < (bWalkRun ? 90.0 : 35.0))
		{
			bWalking = false;
			Player->DriveMove(FVector::ZeroVector, false);
		}
		else
		{
			Player->DriveMove(Way.GetSafeNormal(), bWalkRun);
		}
		StuckFor = FVector::Dist2D(Player->GetActorLocation(), LastSpot) < 40.0 * DeltaTime ? StuckFor + DeltaTime : 0.f;
		if (StuckFor > 0.8f)
		{
			const FVector D = ED::Design(Player->GetActorLocation());
			UE_LOG(LogEyes, Warning, TEXT("[clip] stuck at (%.2f, %.2f) going to (%.2f, %.2f)"), D.X, D.Y, WalkGoal.X, WalkGoal.Y);
			StuckFor = -100.f;
		}
	}
	LastSpot = Player->GetActorLocation();

	const FRotator Want = (ED::P(HandAim.X, HandAim.Y, HandAim.Z) - Player->SteadyEye()).Rotation();
	// Follow the target as the body moves, turning the same way round as when the movement began.
	HandTurn += float(FRotator::NormalizeAxis(Want.Yaw - HandFrom.Yaw - HandTurn));
	const float Rise = float(FRotator::NormalizeAxis(Want.Pitch - HandFrom.Pitch));
	auto Ease = [](float U) { U = FMath::Clamp(U, 0.f, 1.f); return U * U * U * (10.f + U * (-15.f + 6.f * U)); };
	const float U = HandTime / HandSpan;
	const float Past = FMath::Sin(FMath::Clamp((U - 0.65f) / 0.7f, 0.f, 1.f) * PI);
	HandNow.Yaw = HandFrom.Yaw + HandTurn * (Ease(U) + HandOver * Past);
	// Up and down starts a moment after side to side, so the path curves.
	HandNow.Pitch = FRotator::NormalizeAxis(HandFrom.Pitch) + Rise * (Ease(U * 1.08f - 0.06f) + HandOver * 0.7f * Past);
	HandNow.Roll = 0.f;
	FRotator Aim = HandNow;
	Aim.Yaw += FMath::PerlinNoise1D(HandClock * 0.55f) * 0.55f;
	Aim.Pitch += FMath::PerlinNoise1D(HandClock * 0.7f + 31.f) * 0.3f;
	Player->DriveLook(Aim);

	if (PeekEvery > 0.f && HandClock >= Peeks * PeekEvery)
	{
		Shot(FString::Printf(TEXT("peek_%03d"), Peeks));
		++Peeks;
	}
}

// One stretch of the take: things to do at set moments, while the hand and feet carry on.
void AEDTest::Beat(const FString& Name, float Seconds, TArray<FCue> Cues, bool bUntilThere)
{
	TSharedRef<int32> Next = MakeShared<int32>(0);
	Add(Name, Seconds, [this, Name]()
	{
		const FVector D = ED::Design(Player->GetActorLocation());
		const FRotator R = Player->GetControlRotation();
		UE_LOG(LogEyes, Display, TEXT("[clip] %.1f %s at (%.2f, %.2f) yaw %.0f pitch %.0f"), HandClock, *Name, D.X, D.Y, R.Yaw, FRotator::NormalizeAxis(R.Pitch));
		StuckFor = 0.f;
	}, [this, Cues = MoveTemp(Cues), Next, Seconds, bUntilThere](float T, float DeltaTime)
	{
		while (Cues.IsValidIndex(*Next) && T >= Cues[*Next].At)
		{
			Cues[(*Next)++].Do();
		}
		HandTick(DeltaTime);
		if (bUntilThere && !bWalking && *Next >= Cues.Num())
		{
			StepTime = Seconds;
		}
	});
}

void AEDTest::Shot(const FString& Name)
{
	const FString Path = (ShotDir.IsEmpty() ? ClipDir : ShotDir) / (Name + TEXT(".png"));
	FScreenshotRequest::RequestScreenshot(Path, false, false);
	UE_LOG(LogEyes, Display, TEXT("Screenshot %s"), *Path);
}

void AEDTest::Key(const FKey& Which, bool bDown)
{
	if (APlayerController* PC = Cast<APlayerController>(Player->GetController()))
	{
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(Which, bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
	}
}

void AEDTest::Check(bool bOk, const FString& What)
{
	Failures += bOk ? 0 : 1;
	const FString Line = FString::Printf(TEXT("%s  %s"), bOk ? TEXT("PASS") : TEXT("FAIL"), *What);
	Report.Add(Line);
	UE_LOG(LogEyes, Display, TEXT("[test] %s"), *Line);
}

bool AEDTest::WalkTo(const FVector& Target, bool bRun, float DeltaTime)
{
	const FVector Here = Player->GetActorLocation();
	FVector Goal = ED::P(Target.X, Target.Y, Target.Z) + FVector(0, 0, 90);
	FVector Way = Goal - Here;
	const float Flat = float(Way.Size2D());
	if (Flat < 45.f && FMath::Abs(Way.Z) < 120.f)
	{
		Player->DriveMove(FVector::ZeroVector, false);
		StuckFor = 0.f;
		return true;
	}
	Way.Z = 0;
	Way.Normalize();
	Player->DriveMove(Way, bRun);
	if (AController* C = Player->GetController())
	{
		const FRotator Now = C->GetControlRotation();
		const FRotator Want(-6.f, Way.Rotation().Yaw, 0.f);
		C->SetControlRotation(FMath::RInterpTo(Now, Want, DeltaTime, 6.f));
	}
	StuckFor = FVector::Dist(Here, LastSpot) < 40.f * DeltaTime ? StuckFor + DeltaTime : 0.f;
	LastSpot = Here;
	return false;
}

void AEDTest::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("EDShots="), ShotDir);
	FParse::Value(FCommandLine::Get(), TEXT("EDBench="), BenchFile);
	FParse::Value(FCommandLine::Get(), TEXT("EDClip="), ClipDir);
}

void AEDTest::Finish()
{
	if (bDone)
	{
		return;
	}
	bDone = true;
	const FString Dir = !ShotDir.IsEmpty() ? ShotDir : FPaths::ProjectSavedDir();
	if (!BenchFile.IsEmpty())
	{
		Frames.Insert(TEXT("section,frame_ms,game_ms,render_ms,gpu_ms"), 0);
		FFileHelper::SaveStringArrayToFile(Frames, *BenchFile);
		UE_LOG(LogEyes, Display, TEXT("Wrote %d frames to %s"), Frames.Num() - 1, *BenchFile);
	}
	else if (!ClipDir.IsEmpty() && !Frames.IsEmpty())
	{
		Frames.Insert(TEXT("section,frame_ms,game_ms,render_ms,gpu_ms"), 0);
		FFileHelper::SaveStringArrayToFile(Frames, *(ClipDir / TEXT("frames.csv")));
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("EDRoute")))
	{
		Report.Add(FString::Printf(TEXT("RESULT failures=%d stuck=%d"), Failures, Stucks));
		FFileHelper::SaveStringArrayToFile(Report, *(FPaths::ProjectSavedDir() / TEXT("route_report.txt")));
		UE_LOG(LogEyes, Display, TEXT("[test] RESULT failures=%d stuck=%d"), Failures, Stucks);
	}
	UKismetSystemLibrary::QuitGame(this, UGameplayStatics::GetPlayerController(this, 0), EQuitPreference::Quit, false);
}

void AEDTest::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (bDone)
	{
		return;
	}
	if (!Player)
	{
		Player = Cast<AEDPlayer>(UGameplayStatics::GetPlayerPawn(this, 0));
		if (Player)
		{
			Player->bScripted = true;
			if (!ClipDir.IsEmpty()) { PlanClip(); }
			else if (!ShotDir.IsEmpty()) { PlanShots(); }
			else if (!BenchFile.IsEmpty()) { PlanBench(); }
			else { PlanRoute(); }
		}
		return;
	}
#if WITH_EDITOR
	// Run from the editor build, shaders and meshes still compile in the background. Wait for them.
	if (FAssetCompilingManager::Get().GetNumRemainingAssets() > 0) { return; }
#endif
	if (Warmup > 0.f)
	{
		Warmup -= DeltaTime;
		return;
	}
	if (!Steps.IsValidIndex(Step))
	{
		Finish();
		return;
	}
	FStep& S = Steps[Step];
	if (!bEntered)
	{
		bEntered = true;
		StepTime = 0.f;
		StuckFor = 0.f;
		if (S.Enter) { S.Enter(); }
	}
	StepTime += DeltaTime;
	if (S.Run) { S.Run(StepTime, DeltaTime); }
	if (bRecording)
	{
		Frames.Add(FString::Printf(TEXT("%s,%.3f,%.3f,%.3f,%.3f"), *Section, FApp::GetDeltaTime() * 1000.0,
			FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
			FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles())));
	}
	if (StepTime >= S.Seconds)
	{
		if (S.Exit) { S.Exit(); }
		bEntered = false;
		++Step;
	}
}

// ------------------------------------------------------------------ screenshots
void AEDTest::PlanShots()
{
	FString Only; // -EDOnly=<part of a name> takes just the matching views; "freeze" takes the freeze sequence.
	FParse::Value(FCommandLine::Get(), TEXT("EDOnly="), Only);
	auto View = [this, Only](const FString& Name, FVector Feet, FVector Target, bool bZoom = false, float Settle = 3.f)
	{
		if (!Only.IsEmpty() && !Name.Contains(Only)) { return; }
		Add(Name, Settle, [this, Feet, Target, bZoom]()
		{
			Place(Feet);
			Player->DriveZoom(bZoom);
			LookAt(Target);
		}, [this, Feet, Target](float T, float)
		{
			if (T < 0.6f) { LookAt(Target); }
		}, nullptr);
		if (FParse::Param(FCommandLine::Get(), TEXT("EDProfile"))) // GPU cost of each pass for this view, into the log
		{
			Add(Name + TEXT("_profile"), 1.0f, [this, Name]()
			{
				UE_LOG(LogEyes, Display, TEXT("[profile] %s"), *Name);
				AEDWorld::Command(GetWorld(), TEXT("ProfileGPU"));
			});
		}
		Add(Name + TEXT("_save"), 0.5f, [this, Name]() { Shot(Name); });
	};
	View(TEXT("01_spawn"), FVector(0, 1, 0), FVector(0, 20, 4.2), false, 6.f);
	View(TEXT("02_film_low"), FVector(0.6, 4, -0.25), FVector(0, 30, 5.5));
	View(TEXT("03_back"), FVector(0, 20, 0), FVector(0, -10, 6));
	View(TEXT("04_face"), FVector(-1.25, 15.45, 0), FVector(-2.3, 16.55, 1.42), true);
	View(TEXT("05_wall"), FVector(-4.2, 6.4, 0), FVector(-7.4, 10.5, 1.9));
	View(TEXT("06_canopy"), FVector(5.6, 9.6, 0), FVector(1, 17, 1.6));
	View(TEXT("07_looking_down"), FVector(0.4, 12, 0), FVector(0.4, 12.6, 0));
	View(TEXT("08_alley"), FVector(-6.6, 26.6, 0), FVector(-20, 27.4, 3));
	View(TEXT("09_shop"), FVector(-15.9, 29.6, 0.16), FVector(-12.6, 33, 1.3));
	View(TEXT("10_fire_escape"), FVector(-19, 29.4, 0), FVector(-24.4, 34, 4.5));
	View(TEXT("11_roof"), FVector(-16.4, 36.5, 10.1), FVector(0, 80, 24));
	View(TEXT("12_metro_stairs"), FVector(6.2, 32.6, 0), FVector(14, 33, -2));
	View(TEXT("13_platform"), FVector(17.8, 27, -4.4), FVector(23, 42, -3.2));
	View(TEXT("14_eye_close"), FVector(0, 30, 0), FVector(0, 90, 33), true);
	View(TEXT("15_flood"), FVector(0.2, 9, 0), FVector(0.1, 13.2, 0));
	View(TEXT("17_mask"), FVector(-1.6, 15.9, 0), FVector(-2.3, 16.55, 1.60), true);
	if (Only.IsEmpty() || FString(TEXT("16_crouch_down")).Contains(Only))
	{
		Add(TEXT("16_crouch_down"), 2.5f, [this]() { Place(FVector(0.4, 11, 0)); Player->DriveZoom(false); Player->DriveCrouch(true); LookAt(FVector(0.4, 11.25, 0)); });
		Add(TEXT("16_crouch_down_save"), 0.5f, [this]() { Shot(TEXT("16_crouch_down")); });
		Add(TEXT("16_stand"), 0.8f, [this]() { Player->DriveCrouch(false); });
	}
	if (Only.IsEmpty() || FString(TEXT("18_pulse_face")).Contains(Only))
	{
		// Point-blank fire into a face: the flashes have to leave the face readable.
		Add(TEXT("18_pulse_face"), 2.5f, [this]() { Place(FVector(-1.6, 15.9, 0)); Player->DriveZoom(true); LookAt(FVector(-2.3, 16.55, 1.60)); });
		Add(TEXT("18_fire1"), 0.32f, [this]() { Player->DriveFire(); });
		Add(TEXT("18_fire2"), 0.32f, [this]() { Player->DriveFire(); });
		Add(TEXT("18_fire3"), 0.05f, [this]() { Player->DriveFire(); });
		Add(TEXT("18_pulse_face_save"), 0.6f, [this]() { Shot(TEXT("18_pulse_face")); });
		Add(TEXT("18_done"), 1.f, [this]() { Player->DriveZoom(false); });
	}
	if (Only == TEXT("19_hud"))
	{
		// On-screen text is left out of every other picture. This one hands control back to show it, and
		// presses F2 and G the way a player would.
		Add(TEXT("19_hud"), 3.f, [this]() { Place(FVector(0, 1, 0)); LookAt(FVector(0, 20, 4.2)); Player->bScripted = false; });
		Add(TEXT("19_f2"), 0.2f, [this]() { Key(EKeys::F2, true); });
		Add(TEXT("19_f2_up"), 1.5f, [this]() { Key(EKeys::F2, false); });
		Add(TEXT("19_on_save"), 0.5f, [this]() { Shot(TEXT("19_hud_rain_on")); });
		Add(TEXT("19_g"), 0.2f, [this]() { Key(EKeys::G, true); });
		Add(TEXT("19_g_up"), 0.7f, [this]() { Key(EKeys::G, false); });
		Add(TEXT("19_off_save"), 0.6f, [this]() { Shot(TEXT("19_hud_rain_off")); });
		return;
	}
	if (!Only.IsEmpty() && Only != TEXT("freeze")) { return; }

	// The same view before, during and after a freeze. The freeze itself comes from the gaze rule.
	const FVector Stand(0.4, 13.5, 0), Target(-1.2, 24, 5.0);
	// The eye holds the city while it is on screen, so look away first to get a moving "before" frame.
	Add(TEXT("before_release"), 2.f, [this, Stand]() { Player->DriveZoom(false); Place(Stand); LookAt(FVector(0.4, -20, 2)); });
	Add(TEXT("before_setup"), 3.f, [this, Target]() { LookAt(Target); });
	Add(TEXT("before_save"), 0.6f, [this]() { Shot(TEXT("20_freeze_before")); });
	Add(TEXT("stare"), 2.2f, [this]() { LookAtEye(); }, [this](float, float) { LookAtEye(); });
	Add(TEXT("eye_held"), 0.6f, [this]() { Shot(TEXT("21_eye_holding")); });
	Add(TEXT("during_setup"), 1.6f, [this, Target]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } LookAt(Target); });
	Add(TEXT("during_save"), 0.6f, [this]() { Shot(TEXT("22_freeze_during")); });
	Add(TEXT("close_rain"), 2.f, [this]() { Player->DriveZoom(true); LookAt(FVector(-2.3, 16.55, 1.4)); });
	Add(TEXT("close_save"), 0.6f, [this]() { Shot(TEXT("23_freeze_close")); });
	// Glass broken while the city is held hangs in the air.
	Add(TEXT("glass_setup"), 1.5f, [this]() { Player->DriveZoom(false); Place(FVector(-4.4, 15.6, 0)); LookAt(FVector(-6.2, 15.6, 1.25)); });
	Add(TEXT("glass_fire"), 1.4f, [this]() { Player->DriveFire(); });
	Add(TEXT("glass_save"), 0.6f, [this]() { Shot(TEXT("25_glass_held")); });

	// Unlatching is not enough while the eye is on screen, so turn away to let the city go and then come back.
	Add(TEXT("release"), 2.0f, [this, Stand]() { Player->DriveZoom(false); Place(Stand); LookAt(FVector(0.4, -20, 2)); if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } });
	Add(TEXT("after_setup"), 2.5f, [this, Target]() { LookAt(Target); });
	Add(TEXT("after_save"), 0.8f, [this]() { Shot(TEXT("24_freeze_after")); });
	Add(TEXT("tail"), 1.5f, nullptr);
}

// ------------------------------------------------------------------ gameplay clip
// One uncut take, played as a person would: look about, find the eye in the flood water, walk up to a face,
// break a screen, visit the shop, then hold the city and see who has turned round. It never goes upstairs.
// The game records its own sound, and a white flash marks the start so the capture can be lined up with it.
void AEDTest::PlanClip()
{
	// Keep the sound on even if the window is not in front while it is captured.
	FApp::SetUnfocusedVolumeMultiplier(1.f);
	FParse::Value(FCommandLine::Get(), TEXT("EDPeek="), PeekEvery);

	const FVector Eye(0, 90, 33), Water(0.1, 13.2, 0), Face(-2.19, 16.42, 1.62), Crates(-2.25, 6.55, 0.75), Screen(-6.55, 14.5, 3.5), Lone(2.05, 17.9, 1.62);
	auto Look = [this](float At, FVector Point, float Seconds = 0.f) { return FCue{At, [this, Point, Seconds]() { Glance(Point, Seconds); }}; };
	auto Walk = [this](float At, FVector Feet, bool bRun = false) { return FCue{At, [this, Feet, bRun]() { Go(Feet, bRun); }}; };
	auto Zoom = [this](float At, bool bIn) { return FCue{At, [this, bIn]() { Player->DriveZoom(bIn); }}; };
	auto Crouching = [this](float At, bool bDown) { return FCue{At, [this, bDown]() { Player->DriveCrouch(bDown); }}; };
	auto Jumping = [this](float At) { return FCue{At, [this]() { Player->DriveJump(); }}; };
	auto Pulse = [this](float At) { return FCue{At, [this]() { Player->DriveFire(); }}; };
	auto Keep = [this](float At) { return FCue{At, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } }}; };

	Add(TEXT("clip_settle"), 3.f, [this]()
	{
		Player->Respawn();
		Place(FVector(0.0, 1, 0));
		LookAt(FVector(0.3, 20, 2.6));
		Player->bFilm = true;
		Player->bShowHelp = false;
	});
	Add(TEXT("clip_start"), 0.1f, [this]()
	{
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			if (AEDHUD* Hud = PC->GetHUD<AEDHUD>()) { Hud->FlashFrames = 3; }
		}
		UAudioMixerBlueprintLibrary::StartRecordingOutput(this, 120.f);
		HandNow = Player->GetControlRotation();
		HandAim = FVector(0.3, 20, 2.6);
		HandFrom = HandNow;
		HandTime = 10.f;
		LastSpot = Player->GetActorLocation();
		bRecording = true;
		Section = TEXT("take");
		UE_LOG(LogEyes, Display, TEXT("[clip] recording"));
	});

	// Getting bearings.
	Beat(TEXT("wake"), 1.0f);
	Beat(TEXT("left"), 1.3f, {Look(0.f, FVector(-4.6, 9.0, 1.9))});
	Beat(TEXT("right"), 1.5f, {Look(0.f, FVector(5.5, 10.5, 2.6))});
	Beat(TEXT("up the street"), 1.2f, {Look(0.f, FVector(0.5, 40, 9.0))});

	// Up the street toward something lying in the water.
	Beat(TEXT("to the water"), 8.f, {Walk(0.f, FVector(0.1, 10.75, 0)), Look(0.f, FVector(-0.8, 30, 3.5)),
		Look(0.5f, Crates, 0.55f), Pulse(1.2f), Look(2.4f, FVector(3.6, 14.5, 1.5)), Look(3.1f, FVector(0.1, 14.3, 0))}, true);
	Beat(TEXT("notice"), 0.9f);
	Beat(TEXT("crouch"), 1.0f, {Crouching(0.f, true), Look(0.05f, Water, 0.55f)});
	Beat(TEXT("zoom on the reflection"), 4.6f, {Zoom(0.f, true), Look(0.25f, Water, 0.4f), Look(1.8f, FVector(0.45, 13.45, 0), 0.5f),
		Look(3.1f, FVector(-0.1, 13.1, 0), 0.7f)});
	Beat(TEXT("unzoom"), 0.6f, {Zoom(0.f, false)});
	Beat(TEXT("stand"), 0.7f, {Crouching(0.f, false), Look(0.15f, FVector(-1.6, 18, 1.1))});

	// Over to the one standing alone. It lifts its head as you come close.
	Beat(TEXT("to the face"), 6.f, {Walk(0.f, FVector(-2.41, 15.75, 0)), Look(0.1f, Face, 0.9f)}, true);
	Beat(TEXT("size it up"), 0.8f, {Look(0.2f, Face, 0.35f)});
	Beat(TEXT("zoom on the face"), 3.8f, {Zoom(0.f, true), Look(0.15f, Face, 0.45f), Look(1.7f, Face + FVector(-0.03, 0, 0.05), 0.35f),
		Look(2.9f, Face + FVector(0.05, 0, -0.05), 0.55f)});
	Beat(TEXT("unzoom"), 0.5f, {Zoom(0.f, false)});
	Beat(TEXT("check the neighbour"), 1.0f, {Look(0.1f, FVector(-3.55, 16.8, 1.5))});

	// A pulse into the screen on the wall, which flickers.
	Beat(TEXT("at the screen"), 0.9f, {Look(0.f, Screen, 0.7f)});
	Beat(TEXT("fire"), 1.5f, {Pulse(0.f)});

	// Off the street, along the alley, into the shop. The fire escape past it is left alone.
	Beat(TEXT("back to the middle"), 4.f, {Walk(0.f, FVector(-1.0, 16.0, 0)), Look(0.f, FVector(0.5, 40, 6.0), 0.8f)}, true);
	Beat(TEXT("run up the street"), 8.f, {Walk(0.f, FVector(-1.15, 26.7, 0), true), Look(0.f, FVector(0.2, 42, 7.0)),
		Look(1.1f, FVector(-7, 27.5, 2.4))}, true);
	Beat(TEXT("alley"), 8.f, {Walk(0.f, FVector(-10.5, 26.9, 0)), Look(0.f, FVector(-20, 27.4, 3.0)),
		Look(1.3f, FVector(-12, 30.5, 5.0)), Look(2.4f, FVector(-20, 27.4, 1.8))}, true);
	Beat(TEXT("to the door"), 5.f, {Walk(0.f, FVector(-15.9, 27.4, 0)), Look(0.5f, FVector(-16, 32, 1.6))}, true);
	Beat(TEXT("into the shop"), 5.f, {Walk(0.f, FVector(-15.7, 30.3, 0.16)), Look(0.f, FVector(-14.0, 33, 1.5))}, true);
	Beat(TEXT("shelves"), 1.4f, {Look(0.f, FVector(-12.6, 33.0, 1.3), 0.9f)});
	Beat(TEXT("zoom on a shelf"), 2.2f, {Zoom(0.f, true), Look(0.25f, FVector(-12.6, 32.6, 1.45), 0.45f), Look(1.3f, FVector(-12.7, 33.5, 1.4), 0.7f)});
	Beat(TEXT("unzoom"), 0.4f, {Zoom(0.f, false)});
	Beat(TEXT("leave the shop"), 5.f, {Walk(0.f, FVector(-15.9, 27.3, 0)), Look(0.f, FVector(-13.0, 25.0, 1.5))}, true);
	Beat(TEXT("back along the alley"), 8.f, {Walk(0.f, FVector(-6.0, 27.0, 0)), Look(0.f, FVector(2, 27.2, 2.4)),
		Look(1.6f, FVector(2, 28.5, 4.0)), Look(2.6f, FVector(4, 26.5, 2.0))}, true);
	Beat(TEXT("into the street"), 6.f, {Walk(0.f, FVector(-0.7, 25.6, 0)), Look(0.f, FVector(3.0, 31, 2.2)),
		Look(1.0f, FVector(0.2, 70, 10))}, true);

	// Look up. The city stops.
	Beat(TEXT("breath"), 1.0f, {Look(0.2f, FVector(0.0, 70, 12.5))});
	Beat(TEXT("look up"), 2.5f, {Look(0.f, Eye, 1.15f)});
	Beat(TEXT("keep it held"), 0.7f, {Keep(0.f)});
	Beat(TEXT("zoom on the eye"), 2.7f, {Zoom(0.f, true), Look(0.2f, Eye, 0.4f), Look(1.5f, FVector(0.8, 90, 32), 0.7f)});
	Beat(TEXT("unzoom"), 0.7f, {Zoom(0.f, false)});

	// Walk about among the held rain.
	Beat(TEXT("look about"), 1.3f, {Look(0.f, FVector(4.5, 33, 4.0))});
	Beat(TEXT("look about more"), 1.4f, {Look(0.f, FVector(-4.0, 31, 6.0))});
	Beat(TEXT("among the drops"), 2.0f, {Walk(0.f, FVector(-1.1, 27.4, 0)), Look(0.f, FVector(-1.6, 42, 3.0)), Jumping(0.55f)});

	// Turn round: every head behind has turned to you.
	Beat(TEXT("turn round"), 1.9f, {Look(0.1f, FVector(2.6, 21.0, 1.4), 1.15f)});
	// Back down the street to the other one standing alone. It is still looking where you were: look away,
	// look back, and it has turned to you.
	Beat(TEXT("to it"), 9.f, {Walk(0.f, FVector(0.75, 17.35, 0)), Look(0.f, FVector(1.4, 20, 1.5), 0.9f),
		Look(1.3f, FVector(-3.5, 22.5, 1.6), 0.8f), Look(2.7f, Lone, 0.85f)}, true);
	Beat(TEXT("meet it"), 0.7f, {Look(0.f, Lone, 0.35f)});
	Beat(TEXT("look away"), 0.9f, {Look(0.f, FVector(-3.6, 21.0, 1.6), 0.5f)});
	Beat(TEXT("look back"), 0.8f, {Look(0.f, Lone, 0.5f)});
	Beat(TEXT("zoom on it"), 3.6f, {Zoom(0.f, true), Look(0.15f, Lone, 0.45f), Look(1.6f, Lone + FVector(0.03, 0, 0.04), 0.4f),
		Look(2.6f, FVector(3.58, 19.71, 1.6), 0.8f)});
	Beat(TEXT("unzoom"), 0.7f, {Zoom(0.f, false)});

	// Let it go. Everything that was hanging falls at once.
	Beat(TEXT("down the street"), 1.4f, {Look(0.f, FVector(0.4, 11, 2.0), 1.0f)});
	Beat(TEXT("let go"), 3.2f, {Keep(0.3f), Look(1.6f, FVector(-1.2, 9, 2.6), 1.2f)});
	Beat(TEXT("last look"), 3.0f, {Look(0.f, FVector(0.0, 60, 10.0), 1.4f)});

	Add(TEXT("clip_stop"), 1.5f, [this]()
	{
		bRecording = false;
		UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, TEXT("sound"), ClipDir);
		UE_LOG(LogEyes, Display, TEXT("[clip] stopped"));
	});
}

// ------------------------------------------------------------------ benchmark
void AEDTest::PlanBench()
{
	auto Leg = [this](const FString& Name, FVector From, FVector To, float Seconds, bool bAtEye)
	{
		Add(Name, Seconds, [this, Name, From, To, bAtEye]()
		{
			Section = Name;
			bRecording = true;
			Place(From);
			bAtEye ? LookAtEye() : LookAt(To + FVector(0, 6, 2.5));
		}, [this, To, bAtEye](float, float DeltaTime)
		{
			WalkTo(To, false, DeltaTime);
			if (bAtEye) { LookAtEye(); }
		}, [this]() { Player->DriveMove(FVector::ZeroVector, false); });
	};
	Leg(TEXT("street_moving"), FVector(0, 1, 0), FVector(0, 22, 0), 9.f, false);
	Leg(TEXT("crowd_close"), FVector(-2.6, 8, 0), FVector(-2.6, 22, 0), 7.f, false);
	Leg(TEXT("eye_moving"), FVector(0.8, 22, 0), FVector(0.8, 40, 0), 7.f, true);
	Add(TEXT("frozen_stare"), 4.f, [this]() { Section = TEXT("frozen_eye"); LookAtEye(); }, [this](float, float) { LookAtEye(); });
	Add(TEXT("frozen_latch"), 0.2f, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } });
	Leg(TEXT("frozen_moving"), FVector(0.8, 22, 0), FVector(0.8, 8, 0), 7.f, false);
	Leg(TEXT("frozen_crowd"), FVector(-2.6, 8, 0), FVector(-2.6, 22, 0), 7.f, false);
	Add(TEXT("thaw"), 3.f, [this]() { Section = TEXT("release"); Place(FVector(0, 20, 0)); LookAt(FVector(0, -10, 2)); if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } });
	Leg(TEXT("alley"), FVector(-7, 27, 0), FVector(-21, 27, 0), 7.f, false);
	Add(TEXT("roof"), 5.f, [this]() { Section = TEXT("roof"); Place(FVector(-10, 33, 10.1)); LookAtEye(); }, [this](float T, float) { LookAt(FVector(-30 + T * 14, 80, 20)); });
	Add(TEXT("metro"), 5.f, [this]() { Section = TEXT("metro"); Place(FVector(17.8, 24, -4.4)); }, [this](float T, float) { LookAt(FVector(22, 34 + T * 2, -3)); });
	Add(TEXT("done"), 0.5f, [this]() { bRecording = false; });
}

// ------------------------------------------------------------------ route test
void AEDTest::PlanRoute()
{
	auto Walk = [this](const FString& Name, FVector Target, float Limit = 25.f, bool bRun = false)
	{
		TSharedRef<bool> Arrived = MakeShared<bool>(false);
		Add(Name, Limit, [this]() { LastSpot = Player->GetActorLocation(); },
			[this, Name, Target, bRun, Arrived, Limit](float T, float DeltaTime)
		{
			if (*Arrived) { return; }
			if (WalkTo(Target, bRun, DeltaTime))
			{
				*Arrived = true;
				StepTime = Limit;
				Check(true, FString::Printf(TEXT("walked to %s in %.1f s"), *Name, T));
				return;
			}
			if (StuckFor > 1.2f)
			{
				// Try what a person would: hop or climb.
				Player->DriveJump();
				StuckFor = 0.6f;
			}
		}, [this, Name, Target, Arrived]()
		{
			Player->DriveMove(FVector::ZeroVector, false);
			if (!*Arrived)
			{
				++Stucks;
				const FVector D = ED::Design(Player->GetActorLocation());
				Check(false, FString::Printf(TEXT("could not reach %s; stopped at (%.1f, %.1f, %.1f)"), *Name, D.X, D.Y, D.Z));
				Place(Target);
			}
		});
	};
	auto Expect = [this](const FString& What, TFunction<bool()> Test)
	{
		Add(What, 0.2f, [this, What, Test]() { Check(Test(), What); });
	};
	auto Frozen = [this]() { const UEDTimeSubsystem* C = UEDTimeSubsystem::Get(this); return C && C->IsFrozen(); };

	Add(TEXT("start"), 1.f, [this]() { Player->Respawn(); });
	Walk(TEXT("street, past the stall"), FVector(0, 12, 0));
	Walk(TEXT("alley mouth"), FVector(-6.2, 27, 0));
	Walk(TEXT("shop door"), FVector(-16, 27.4, 0));
	Walk(TEXT("shop interior"), FVector(-15.6, 31.5, 0.16));
	Walk(TEXT("back out of the shop"), FVector(-16, 27.2, 0));
	Walk(TEXT("foot of the fire escape"), FVector(-24.75, 29.4, 0));
	Walk(TEXT("first landing"), FVector(-24.75, 35.2, 3.36));
	Walk(TEXT("turn on first landing"), FVector(-23.45, 35.2, 3.36));
	Walk(TEXT("second landing"), FVector(-23.45, 29.3, 6.72));
	Walk(TEXT("turn on second landing"), FVector(-24.75, 29.3, 6.72));
	Walk(TEXT("top landing"), FVector(-24.75, 35.2, 10.08));
	Walk(TEXT("catwalk"), FVector(-18.2, 35.2, 10.08));
	Walk(TEXT("roof"), FVector(-12.5, 35.2, 10.1));
	Walk(TEXT("roof edge"), FVector(-8.4, 34, 10.1));
	Walk(TEXT("back along the catwalk"), FVector(-22, 35.2, 10.08));
	Walk(TEXT("top of the fire escape"), FVector(-24.75, 35.2, 10.08));
	Walk(TEXT("down to second landing"), FVector(-24.75, 29.3, 6.72));
	Walk(TEXT("turn on the way down"), FVector(-23.45, 29.3, 6.72));
	Walk(TEXT("down to first landing"), FVector(-23.45, 35.2, 3.36));
	Walk(TEXT("lower turn on the way down"), FVector(-24.75, 35.2, 3.36));
	Walk(TEXT("bottom of the fire escape"), FVector(-24.75, 29.4, 0), 30.f);
	Walk(TEXT("alley again"), FVector(-10, 26.6, 0));
	Walk(TEXT("street from the alley"), FVector(-2, 27, 0));
	Walk(TEXT("metro entrance"), FVector(6.6, 33, 0));
	Walk(TEXT("platform"), FVector(17.6, 33, -4.4), 30.f);
	Walk(TEXT("along the platform"), FVector(19.5, 46, -4.4));
	Walk(TEXT("platform south"), FVector(19.5, 24, -4.4));
	Walk(TEXT("back to the stairs"), FVector(17.2, 33, -4.4));
	Walk(TEXT("street from the metro"), FVector(5, 33, 0), 30.f);
	Walk(TEXT("far end of the street"), FVector(0, 76, 0), 40.f, true);
	Walk(TEXT("return run"), FVector(0, 14, 0), 40.f, true);

	// Ten freeze and release cycles through the gaze rule itself.
	for (int32 I = 0; I < 10; ++I)
	{
		Add(FString::Printf(TEXT("stare %d"), I), 1.4f, nullptr, [this](float, float) { LookAtEye(); });
		Expect(FString::Printf(TEXT("cycle %d: looking at the eye holds the city"), I + 1), Frozen);
		Add(FString::Printf(TEXT("away %d"), I), 1.4f, [this]() { LookAt(FVector(0, -20, 1)); });
		Expect(FString::Printf(TEXT("cycle %d: looking away releases it"), I + 1), [Frozen]() { return !Frozen(); });
	}
	// Edge of the gaze: jitter around the boundary must not chatter.
	TSharedRef<int32> Before = MakeShared<int32>(0);
	Add(TEXT("jitter"), 6.f, [this, Before]() { *Before = UEDTimeSubsystem::Get(this)->FreezeCount(); }, [this](float T, float)
	{
		LookAt(FVector(FMath::Sin(T * 23.f) * 9.0 + 9.0, 90, 33 + FMath::Cos(T * 31.f) * 6.0));
	});
	Expect(TEXT("shaking around the gaze edge does not chatter (at most one freeze)"), [this, Before]() { return UEDTimeSubsystem::Get(this)->FreezeCount() - *Before <= 1; });

	// Movement, jump, crouch and a pulse while held.
	TSharedRef<FVector> Mark = MakeShared<FVector>(FVector::ZeroVector);
	Add(TEXT("hold"), 1.6f, nullptr, [this](float, float) { LookAtEye(); });
	Add(TEXT("latch"), 0.2f, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } });
	Walk(TEXT("walking while the city is held"), FVector(0, 9, 0));
	Expect(TEXT("still held after walking and turning away (kept with F)"), Frozen);
	Add(TEXT("jump"), 0.45f, [this, Mark]() { *Mark = Player->GetActorLocation(); Player->DriveJump(); });
	Expect(TEXT("jump leaves the ground while held"), [this, Mark]() { return Player->GetActorLocation().Z > Mark->Z + 30.0; });
	Add(TEXT("land"), 1.f, nullptr);
	Add(TEXT("crouch"), 0.8f, [this]() { Player->DriveCrouch(true); });
	// bIsCrouched is a one-bit field, so compare it to get a real bool.
	Expect(TEXT("crouch"), [this]() { return Player->bIsCrouched != 0; });
	Add(TEXT("uncrouch"), 0.8f, [this]() { Player->DriveCrouch(false); });
	Expect(TEXT("stand up again"), [this]() { return !Player->bIsCrouched; });
	Add(TEXT("unlatch"), 1.5f, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } LookAt(FVector(0, -20, 1)); });
	Expect(TEXT("released after unlatching and looking away"), [Frozen]() { return !Frozen(); });

	// A screen broken while the city is held: the pieces part, hang, and fall on release.
	TSharedRef<FVector> Hung = MakeShared<FVector>(FVector::ZeroVector);
	auto Pieces = [this]()
	{
		for (TActorIterator<AEDGlass> It(GetWorld()); It; ++It) { if (It->IsBroken()) { return It->ShardCentre(); } }
		return FVector::ZeroVector;
	};
	Add(TEXT("hold for glass"), 1.6f, nullptr, [this](float, float) { LookAtEye(); });
	Add(TEXT("latch for glass"), 0.2f, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } });
	Add(TEXT("to held glass"), 1.f, [this]() { Place(FVector(-4.6, 15.6, 0)); LookAt(FVector(-6.2, 15.6, 1.25)); });
	Add(TEXT("shoot held glass"), 1.2f, [this]() { LookAt(FVector(-6.2, 15.6, 1.25)); Player->DriveFire(); });
	Add(TEXT("watch the pieces"), 0.8f, [Hung, Pieces]() { *Hung = Pieces(); });
	Expect(TEXT("glass broken while held hangs in the air"), [Hung, Pieces, Frozen]() { return Frozen() && !Hung->IsZero() && FVector::Dist(*Hung, Pieces()) < 1.0; });
	Add(TEXT("let go of the glass"), 1.5f, [this]() { if (AEDEye* E = AEDEye::Get(this)) { E->ToggleLatch(); } LookAt(FVector(0, -20, 1)); });
	Expect(TEXT("the pieces fall on release"), [Hung, Pieces, Frozen]() { return !Frozen() && FVector::Dist(*Hung, Pieces()) > 10.0; });
	Add(TEXT("clear the glass"), 0.6f, [this]() { Player->ResetWorld(); });

	Add(TEXT("to glass"), 1.f, [this]() { Place(FVector(-4.6, 15.6, 0)); LookAt(FVector(-6.2, 15.6, 1.25)); });
	Add(TEXT("shoot glass"), 1.2f, [this]() { LookAt(FVector(-6.2, 15.6, 1.25)); Player->DriveFire(); });
	Expect(TEXT("a pulse breaks a glass screen"), [this]()
	{
		for (TActorIterator<AEDGlass> It(GetWorld()); It; ++It) { if (It->IsBroken()) { return true; } }
		return false;
	});
	Add(TEXT("reset"), 0.6f, [this]() { Player->ResetWorld(); });
	Expect(TEXT("reset restores the glass"), [this]()
	{
		for (TActorIterator<AEDGlass> It(GetWorld()); It; ++It) { if (It->IsBroken()) { return false; } }
		return true;
	});
	Add(TEXT("respawn"), 1.f, [this]() { Place(FVector(3, 50, 0)); Player->Respawn(); });
	Expect(TEXT("respawn returns to the start"), [this]() { return FVector::Dist2D(Player->GetActorLocation(), ED::P(0, 1, 0)) < 60.0; });

	// The rain switch, through the real key: the player reads the keyboard only while this hands control back.
	auto TapG = [this](const FString& Name)
	{
		Add(Name, 0.2f, [this]() { Player->bScripted = false; Key(EKeys::G, true); });
		Add(Name + TEXT(" up"), 1.2f, [this]() { Key(EKeys::G, false); });
	};
	TapG(TEXT("press G"));
	Expect(TEXT("G turns the rain off"), [this]()
	{
		const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
		return Clock && !Clock->IsRaining() && Clock->RainAmount() <= 0.f;
	});
	TapG(TEXT("press G again"));
	Expect(TEXT("G turns the rain back on"), [this]()
	{
		Player->bScripted = true;
		const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
		return Clock && Clock->IsRaining() && Clock->RainAmount() >= 1.f;
	});
}
