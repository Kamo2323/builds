#include "EDHUD.h"
#include "EDEye.h"
#include "EDPlayer.h"
#include "EDTime.h"

#include "CanvasItem.h"
#include "DynamicRHI.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Misc/App.h"
#include "RHI.h"
#include "RenderTimer.h"

void AEDHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas)
	{
		return;
	}
	const float W = Canvas->ClipX;
	const float H = Canvas->ClipY;
	const float S = H / 1080.f;
	AEDPlayer* Player = Cast<AEDPlayer>(GetOwningPawn());
	const UEDTimeSubsystem* Clock = UEDTimeSubsystem::Get(this);
	UFont* Font = GEngine->GetMediumFont();

	if (FlashFrames > 0)
	{
		--FlashFrames;
		FCanvasTileItem Flash(FVector2D::ZeroVector, FVector2D(W, H), FLinearColor::White);
		Canvas->DrawItem(Flash);
	}

	Smoothed = FMath::Lerp(Smoothed, float(FApp::GetDeltaTime() * 1000.0), 0.08f);
	if (Player && Player->bScripted && !Player->bFilm)
	{
		return;   // screenshots and benchmarks are taken clean
	}

	FCanvasTileItem Dot(FVector2D(W * 0.5f - 1.5f * S, H * 0.5f - 1.5f * S), FVector2D(3.f * S, 3.f * S), FLinearColor(1, 1, 1, 0.55f));
	Dot.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Dot);

	auto Line = [&](const FString& Text, float X, float Y, float Alpha, float Scale)
	{
		FCanvasTextItem Item(FVector2D(X, Y), FText::FromString(Text), Font, FLinearColor(0.86f, 0.9f, 0.94f, Alpha));
		Item.Scale = FVector2D(Scale * S, Scale * S);
		Item.EnableShadow(FLinearColor(0, 0, 0, Alpha));
		Canvas->DrawItem(Item);
	};

	if (Player && Player->bShowHelp && Player->HelpFor > 0.f)
	{
		const float Alpha = FMath::Clamp(Player->HelpFor, 0.f, 1.f) * 0.9f;
		const TCHAR* Rows[] = {
			TEXT("WASD move    Shift sprint    Space jump or climb    Ctrl crouch"),
			TEXT("Left mouse pulse    Right mouse look closer"),
			TEXT("Look straight at the eye to hold the city. Look away to let it go."),
			TEXT("F keep it held    G rain on or off    R return to start    T reset objects"),
			TEXT("[ ] mouse speed    F1 help    F2 timings    Esc twice to quit"),
		};
		float Y = H - 190.f * S;
		for (const TCHAR* Row : Rows)
		{
			Line(Row, 48.f * S, Y, Alpha, 1.25f);
			Y += 28.f * S;
		}
	}
	if (Clock && Clock->IsFrozen())
	{
		const AEDEye* Eye = AEDEye::Get(this);
		const float Alpha = FMath::Clamp(Clock->SinceToggle() * 1.5f, 0.f, 0.7f);
		Line(Eye && Eye->IsLatched() ? TEXT("HELD  (kept)") : TEXT("HELD"), W * 0.5f - 34.f * S, H - 74.f * S, Alpha, 1.5f);
	}
	// A short note when the rain is switched.
	if (Clock && Clock->IsRaining() != bShownRaining)
	{
		bShownRaining = Clock->IsRaining();
		RainNoteFor = 2.2f;
	}
	if (RainNoteFor > 0.f)
	{
		RainNoteFor -= float(FApp::GetDeltaTime());
		Line(bShownRaining ? TEXT("Rain on") : TEXT("Rain off"), W * 0.5f - 38.f * S, H - 112.f * S, FMath::Clamp(RainNoteFor, 0.f, 1.f) * 0.85f, 1.35f);
	}
	if (Player && Player->bShowStats)
	{
		const float Game = FPlatformTime::ToMilliseconds(GGameThreadTime);
		const float Render = FPlatformTime::ToMilliseconds(GRenderThreadTime);
		const float Gpu = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		Line(FString::Printf(TEXT("frame %.1f ms (%.0f fps)   game %.1f   render %.1f   gpu %.1f"), Smoothed, 1000.f / FMath::Max(Smoothed, 0.1f), Game, Render, Gpu),
			48.f * S, 36.f * S, 0.95f, 1.2f);
	}
}
