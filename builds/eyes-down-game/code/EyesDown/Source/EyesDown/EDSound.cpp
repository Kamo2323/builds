#include "EDSound.h"
#include "EDCommon.h"
#include "EDEye.h"
#include "EDTime.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

AEDSound::AEDSound()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

AEDSound* AEDSound::Get(const UObject* Context)
{
	return Cast<AEDSound>(UGameplayStatics::GetActorOfClass(Context, AEDSound::StaticClass()));
}

USoundBase* AEDSound::Load(const FString& Name)
{
	if (const TObjectPtr<USoundBase>* Found = Cache.Find(Name))
	{
		return *Found;
	}
	USoundBase* Sound = ED::Sound(Name);
	Cache.Add(Name, Sound);
	return Sound;
}

USoundAttenuation* AEDSound::Falloff(float Reach)
{
	const int32 Key = FMath::RoundToInt(Reach);
	if (const TObjectPtr<USoundAttenuation>* Found = Falloffs.Find(Key))
	{
		return *Found;
	}
	USoundAttenuation* A = NewObject<USoundAttenuation>(this);
	A->Attenuation.bAttenuate = true;
	A->Attenuation.bSpatialize = true;
	A->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
	A->Attenuation.AttenuationShapeExtents = FVector(Reach * 0.12f);
	A->Attenuation.FalloffDistance = Reach;
	A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	Falloffs.Add(Key, A);
	return A;
}

UAudioComponent* AEDSound::Loop(const FString& Name)
{
	USoundBase* Sound = Load(Name);
	if (!Sound)
	{
		return nullptr;
	}
	UAudioComponent* C = UGameplayStatics::SpawnSound2D(this, Sound, 0.001f, 1.f, FMath::FRandRange(0.f, 3.f), nullptr, false, false);
	if (C)
	{
		Beds.Add(Name, C);
		Levels.Add(Name, 0.f);
	}
	return C;
}

void AEDSound::BeginPlay()
{
	Super::BeginPlay();
	for (const TCHAR* Name : { TEXT("A_rain_open_loop"), TEXT("A_rain_shelter_loop"), TEXT("A_rain_canopy_loop"), TEXT("A_city_bed_loop"),
		TEXT("A_wind_high_loop"), TEXT("A_interior_loop"), TEXT("A_metro_loop"), TEXT("A_frozen_loop") })
	{
		Loop(Name);
	}
	auto At = [this](const FString& Name, const FVector& Where, float Volume, float Reach, bool bCity, bool bRain = false)
	{
		if (USoundBase* Sound = Load(Name))
		{
			UAudioComponent* C = UGameplayStatics::SpawnSoundAtLocation(this, Sound, Where, FRotator::ZeroRotator, Volume, 1.f,
				FMath::FRandRange(0.f, 2.f), Falloff(Reach), nullptr, false);
			if (C)
			{
				Placed.Add({ C, Volume, bCity, bRain });
			}
		}
	};
	At(TEXT("S_runoff_loop"), ED::P(1.3, 12.2, 0.3), 0.9f, 1400.f, true, true);
	At(TEXT("S_eye_loop"), ED::P(0, 90, 33), 1.0f, 12000.f, false);
	At(TEXT("S_neon_loop"), ED::P(-12.6, 26.1, 3.5), 0.7f, 700.f, true);
	At(TEXT("S_steam_loop"), ED::P(-2.25, 18.6, 0.3), 0.5f, 700.f, true);
	At(TEXT("S_steam_loop"), ED::P(2.25, 20.0, 0.3), 0.5f, 700.f, true);
	At(TEXT("S_steam_loop"), ED::P(-16.5, 25.8, 0.3), 0.6f, 800.f, true);
	if (UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this))
	{
		Clock->OnFreezeChanged.AddUObject(this, &AEDSound::OnFreeze);
	}
}

void AEDSound::Attach(const FString& Name, USceneComponent* To, float Volume, float Reach)
{
	if (USoundBase* Sound = Load(Name))
	{
		UAudioComponent* C = UGameplayStatics::SpawnSoundAttached(Sound, To, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset,
			false, Volume, 1.f, FMath::FRandRange(0.f, 2.f), Falloff(Reach), nullptr, false);
		if (C)
		{
			Placed.Add({ C, Volume, true });
		}
	}
}

void AEDSound::Play2D(const FString& Name, float Volume, float Pitch)
{
	if (USoundBase* Sound = Load(Name))
	{
		UGameplayStatics::PlaySound2D(this, Sound, Volume, Pitch);
	}
}

void AEDSound::PlayAt(const FString& Name, const FVector& Where, float Volume, float Pitch, float Reach)
{
	if (USoundBase* Sound = Load(Name))
	{
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Where, Volume, Pitch, 0.f, Falloff(Reach));
	}
}

