// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#include "TDCrowd.h"
#include "TDModels.h"
#include "TDTypes.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"

namespace
{
	constexpr int32 SlotsPerGrowth = 16;

	/** Free slots stay as tiny instances under the floor: taking instances out renumbers the others */
	const FTransform& HiddenTransform()
	{
		static const FTransform Hidden(FQuat::Identity, FVector(0.0f, 0.0f, -500.0f), FVector(0.001f));
		return Hidden;
	}
}

static_assert(sizeof(FTDBend) == 18 * sizeof(float), "M_ATD_Creature reads 18 packed floats");

FTransform FTDBend::Follow(const FVector& At) const
{
	const int32 Mode = FMath::RoundToInt(Along);
	const FVector Q = At + FVector(Offset);
	if (Mode == None)
	{
		return FTransform::Identity;
	}
	// into the curve's directions (along, sideways, up) and back; swapping or mirroring two axes, so each is its own way back
	const double Side = Q.Y < 0.0 ? -1.0 : 1.0;
	const double Radius = FMath::Max(0.01, Q.Size2D());
	const FVector2D Out(Q.X / Radius, Q.Y / Radius);
	auto In = [&](const FVector& V)
	{
		switch (Mode)
		{
		case Backward:	return FVector(-V.X, V.Y, V.Z);
		case Sides:		return FVector(V.Y * Side, V.X, V.Z);
		case Outward:	return FVector(V.X * Out.X + V.Y * Out.Y, V.Y * Out.X - V.X * Out.Y, V.Z);
		default:		return V;
		}
	};
	auto Back = [&](const FVector& V)
	{
		switch (Mode)
		{
		case Backward:	return FVector(-V.X, V.Y, V.Z);
		case Sides:		return FVector(V.Y, V.X * Side, V.Z);
		case Outward:	return FVector(V.X * Out.X - V.Y * Out.Y, V.X * Out.Y + V.Y * Out.X, V.Z);
		default:		return V;
		}
	};
	const FVector C = In(Q);
	const double A = C.X - Start;
	if (A <= 0.0)
	{
		return FTransform::Identity;
	}

	const double From = Phase + (Mode == Outward ? FMath::Atan2(Out.Y, Out.X) : 0.0);
	auto Angles = [&](double Share)
	{
		const double T = Share * A / Length;
		const double Ease = FMath::SmoothStep(0.0, (double)Ramp, T) * (0.5 + 0.5 * T);
		return FVector2D(SwingSide * FMath::Sin(From - Wave * T) + BendSide, SwingUp * FMath::Sin(From + UpLead - Wave * T) + BendUp) * Ease;
	};
	constexpr int32 Steps = 10;
	FVector Curve(Start, 0.0, 0.0);
	for (int32 i = 0; i < Steps; ++i)
	{
		const FVector2D Th = Angles((i + 0.5) / Steps);
		Curve += FVector(FMath::Cos(Th.X) * FMath::Cos(Th.Y), FMath::Sin(Th.X) * FMath::Cos(Th.Y), FMath::Sin(Th.Y)) * (A / Steps);
	}
	const FVector2D Th = Angles(1.0);
	const double SS = FMath::Sin(Th.X), CS = FMath::Cos(Th.X), SU = FMath::Sin(Th.Y), CU = FMath::Cos(Th.Y);
	auto Turn = [&](const FVector& V)
	{
		return FVector(CS * CU, SS * CU, SU) * V.X + FVector(-SS, CS, 0.0) * V.Y + FVector(-CS * SU, -SS * SU, CU) * V.Z;
	};

	const FQuat Rotation(FMatrix(Back(Turn(In(FVector::XAxisVector))), Back(Turn(In(FVector::YAxisVector))), Back(Turn(In(FVector::ZAxisVector))), FVector::ZeroVector));
	const FVector Moved = Back(Curve + Turn(FVector(0.0, C.Y, C.Z))) - FVector(Offset);
	return FTransform(Rotation, Moved - Rotation.RotateVector(At));
}

