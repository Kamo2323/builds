#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "EDHUD.generated.h"

/** A dot, a short help card at the start, a word while the city is held, and optional frame timings. */
UCLASS()
class AEDHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	/** White frames left to draw: marks the first frame of a recorded clip so its sound can be lined up. */
	int32 FlashFrames = 0;

private:
	float Smoothed = 33.f;
	float RainNoteFor = 0.f;
	bool bShownRaining = true;
};
