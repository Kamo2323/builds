#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"

class UStaticMesh;
class USoundBase;
class UMaterialInterface;
class UTexture2D;

/**
 * Everything the level is built from lives in Content/Data/layout.json, written by tools/bl/district.py.
 * Design space is metres with +Y up the street; Unreal gets (y, x, z) in centimetres.
 */
namespace ED
{
	FORCEINLINE FVector P(double X, double Y, double Z) { return FVector(Y, X, Z) * 100.0; }
	FORCEINLINE FVector Design(const FVector& Ue) { return FVector(Ue.Y, Ue.X, Ue.Z) / 100.0; }

	FVector Vec(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, const FVector& Default = FVector::ZeroVector);
	FVector Point(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field);
	FTransform Xf(const TSharedPtr<FJsonObject>& Obj);
	double Num(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, double Default = 0.0);
	FString Str(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, const FString& Default = FString());
	bool Flag(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, bool Default = false);

	TSharedPtr<FJsonObject> Layout();
	TArray<TSharedPtr<FJsonObject>> Entries(const TCHAR* ArrayName);
	TArray<TSharedPtr<FJsonObject>> Actors(const TCHAR* Type);

	UStaticMesh* Mesh(const FString& Name);
	USoundBase* Sound(const FString& Name);
	UMaterialInterface* Material(const FString& Name);
	UTexture2D* Texture(const FString& Name);

	/** True when something overhead keeps the rain off a point (cloth, deck or building). */
	bool IsCovered(const FVector& Ue, bool* bUnderCloth = nullptr);

	/** How much of a pulse flash to use when the nearest thing it would light is this many cm from the viewer. A lamp
	 *  that reads well across the street turns a face at arm's length, and then the whole screen, white. */
	inline float FlashFade(float Distance)
	{
		return FMath::Clamp(FMath::Square(Distance / 320.f), 0.012f, 1.f);
	}
}
