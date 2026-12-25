#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "EDCrowd.generated.h"

class UInstancedStaticMeshComponent;
class UCapsuleComponent;

/**
 * The people in ponchos. Each is four instances (body, poncho, head, hood and eye glints) so two hundred
 * of them cost a few draw calls. Near ones use the translucent poncho; far ones an opaque Nanite one.
 */
UCLASS()
class AEDCrowd : public AActor
{
	GENERATED_BODY()

public:
	AEDCrowd();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** A pulse or a shove: that person looks up at whoever did it. */
	void Disturb(const UPrimitiveComponent* Capsule);

private:
	struct FPerson
	{
		FTransform Base;
		float Bow = 30.f;
		float Phase = 0.f;
		float Yaw = 0.f;
		float Pitch = 30.f;
		float Alert = 0.f;
		int32 Body = 0;
		int32 Head = 0;
		int32 BodyAt = INDEX_NONE;
		int32 NearAt = INDEX_NONE;
		int32 FarAt = INDEX_NONE;
		int32 HeadAt = INDEX_NONE;
		bool bNear = false;
		bool bSnapped = false;
	};

	void Write(FPerson& Person);
	UInstancedStaticMeshComponent* Batch(const FString& Mesh, bool bShadow);

	TArray<FPerson> People;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Bodies;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> NearPonchos;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> FarPonchos;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Heads;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Glints;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> NearHoods;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> FarHoods;
	UPROPERTY() TArray<TObjectPtr<UCapsuleComponent>> Capsules;
	TSet<UInstancedStaticMeshComponent*> Dirty;
	float SnapSoundIn = 0.f;
};
