#include "EDCommon.h"
#include "EyesDown.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"

namespace
{
	template <typename T>
	T* LoadNamed(const TCHAR* Folder, const FString& Name)
	{
		const FString Path = FString::Printf(TEXT("/Game/EyesDown/%s/%s.%s"), Folder, *Name, *Name);
		T* Asset = LoadObject<T>(nullptr, *Path);
		if (!Asset)
		{
			UE_LOG(LogEyes, Warning, TEXT("Missing asset %s"), *Path);
		}
		return Asset;
	}
}

namespace ED
{
	FVector Vec(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, const FVector& Default)
	{
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (!Obj.IsValid() || !Obj->TryGetArrayField(Field, A) || A->Num() < 3)
		{
			return Default;
		}
		return FVector((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber());
	}

	FVector Point(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field)
	{
		const FVector V = Vec(Obj, Field);
		return P(V.X, V.Y, V.Z);
	}

	FTransform Xf(const TSharedPtr<FJsonObject>& Obj)
	{
		const FVector T = Vec(Obj, TEXT("t"));
		const FVector Ax = Vec(Obj, TEXT("ax"), FVector(1, 0, 0));
		const FVector Ay = Vec(Obj, TEXT("ay"), FVector(0, 1, 0));
		const FVector Az = Vec(Obj, TEXT("az"), FVector(0, 0, 1));
		auto Swap = [](const FVector& V) { return FVector(V.Y, V.X, V.Z); };
		const FMatrix M(Swap(Ay), Swap(Ax), Swap(Az), P(T.X, T.Y, T.Z));
		return FTransform(M);
	}

	double Num(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, double Default)
	{
		double V = Default;
		if (Obj.IsValid()) { Obj->TryGetNumberField(Field, V); }
		return V;
	}

	FString Str(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, const FString& Default)
	{
		FString V = Default;
		if (Obj.IsValid()) { Obj->TryGetStringField(Field, V); }
		return V;
	}

	bool Flag(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, bool Default)
	{
		bool V = Default;
		if (Obj.IsValid()) { Obj->TryGetBoolField(Field, V); }
		return V;
	}

	TSharedPtr<FJsonObject> Layout()
	{
		static TSharedPtr<FJsonObject> Cached;
		if (!Cached.IsValid())
		{
			FString Text;
			const FString Path = FPaths::ProjectContentDir() / TEXT("Data/layout.json");
			if (!FFileHelper::LoadFileToString(Text, *Path))
			{
				UE_LOG(LogEyes, Error, TEXT("Cannot read %s"), *Path);
				return nullptr;
			}
			const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
			if (!FJsonSerializer::Deserialize(Reader, Cached))
			{
				UE_LOG(LogEyes, Error, TEXT("layout.json is not valid JSON"));
			}
		}
		return Cached;
	}

	TArray<TSharedPtr<FJsonObject>> Entries(const TCHAR* ArrayName)
	{
		TArray<TSharedPtr<FJsonObject>> Out;
		const TSharedPtr<FJsonObject> Root = Layout();
		const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
		if (Root.IsValid() && Root->TryGetArrayField(ArrayName, A))
		{
			Out.Reserve(A->Num());
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				Out.Add(V->AsObject());
			}
		}
		return Out;
	}

	TArray<TSharedPtr<FJsonObject>> Actors(const TCHAR* Type)
	{
		TArray<TSharedPtr<FJsonObject>> Out;
		for (const TSharedPtr<FJsonObject>& A : Entries(TEXT("actors")))
		{
			if (Str(A, TEXT("type")) == Type)
			{
				Out.Add(A);
			}
		}
		return Out;
	}

	UStaticMesh* Mesh(const FString& Name) { return LoadNamed<UStaticMesh>(TEXT("Meshes"), Name); }
	USoundBase* Sound(const FString& Name) { return LoadNamed<USoundBase>(TEXT("Audio"), Name); }
	UMaterialInterface* Material(const FString& Name) { return LoadNamed<UMaterialInterface>(TEXT("Materials"), Name); }
	UTexture2D* Texture(const FString& Name) { return LoadNamed<UTexture2D>(TEXT("Textures"), Name); }

	bool IsCovered(const FVector& Ue, bool* bUnderCloth)
	{
		struct FCover { float X0, X1, Y0, Y1, Z; bool bCloth; };
		static TArray<FCover> Covers;
		if (Covers.IsEmpty())
		{
			for (const TSharedPtr<FJsonObject>& C : Entries(TEXT("covers")))
			{
				Covers.Add({ float(Num(C, TEXT("x0"))), float(Num(C, TEXT("x1"))), float(Num(C, TEXT("y0"))),
					float(Num(C, TEXT("y1"))), float(Num(C, TEXT("z"))), Str(C, TEXT("kind")) == TEXT("cloth") });
			}
		}
		const FVector D = Design(Ue);
		if (bUnderCloth) { *bUnderCloth = false; }
		bool bCovered = D.Z < -0.6;   // the metro
		for (const FCover& C : Covers)
		{
			if (D.X >= C.X0 && D.X < C.X1 && D.Y >= C.Y0 && D.Y < C.Y1 && D.Z < C.Z)
			{
				bCovered = true;
				if (bUnderCloth && C.bCloth) { *bUnderCloth = true; }
			}
		}
		return bCovered;
	}
}
