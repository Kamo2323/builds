#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "EDGameMode.generated.h"

UCLASS()
class AEDGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AEDGameMode();
	virtual void StartPlay() override;
};
