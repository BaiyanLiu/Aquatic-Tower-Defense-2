// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDCrowd.generated.h"

class UInstancedStaticMeshComponent;
class UStaticMesh;
struct FTDMergedMesh;

/** One creature part in the crowd */
struct FTDCrowdPart
{
	int32 Batch = INDEX_NONE;
	int32 Slot = INDEX_NONE;
};

/**
 *  How a creature's part bends as it moves: a wave running along a curve, which M_ATD_Creature works out for every point of the mesh
 *  (BEND_HLSL in Scripts/CreateDetailMaterial.py, the same sums as Follow: change both together). Several parts that share one curve
 *  (a fish's body and its tail) bend as one, without a visible joint. 18 floats, handed to the material as they are.
 */
struct FTDBend
{
	enum EAlong : int32
	{
		None,		// (only the ripple)
		Forward,	// along +X: arms and feelers
		Backward,	// along -X: bodies with a tail
		Sides,		// out along Y both ways: wings and flippers
		Outward		// away from the middle every way, the phase running round: a sea star
	};

	/** EAlong */
	float Along = 0.0f;
	/** From the part's own origin to the curve's */
	FVector3f Offset = FVector3f::ZeroVector;
	/** Distance along at which the bend begins, and its length from there */
	float Start = 0.0f;
	float Length = 1.0f;
	/** Share of the length over which it eases in from stiff (small: nearly all of it bends) */
	float Ramp = 1.0f;
	/** Radians: where the wave stands, and how much of it fits on the length */
	float Phase = 0.0f;
	float Wave = 0.0f;
	/** Radians the curve swings at its end, sideways and up, then what it is bent by all the time */
	float SwingSide = 0.0f;
	float SwingUp = 0.0f;
	float BendSide = 0.0f;
	float BendUp = 0.0f;
	/** Radians the upward swing runs ahead of the sideways one (a quarter turn makes an arm curl round) */
	float UpLead = 0.0f;
	/** A ripple along the hem of a body: height, how far from the middle it begins, radians per unit along X, and where it stands */
	float Ripple = 0.0f;
	float RippleFrom = 0.0f;
	float RippleWave = 0.0f;
	float RipplePhase = 0.0f;

	/** How something rigid sitting at At (in the part's own space) is carried along by the bend */
	FTransform Follow(const FVector& At) const;
};

/**
 *  The solid parts of every creature, one instanced component per mesh. A wave of 300 creatures would otherwise be
 *  thousands of components that all move every frame, each with its own transform, bounds and render update.
 *  See-through parts stay ordinary components: their material isn't flagged for instancing, so a cooked game wouldn't draw them.
 */
UCLASS()
class ATDCrowd : public AActor
{
	GENERATED_BODY()

public:

	ATDCrowd();

	/** This world's crowd, spawned the first time it is asked for */
	static ATDCrowd* Get(UWorld* World);

	/** Floats per instance that carry its bend */
	static constexpr int32 BendFloats = sizeof(FTDBend) / sizeof(float);

	/** Takes a slot for one copy of Merged, its hues turned by EliteHue (0 for all but elites) */
	FTDCrowdPart AddPart(const FTDMergedMesh& Merged, float EliteHue = 0.0f);

	/** Hides the part and frees its slot */
	void RemovePart(FTDCrowdPart& Part);

	/** Takes effect at the end of this frame's ticks, when every creature has moved */
	void SetPartTransform(const FTDCrowdPart& Part, const FTransform& Transform, const FTDBend& Bend);

	virtual void Tick(float DeltaTime) override;

private:

	struct FBatch
	{
		TArray<FTransform> Transforms;
		TArray<FTDBend> Bends;
		TArray<int32> FreeSlots;
		bool bDirty = false;
	};

	int32 FindBatch(const FTDMergedMesh& Merged, float EliteHue);

	/** The level of detail the instanced components are held at (see TD::MergedLodForViewWidth) */
	int32 ShownLod = 0;

	/** By mesh and hue: elites have batches of their own, for their colours */
	TMap<TPair<const UStaticMesh*, float>, int32> BatchIndex;
	TArray<FBatch> Batches;

	/** Same order as Batches */
	UPROPERTY()
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Instanced;
};