ATDCrowd::ATDCrowd()
{
	PrimaryActorTick.bCanEverTick = true;
	// after every creature's tick; while paused a new game can still remove creatures, and they must disappear
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

ATDCrowd* ATDCrowd::Get(UWorld* World)
{
	static TWeakObjectPtr<ATDCrowd> Current;
	if (Current.IsValid() && Current->GetWorld() == World && !Current->IsActorBeingDestroyed())
	{
		return Current.Get();
	}
	if (!World)
	{
		return nullptr;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Current = World->SpawnActor<ATDCrowd>(ATDCrowd::StaticClass(), FTransform::Identity, Params);
	return Current.Get();
}

int32 ATDCrowd::FindBatch(const FTDMergedMesh& Merged, float EliteHue)
{
	const TPair<const UStaticMesh*, float> Key(Merged.Mesh.Get(), EliteHue);
	if (const int32* Found = BatchIndex.Find(Key))
	{
		return *Found;
	}

	UInstancedStaticMeshComponent* Comp = NewObject<UInstancedStaticMeshComponent>(this);
	Comp->SetStaticMesh(Merged.Mesh);
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCanEverAffectNavigation(false);
	Comp->SetCastShadow(false);
	Comp->SetForcedLodModel(ShownLod + 1);
	Comp->SetNumCustomDataFloats(BendFloats);
	for (int32 i = 0; i < Comp->GetNumMaterials(); ++i)
	{
		Comp->SetMaterial(i, TD::BendingMaterial(Comp->GetMaterial(i), EliteHue));
	}
	Comp->SetupAttachment(GetRootComponent());
	Comp->RegisterComponent();
	AddInstanceComponent(Comp);

	Instanced.Add(Comp);
	Batches.AddDefaulted();
	return BatchIndex.Add(Key, Batches.Num() - 1);
}

FTDCrowdPart ATDCrowd::AddPart(const FTDMergedMesh& Merged, float EliteHue)
{
	FTDCrowdPart Part;
	Part.Batch = FindBatch(Merged, EliteHue);
	FBatch& Batch = Batches[Part.Batch];
	if (Batch.FreeSlots.Num() == 0)
	{
		TArray<FTransform> New;
		New.Init(HiddenTransform(), SlotsPerGrowth);
		Instanced[Part.Batch]->AddInstances(New, false, false, false);
		for (int32 i = 0; i < SlotsPerGrowth; ++i)
		{
			Batch.FreeSlots.Add(Batch.Transforms.Num() + i);
		}
		Batch.Transforms.Append(New);
		Batch.Bends.SetNum(Batch.Transforms.Num());
	}
	Part.Slot = Batch.FreeSlots.Pop(EAllowShrinking::No);
	return Part;
}

void ATDCrowd::RemovePart(FTDCrowdPart& Part)
{
	if (Batches.IsValidIndex(Part.Batch))
	{
		FBatch& Batch = Batches[Part.Batch];
		Batch.Transforms[Part.Slot] = HiddenTransform();
		Batch.FreeSlots.Add(Part.Slot);
		Batch.bDirty = true;
	}
	Part = FTDCrowdPart();
}

void ATDCrowd::SetPartTransform(const FTDCrowdPart& Part, const FTransform& Transform, const FTDBend& Bend)
{
	FBatch& Batch = Batches[Part.Batch];
	Batch.Transforms[Part.Slot] = Transform;
	Batch.Bends[Part.Slot] = Bend;
	Batch.bDirty = true;
}

void ATDCrowd::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// the engine picks one level of detail per instanced component from its bounds, which cover the whole board (always the finest),
	// so the crowd follows the zoom like the towers do
	const int32 Lod = TD::MergedLodForViewWidth(TD::ViewWidth());
	if (Lod != ShownLod)
	{
		ShownLod = Lod;
		for (UInstancedStaticMeshComponent* Comp : Instanced)
		{
			Comp->SetForcedLodModel(ShownLod + 1);
		}
	}

	for (int32 i = 0; i < Batches.Num(); ++i)
	{
		FBatch& Batch = Batches[i];
		if (Batch.bDirty)
		{
			Batch.bDirty = false;
			UInstancedStaticMeshComponent* Comp = Instanced[i];
			// once its creatures are gone a batch costs no draw calls (a long game collects one per mesh of every creature met, elites too)
			const bool bUsed = Batch.FreeSlots.Num() < Batch.Transforms.Num();
			if (Comp->GetVisibleFlag() != bUsed)
			{
				Comp->SetVisibility(bUsed);
			}
			Comp->BatchUpdateInstancesTransforms(0, Batch.Transforms, false, false, true);
			Comp->SetCustomData(0, Batch.Bends.Num() - 1, MakeArrayView(reinterpret_cast<const float*>(Batch.Bends.GetData()), Batch.Bends.Num() * BendFloats), false);
			// instances reach the renderer by themselves, but the bounds that keep them from being culled don't
			Comp->UpdateBounds();
			Comp->MarkRenderTransformDirty();
		}
	}
}