void AEDSound::Thunder()
{
	ThunderIn = FMath::FRandRange(0.8f, 2.6f);
}

void AEDSound::OnFreeze(bool bFrozen)
{
	if (bFrozen)
	{
		Play2D(TEXT("F_freeze"), 1.f);
	}
	else
	{
		const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
		const bool bRaining = !Clock || Clock->IsRaining();
		Play2D(bRaining ? TEXT("F_release") : TEXT("F_release_dry"), 1.f);
		if (bRaining) { Play2D(TEXT("F_splash_big"), 0.7f); }
	}
}

void AEDSound::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Clock || !Camera)
	{
		return;
	}
	const FVector Ue = Camera->GetCameraLocation();
	const FVector D = ED::Design(Ue);
	bool bCloth = false;
	const bool bCovered = ED::IsCovered(Ue, &bCloth);
	const bool bMetro = D.Z < -0.8 || (D.X > 8.6 && D.Y > 20 && D.Y < 51);
	const bool bInside = D.X > -17.4 && D.X < -11.4 && D.Y > 28.8 && D.Y < 35 && D.Z < 4;
	const float High = FMath::Clamp(float(D.Z - 5.0) / 6.f, 0.f, 1.f);
	const float Held = Clock->FreezeAlpha();
	const float City = 1.f - Held;
	const float Wet = Clock->RainAmount();
	const float Rain = City * Wet * 0.72f; // the rain beds, a touch quieter than the first build

	TMap<FString, float> Want;
	Want.Add(TEXT("A_rain_open_loop"), Rain * (bCovered ? (bInside ? 0.05f : 0.22f) : 0.95f));
	Want.Add(TEXT("A_rain_shelter_loop"), Rain * (bCovered && !bCloth && !bMetro ? (bInside ? 0.45f : 0.85f) : bCloth ? 0.2f : 0.f));
	Want.Add(TEXT("A_rain_canopy_loop"), Rain * (bCloth ? 1.f : 0.f));
	Want.Add(TEXT("A_city_bed_loop"), City * (bMetro ? 0.1f : bInside ? 0.2f : 0.55f));
	Want.Add(TEXT("A_wind_high_loop"), City * High * 0.8f);
	Want.Add(TEXT("A_interior_loop"), City * (bInside ? 0.8f : 0.f));
	Want.Add(TEXT("A_metro_loop"), City * (bMetro ? 0.95f : 0.f));
	Want.Add(TEXT("A_frozen_loop"), Held * 0.45f);
	for (const TPair<FString, TObjectPtr<UAudioComponent>>& Bed : Beds)
	{
		float& Level = Levels.FindOrAdd(Bed.Key);
		// The world's sound stops fast and returns faster than it left.
		Level = FMath::FInterpTo(Level, Want.FindRef(Bed.Key), DeltaTime, Held > 0.01f && Held < 0.99f ? 14.f : 3.5f);
		if (Bed.Value)
		{
			Bed.Value->SetVolumeMultiplier(FMath::Max(Level, 0.001f));
		}
	}
	for (const FPlaced& P : Placed)
	{
		if (UAudioComponent* C = P.Voice.Get())
		{
			const float K = (P.bCity ? City : 1.f + 0.35f * Held) * (P.bRain ? Wet : 1.f);
			C->SetVolumeMultiplier(FMath::Max(P.Volume * K, 0.001f));
			C->SetPitchMultiplier(P.bCity ? FMath::Lerp(1.f, 0.55f, Held) : FMath::Lerp(1.f, 0.82f, Held));
		}
	}

	// Occasional distant events, on city time.
	if (Clock->Now() > NextEvent)
	{
		NextEvent = Clock->Now() + FMath::FRandRange(14.f, 30.f);
		const int32 Pick = FMath::RandRange(0, 4);
		const TCHAR* Names[] = { TEXT("F_horn"), TEXT("F_siren"), TEXT("F_pa_curfew"), TEXT("F_horn"), TEXT("F_pa_looked") };
		const FVector Far = Ue + FVector(FMath::FRandRange(1500.f, 5000.f), FMath::FRandRange(-4000.f, 4000.f), 1500.f);
		PlayAt(Names[Pick], Far, bMetro ? 0.25f : 0.8f, FMath::FRandRange(0.94f, 1.04f), 12000.f);
	}
	if (ThunderIn >= 0.f)
	{
		ThunderIn -= Clock->Delta();
		if (ThunderIn < 0.f)
		{
			Play2D(FMath::RandBool() ? TEXT("F_thunder_far") : TEXT("F_thunder_crack"), bMetro ? 0.25f : 0.7f);
		}
	}
}
