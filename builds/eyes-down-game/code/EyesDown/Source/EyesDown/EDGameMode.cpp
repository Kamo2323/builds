#include "EDGameMode.h"
#include "EDHUD.h"
#include "EDPlayer.h"
#include "EDTest.h"
#include "EDWorld.h"
#include "Engine/World.h"

AEDGameMode::AEDGameMode()
{
	DefaultPawnClass = AEDPlayer::StaticClass();
	HUDClass = AEDHUD::StaticClass();
}

void AEDGameMode::StartPlay()
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	GetWorld()->SpawnActor<AEDWorld>(AEDWorld::StaticClass(), FTransform::Identity, Params);
	Super::StartPlay();
	if (AEDTest::IsRequested())
	{
		GetWorld()->SpawnActor<AEDTest>(AEDTest::StaticClass(), FTransform::Identity, Params);
	}
}
