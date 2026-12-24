// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#include "TDEnemy.h"
#include "TDModels.h"
#include "TDAudio.h"
#include "TDGrid.h"
#include "TDGameMode.h"
#include "TDTower.h"
#include "TDFx.h"
#include "TDProjectile.h"
#include "TDRun.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"

namespace
{
	constexpr float FlyHeight = 140.0f;

	/** Degrees the kraken's arms ride above level on average, so their wave doesn't push them into the seabed */
	constexpr float KrakenArmLift = 6.0f;

	/** A swimming body: from Nose units ahead of the body pivot backwards over Length, the tail swinging Swing radians, with Wave
	 *  radians of wave on the body */
	FTDBend SwimBend(float Nose, float Length, float Ramp, float Phase, float Wave, float Swing)
	{
		FTDBend Bend;
		Bend.Along = FTDBend::Backward;
		Bend.Start = -Nose;
		Bend.Length = Length;
		Bend.Ramp = Ramp;
		Bend.Phase = Phase;
		Bend.Wave = Wave;
		Bend.SwingSide = Swing;
		return Bend;
	}

	/** An arm, feeler or flipper: a wave running out to its tip, which curls round as it goes */
	FTDBend ArmBend(FTDBend::EAlong Along, float Length, float Ramp, float Phase, float Wave, float Side, float Up, float UpLead = UE_HALF_PI)
	{
		FTDBend Bend;
		Bend.Along = Along;
		Bend.Length = Length;
		Bend.Ramp = Ramp;
		Bend.Phase = Phase;
		Bend.Wave = Wave;
		Bend.SwingSide = Side;
		Bend.SwingUp = Up;
		Bend.UpLead = UpLead;
		return Bend;
	}
	/** How long a dying creature's limbs take to ease out of the stride they died in and into the death pose */
	constexpr float DeathLimbBlendSeconds = 0.15f;
}

ATDEnemy::ATDEnemy()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDEnemy::InitEnemy(ETDEnemyType InType, float HealthMultiplier, int32 InWave, ATDGrid* InGrid, int32 InLane)
{
	Type = InType;
	Wave = InWave;
	Lane = InLane;
	Grid = InGrid;
	MaxHealth = GetDef().Health * HealthMultiplier;
	if (GetDef().bFlying)
	{
		// flyers skip the maze: they only get the mid part of the wave pressure (see TD::WavePressure)
		MaxHealth /= TD::WavePressureLatePart(Wave);
	}
	Health = MaxHealth;
	SplitsLeft = GetDef().Splits;
	SplitHealth = SplitsLeft > 0 ? MaxHealth / SplitsLeft : 0.0f;
	AnimTime = FMath::FRandRange(0.0f, 10.0f);
	// each creature starts its stride at its own point, so a group (or a split's copies) doesn't step in lockstep
	GaitTime = FMath::FRandRange(0.0f, 10.0f);
	Lateral = GetDef().bBoss ? 0.0f : FMath::FRandRange(-17.0f, 17.0f);
	switch (Type)
	{
	case ETDEnemyType::HorseshoeCrab:	AbilityTime = FMath::FRandRange(1.0f, BurrowEvery); break;
	// (the milestone bosses also stand out by size)
	case ETDEnemyType::Nautilus:		AbilityTime = WithdrawEvery; SetActorScale3D(GetActorScale3D() * 1.4f); break;
	case ETDEnemyType::Anglerfish:		AbilityTime = LullEvery; SetActorScale3D(GetActorScale3D() * 1.3f); break;
	case ETDEnemyType::Megalodon:		AbilityTime = ChargeEvery; SetActorScale3D(GetActorScale3D() * 1.2f); break;
	default:							break;
	}

	CurrentCell = TD::SpawnCell(Lane);
	MoveDir = TD::SpawnDir(Lane);
	NextCell = CurrentCell;
	PathPos = TD::CellToWorld(CurrentCell);

	if (!IsFlying() && Grid)
	{
		FIntPoint First;
		if (Grid->GetNextStep(CurrentCell, MoveDir, First, Lane))
		{
			NextCell = First;
		}
	}

	VisualLocation = PathPos;
	VisualRotation = TD::GridDirToWorld(MoveDir).Rotation();	// spawn faces into the board
	SetActorLocationAndRotation(VisualLocation, VisualRotation);
	BuildVisuals();
}

void ATDEnemy::InitAsSplit(const ATDEnemy* Parent)
{
	Type = Parent->Type;
	Wave = Parent->Wave;
	Lane = Parent->Lane;
	Grid = Parent->Grid;

	// original rule: a copy has 1/(2*splits) of the parent's max health, is 1.5x faster and splits half as often
	TD::SplitCopyStats(Parent->MaxHealth, Parent->SplitsLeft, MaxHealth, SplitsLeft);
	Health = MaxHealth;
	SpeedMultiplier = Parent->SpeedMultiplier * 1.5f;
	SplitHealth = SplitsLeft > 0 ? MaxHealth / SplitsLeft : 0.0f;
	bSplitCopy = true;
	RewardScale = Parent->RewardScale;

	AnimTime = FMath::FRandRange(0.0f, 10.0f);
	// each creature starts its stride at its own point, so a group (or a split's copies) doesn't step in lockstep
	GaitTime = FMath::FRandRange(0.0f, 10.0f);
	Lateral = FMath::FRandRange(-17.0f, 17.0f);
	CurrentCell = Parent->CurrentCell;
	NextCell = Parent->NextCell;
	MoveDir = Parent->MoveDir;
	PathPos = Parent->PathPos;

	VisualLocation = Parent->GetActorLocation();
	VisualRotation = Parent->GetActorRotation();
	SetActorLocationAndRotation(VisualLocation, VisualRotation);
	SetActorScale3D(FVector(1.0f / 1.5f));
	BuildVisuals();
}

// ---------------------------------------------------------------------------------------------
// Visuals
// ---------------------------------------------------------------------------------------------

namespace
{
	constexpr uint64 ShadowBlobKey = 200;

	/** Ground shadow diameter per creature (unreal units) */
	float ShadowSize(ETDEnemyType Type)
	{
		switch (Type)
		{
		case ETDEnemyType::Piranha:		return 46.0f;
		case ETDEnemyType::Turtle:		return 84.0f;
		case ETDEnemyType::Manta:		return 80.0f;
		case ETDEnemyType::Kraken:		return 130.0f;
		case ETDEnemyType::ShockEel:	return 58.0f;
		case ETDEnemyType::CleanerShrimp:	return 50.0f;
		case ETDEnemyType::Nautilus:	return 120.0f;
		case ETDEnemyType::Anglerfish:	return 120.0f;
		case ETDEnemyType::Megalodon:	return 140.0f;
		default:						return 62.0f;
		}
	}
}

void ATDEnemy::BuildVisuals()
{
	USceneComponent* Root = GetRootComponent();

	{
		const float Diameter = ShadowSize(Type);
		const float Opacity = IsFlying() ? 0.4f : 0.6f;
		TArray<FTDMergedPart> Blobs;
		// stacked fine discs, so the shadow fades smoothly from a dark core to nothing
		constexpr int32 BlobLayers = 5;
		for (int32 i = 0; i < BlobLayers; ++i)
		{
			// a wide faint disc under smaller darker ones reads as a soft edge
			const float D = Diameter * (1.08f - 0.15f * i);
			FTDMergedPart& Blob = Blobs.AddDefaulted_GetRef();
			Blob.Shape = ETDShape::Cylinder;
			Blob.Mat = ETDPartMaterial::Glass;
			Blob.Location = FVector(0, 0, 1.0f + i * 0.3f);
			Blob.Size = FVector(D, D, 0.4f);
			Blob.Color = FLinearColor(0.0f, 0.02f, 0.03f, Opacity * (0.18f + 0.04f * i));
		}
		ShadowBlob = TD::AddMergedMesh(this, Root, TD::GetMergedMesh(TD::MakeMergedKey(ShadowBlobKey + (uint64)Type + 64ull), Blobs), false);
	}

	ETDModel Model = ETDModel::Crab;
	switch (Type)
	{
	case ETDEnemyType::Piranha:		Model = ETDModel::Piranha; break;
	case ETDEnemyType::Turtle:		Model = ETDModel::Turtle; break;
	case ETDEnemyType::Manta:		Model = ETDModel::Manta; break;
	case ETDEnemyType::Kraken:		Model = ETDModel::Kraken; break;
	case ETDEnemyType::SeaStar:		Model = ETDModel::SeaStar; break;
	case ETDEnemyType::Cuttlefish:	Model = ETDModel::Cuttlefish; break;
	case ETDEnemyType::ShockEel:	Model = ETDModel::ShockEel; break;
	case ETDEnemyType::HorseshoeCrab:	Model = ETDModel::HorseshoeCrab; break;
	case ETDEnemyType::CleanerShrimp:	Model = ETDModel::CleanerShrimp; break;
	case ETDEnemyType::Parrotfish:	Model = ETDModel::Parrotfish; break;
	case ETDEnemyType::Nautilus:	Model = ETDModel::Nautilus; break;
	case ETDEnemyType::Anglerfish:	Model = ETDModel::Anglerfish; break;
	case ETDEnemyType::Megalodon:	Model = ETDModel::Megalodon; break;
	default:						break;
	}

	const FTDModel& ModelData = TD::GetModel(Model);
	for (int32 i = 0; i < ModelData.NumPivots; ++i)
	{
		const FTDModelPivot& P = ModelData.Pivots[i];
		PivotParents.Add(P.Parent);
		const FQuat Rotation(P.Q[0], P.Q[1], P.Q[2], P.Q[3]);
		PivotLocal.Add(P.Parent >= 0 ? FTransform(Rotation, FVector(P.L[0], P.L[1], P.L[2])) : FTransform::Identity);
		const FName Name(P.Name);
		if (Name == TEXT("Body"))
		{
			BodyPivot = i;
		}
		else if (Name == TEXT("Limb"))
		{
			LimbPivots.Add(i);
			LimbYaws.Add(Rotation.Rotator().Yaw);
			LimbRest.Add(FVector(P.L[0], P.L[1], P.L[2]));
		}
	}
	if (BodyPivot == 0)
	{
		// a model without a body pivot still bobs: give it an empty one for the animation to move
		PivotParents.Add(0);
		PivotLocal.Add(FTransform::Identity);
		BodyPivot = PivotParents.Num() - 1;
	}
	PivotInActor.SetNum(PivotLocal.Num());
	PivotBend.SetNum(PivotLocal.Num());
	BodyBase = PivotLocal[BodyPivot].GetTranslation();

	switch (Type)
	{
	case ETDEnemyType::Crab:
		// crabs scuttle sideways, so the body is turned 90 degrees
		PivotLocal[BodyPivot].SetRotation(FRotator(0, 90, 0).Quaternion());
		break;
	case ETDEnemyType::Manta:
		BodyBase.Z = FlyHeight;
		PivotLocal[BodyPivot].SetTranslation(BodyBase);
		break;
	default:
		break;
	}

	// creatures bob and wobble every frame, so real shadows flicker as they move; the ground blob stays steady
	Crowd = ATDCrowd::Get(GetWorld());
	TD::ForEachModelMesh(Model, 3.0f, FVector::OneVector, [this, Root](int32 PivotIndex, bool bSolid, const FTDMergedMesh& Merged)
	{
		if (bSolid && Crowd)
		{
			FSolidPart& Part = SolidParts.AddDefaulted_GetRef();
			Part.Crowd = Crowd->AddPart(Merged);
			Part.Pivot = PivotIndex;
			Part.MeshIndex = SolidMeshes.Add(Merged);
		}
		else if (!bSolid)
		{
			ShellParts.Add(TD::AddMergedMesh(this, Root, Merged, false));
			ShellPivots.Add(PivotIndex);
			ShellCentres.Add(Merged.Mesh->GetBounds().Origin);
		}
	});
	TrailYaw = VisualRotation.Yaw;
	VisualScale = FVector(TD::SpawnPopScale(0.0f));
	UpdateVisuals();
}

void ATDEnemy::BendBody(const FTDBend& Bend, std::initializer_list<int32> LimbsAlong)
{
	PivotBend[BodyPivot] = Bend;
	for (const int32 Limb : LimbsAlong)
	{
		if (LimbPivots.IsValidIndex(Limb))
		{
			// the same curve, seen from where the limb is joined on
			FTDBend& OfLimb = PivotBend[LimbPivots[Limb]];
			OfLimb = Bend;
			OfLimb.Offset += FVector3f(LimbRest[Limb]);
			PivotLocal[LimbPivots[Limb]] = FTransform(LimbRest[Limb]);
		}
	}
}

void ATDEnemy::UpdateVisuals()
{
	// the animation and the movement only set relative transforms, so a whole creature updates once per frame;
	// a big hit tips the creature back and down and squashes it for a moment (the flinch), and it leans into turns
	USceneComponent* Root = GetRootComponent();
	FVector Location = VisualLocation;
	FRotator Rotation = VisualRotation;
	FVector Scale = VisualScale;
	if (!bDying)
	{
		Rotation.Roll += Bank;
		if (FlinchTime > 0.0f)
		{
			const float K = FMath::Sin(PI * (1.0f - FlinchTime / TD::FlinchSeconds));
			Rotation.Pitch += 12.0f * K;
			Location.Z -= 3.0f * K;
			Scale *= FVector(1.0f + 0.08f * K, 1.0f + 0.08f * K, 1.0f - 0.12f * K);
		}
	}

	// the model's scale sits on pivot 0 (the root stays at the actor's own scale), so every part and its offset follow it
	PivotInActor[0] = FTransform(FQuat::Identity, FVector::ZeroVector, Scale);
	for (int32 i = 1; i < PivotLocal.Num(); ++i)
	{
		PivotInActor[i] = PivotLocal[i] * PivotInActor[PivotParents[i]];
	}
	for (int32 i = 0; i < ShellParts.Num(); ++i)
	{
		const FTransform InActor = PivotBend[ShellPivots[i]].Follow(ShellCentres[i]) * PivotInActor[ShellPivots[i]];
		ShellParts[i]->SetRelativeLocation_Direct(InActor.GetTranslation());
		ShellParts[i]->SetRelativeRotation_Direct(InActor.Rotator());
		ShellParts[i]->SetRelativeScale3D_Direct(InActor.GetScale3D());
	}

	Root->SetRelativeLocation_Direct(Location);
	Root->SetRelativeRotation_Direct(Rotation);
	const FTransform OldRoot = Root->GetComponentTransform();
	Root->UpdateComponentToWorld();
	// the engine only carries a root's update down to its children when the root itself moved. A creature standing still (stunned)
	// still animates its body, so its glow parts would freeze while the solid parts in the crowd move on (the Kraken's glowing eyes
	// then poked out through its eyelids and sank back): update them by hand then
	if (Root->GetComponentTransform().Equals(OldRoot, UE_SMALL_NUMBER))
	{
		for (UStaticMeshComponent* Part : ShellParts)
		{
			Part->UpdateComponentToWorld();
		}
	}

	if (Crowd)
	{
		const FTransform& ActorTransform = Root->GetComponentTransform();
		for (const FSolidPart& Part : SolidParts)
		{
			Crowd->SetPartTransform(Part.Crowd, PivotInActor[Part.Pivot] * ActorTransform, PivotBend[Part.Pivot]);
		}
	}
}

void ATDEnemy::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (Crowd)
	{
		for (FSolidPart& Part : SolidParts)
		{
			Crowd->RemovePart(Part.Crowd);
		}
	}
	SolidParts.Reset();
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------------------------
// Movement
// ---------------------------------------------------------------------------------------------

float ATDEnemy::GetCurrentSpeed() const
{
	if (StunTime > 0.0f)
	{
		return 0.0f;
	}
	float Slow = FMath::Min(SlowTime > 0.0f ? SlowFactor : 1.0f, AuraSlow);
	float Enrage = 1.0f;
	if (IsTitan())
	{
		// the Abyssal Kraken shrugs off half of every slow and speeds up once badly hurt
		Slow = 1.0f - (1.0f - Slow) * 0.5f;
		Enrage = (MaxHealth > 0.0f && Health < MaxHealth * 0.5f) ? 1.5f : 1.0f;
	}
	// currents sweep crawlers along or hold them back; swimmers pass above
	const float Current = IsFlying() ? 1.0f : TD::CurrentSpeedScale(TD::WorldToCell(PathPos), NextCell != CurrentCell ? NextCell - CurrentCell : MoveDir);
	// the Megalodon's charge; the Elder Nautilus only drifts on while it is shut in its shell
	const float Ability = IsCharging() ? ChargeSpeed : (IsWithdrawn() ? 0.5f : 1.0f);
	return GetDef().Speed * SpeedMultiplier * Slow * Enrage * Current * Ability;
}

void ATDEnemy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (bDying)
	{
		TickDying(DeltaTime);
		return;
	}
	if (!IsAlive())
	{
		return;
	}
	FlinchTime = FMath::Max(0.0f, FlinchTime - DeltaTime);

	AnimTime += DeltaTime;

	// advanced form marks run out
	CritMarkTime = FMath::Max(0.0f, CritMarkTime - DeltaTime);
	StaticTime = FMath::Max(0.0f, StaticTime - DeltaTime);
	VulnerableTime = FMath::Max(0.0f, VulnerableTime - DeltaTime);
	VulnerableBonus = VulnerableTime > 0.0f ? VulnerableBonus : 0.0f;
	SulfurTime = FMath::Max(0.0f, SulfurTime - DeltaTime);
	SulfurArmor = SulfurTime > 0.0f ? SulfurArmor : 0.0f;

	if (SlowTime > 0.0f)
	{
		SlowTime -= DeltaTime;
		if (SlowTime <= 0.0f)
		{
			SlowFactor = 1.0f;
		}
	}

	TickEffects(DeltaTime);
	if (BurnShare > 0.0f && IsAlive())
	{
		// Hydrothermal Chimney: a share of max health every second (less on bosses and elites, like bleed)
		const float Scale = IsTitan() ? TitanBleedScale : (IsBossOrElite() ? BossBleedScale : 1.0f);
		DealDamage(MaxHealth * BurnShare * Scale * DeltaTime, BurnSource.Get(), TD::XpScaleDot);
	}
	if (!IsAlive())
	{
		return;
	}

	TickHealing(DeltaTime);
	// a stun holds back the next burrow, flash or charge, but doesn't stretch one that has begun
	if (StunTime <= 0.0f || bAbilityOn)
	{
		TickAbility(DeltaTime);
	}

	if (StunTime > 0.0f)
	{
		StunTime -= DeltaTime;
	}
	else if (IsFlying())
	{
		TickFlying(DeltaTime);
	}
	else
	{
		TickGround(DeltaTime);
	}

	if (!IsAlive())
	{
		return;
	}

	// creature-specific locomotion, on a clock that follows the creature's real pace
	const float Pace = StunTime > 0.0f ? 0.12f : FMath::Clamp(GetCurrentSpeed() / FMath::Max(0.01f, GetDef().Speed), 0.25f, 2.5f);
	GaitRate = FMath::FInterpTo(GaitRate, Pace, DeltaTime, 6.0f);
	GaitTime += DeltaTime * GaitRate;
	StunWobble = FMath::FInterpTo(StunWobble, StunTime > 0.0f ? 1.0f : 0.0f, DeltaTime, 10.0f);
	Age += DeltaTime;
	VisualScale = FVector(TD::SpawnPopScale(Age));
	const float G = GaitTime;
	TrailYaw += FMath::FindDeltaAngleDegrees(TrailYaw, VisualRotation.Yaw) * FMath::Clamp(DeltaTime * 3.5f, 0.0f, 1.0f);
	const float Trail = FMath::DegreesToRadians(FMath::Clamp(FMath::FindDeltaAngleDegrees(TrailYaw, VisualRotation.Yaw), -60.0f, 60.0f));

	FVector BodyOffset = FVector::ZeroVector;
	FRotator BodyRot = FRotator::ZeroRotator;
	FVector BodyScale = FVector::OneVector;
	switch (Type)
	{
	case ETDEnemyType::Crab:
	{
		// crabs scuttle sideways (the body is turned 90 degrees), rocking over alternating legs in quick steps. The legs point
		// along the way the crab travels, so they mostly lift and plant (roll) with only a small swing across it (pitch): a big
		// pitch swing paddled the feet across the direction of travel while the crab slid along.
		const float Step = G * 22.0f;
		BodyOffset.Z = FMath::Abs(FMath::Sin(Step)) * 2.5f;
		BodyRot = FRotator(0, 90, FMath::Sin(Step) * 4.0f);
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			FTransform& Leg = PivotLocal[LimbPivots[i]];
			const FVector Rest = LimbRest.IsValidIndex(i) ? LimbRest[i] : Leg.GetTranslation();
			const float Side = Rest.Y >= 0.0f ? 1.0f : -1.0f;
			const float Phase = Step + (((i % 4) + (Side > 0.0f ? 1 : 0)) % 2) * PI;
			const float Lift = FMath::Max(0.0f, FMath::Cos(Phase)) * 14.0f;
			Leg.SetRotation(FRotator(FMath::Sin(Phase) * 6.0f, 0, -Side * Lift).Quaternion());
			Leg.SetTranslation(Rest);
			// the leg stretches out as it reaches and draws in under the crab as it pulls
			PivotBend[LimbPivots[i]] = ArmBend(FTDBend::Sides, 46.0f, 0.8f, Phase + 0.6f, 0.8f, 0.0f, 0.32f, 0.0f);
		}
		break;
	}
	case ETDEnemyType::Piranha:
	{
		// quick beats that run down the body and grow towards the tail, the head swinging a little against them
		const float Beat = G * 17.0f;
		BodyOffset.Z = FMath::Sin(G * 4.0f) * 3.0f;
		BodyRot.Yaw = FMath::Sin(Beat - 1.6f) * 6.0f;
		FTDBend Swim = SwimBend(16.0f, 60.0f, 0.8f, Beat, 2.4f, 0.8f);
		Swim.BendSide = Trail;
		BendBody(Swim, { 0 });
		break;
	}
	case ETDEnemyType::Turtle:
	{
		// a crawl: diagonal flippers stroke together, lifting as they reach forward and pushing back while low, and the shell rocks
		// and bobs with each stroke (a positive yaw swings a left flipper backwards, so the swing runs against the lift's phase)
		const float Stroke = G * 3.0f;
		BodyOffset.Z = FMath::Abs(FMath::Sin(Stroke)) * 1.5f;
		BodyRot.Roll = FMath::Sin(Stroke) * 2.5f;
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			const FVector Rest = LimbRest[i];
			const float Side = Rest.Y >= 0.0f ? 1.0f : -1.0f;
			const bool bDiagonal = (Rest.X >= 0.0f) == (Side > 0.0f);
			const float Phase = Stroke + (bDiagonal ? 0.0f : PI);
			const float Lift = FMath::Max(0.0f, FMath::Cos(Phase)) * 13.0f;
			PivotLocal[LimbPivots[i]].SetRotation(FRotator(0, -Side * FMath::Sin(Phase) * 28.0f, -Side * Lift).Quaternion());
			// the blades are soft: the tips drag behind the stroke
			FTDBend& Blade = PivotBend[LimbPivots[i]];
			Blade = ArmBend(FTDBend::Sides, i < 2 ? 34.0f : 18.0f, 0.9f, Phase, 1.0f, -0.35f, 0.45f, UE_HALF_PI);
			Blade.BendUp = 0.12f;
		}
		break;
	}
	case ETDEnemyType::Manta:
	{
		// the wings bend in a wave that rolls out to the tips; the body lifts on each downstroke and pitches with it
		const float Flap = G * 4.2f;
		BodyOffset.Z = FMath::Sin(AnimTime * 1.1f) * 7.0f - FMath::Sin(Flap - 0.6f) * 5.0f;
		BodyRot.Pitch = FMath::Sin(Flap + 0.5f) * 3.0f;
		FTDBend Wings = ArmBend(FTDBend::Sides, 66.0f, 0.6f, Flap, 1.5f, 0.0f, 0.75f, 0.0f);
		Wings.Start = 8.0f;
		Wings.BendUp = 0.08f;
		BendBody(Wings, { 0, 1 });
		break;
	}
	case ETDEnemyType::Kraken:
	{
		// the mantle pulses like a jet (squeezes and rises, then relaxes), and the arms reach, curl and pull one after another
		const float Pulse = FMath::Sin(G * 1.5f);
		BodyOffset.Z = Pulse * 5.0f;
		BodyRot = FRotator(FMath::Sin(G * 1.5f - 0.9f) * 2.0f, FMath::Sin(G * 0.9f) * 3.0f, FMath::Sin(G * 1.2f) * 2.0f);
		BodyScale = FVector(1.0f - 0.04f * Pulse, 1.0f - 0.04f * Pulse, 1.0f + 0.05f * Pulse);
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			// neighbours are nearly half a beat apart, so the arms never move as one
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			const float Phase = G * 3.0f + i * 2.4f;
			// raised a little on average, so the bottom of the wave stops at the seabed
			PivotLocal[LimbPivots[i]].SetRotation(FRotator(KrakenArmLift + FMath::Cos(Phase) * 6.0f, LimbYaws[i] - Side * FMath::Sin(Phase) * 9.0f, 0).Quaternion());
			FTDBend& Arm = PivotBend[LimbPivots[i]];
			// the sculpted arms are straight; all of the curl is made here, long and even along the arm, so nothing folds
			Arm = ArmBend(FTDBend::Forward, 125.0f, 0.7f, Phase, 3.0f, 0.6f, 0.4f);
			// every arm sweeps back in a curl of its own, those on one side the same way round, so neighbours don't cross; the two
			// rear ones, which curl towards each other, less
			static constexpr float Curl[] = { 1.5f, 1.25f, 1.45f, 0.8f, 0.7f, 1.3f, 1.5f, 1.35f };
			Arm.BendSide = Side * Curl[i % UE_ARRAY_COUNT(Curl)];
			Arm.BendUp = 0.3f;
		}
		break;
	}
	case ETDEnemyType::SeaStar:
		// creeps along on its arms: they lift, reach and press down one after another, while it slowly turns
		BodyRot = FRotator(FMath::Sin(G * 3.0f) * 3.0f, G * 45.0f, FMath::Cos(G * 3.0f) * 3.0f);
		BodyOffset.Z = 1.5f + FMath::Sin(G * 6.0f) * 1.0f;
		PivotBend[BodyPivot] = ArmBend(FTDBend::Outward, 52.0f, 0.8f, G * 5.0f, 0.9f, 0.3f, 0.42f);
		PivotBend[BodyPivot].BendUp = 0.14f;
		break;
	case ETDEnemyType::Cuttlefish:
	{
		// it glides on the fin round its body, which ripples from front to back, while the arms trail and curl in a wave
		BodyOffset.Z = FMath::Sin(G * 3.0f) * 3.0f;
		BodyRot.Pitch = FMath::Sin(G * 3.0f + 0.7f) * 2.0f;
		FTDBend& Hem = PivotBend[BodyPivot];
		Hem.Ripple = 5.0f;
		Hem.RippleFrom = 11.0f;
		Hem.RippleWave = 0.24f;
		Hem.RipplePhase = G * 11.0f;
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			PivotLocal[LimbPivots[i]].SetRotation(FRotator(FMath::Sin(G * 4.0f + i * 0.7f) * 5.0f, FMath::Sin(G * 3.0f + i) * 7.0f, 0).Quaternion());
			PivotBend[LimbPivots[i]] = ArmBend(FTDBend::Forward, i < 8 ? 27.0f : 42.0f, 0.6f, G * 5.0f + i * 0.9f, 2.4f, 0.6f, 0.5f);
		}
		break;
	}
	case ETDEnemyType::ShockEel:
	{
		// it slithers: one S after another runs from the head to the tail, about as fast as the eel moves ahead, so the body seems to
		// glide along its own track; the head leads each curve
		const float Slither = G * 7.5f;
		BodyOffset.Z = FMath::Sin(G * 2.0f) * 1.5f;
		BodyRot.Yaw = -FMath::Sin(Slither + 0.5f) * 11.0f;
		FTDBend Swim = SwimBend(44.0f, 134.0f, 0.3f, Slither, 9.0f, 1.0f);
		Swim.BendSide = Trail;
		BendBody(Swim, { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 });
		break;
	}
	case ETDEnemyType::HorseshoeCrab:
	{
		// the domed shell glides low over its scurrying legs, the tail spine steering behind; it noses down into the sand to dig in
		const float Step = G * 14.0f;
		BodyOffset.Z = FMath::Abs(FMath::Sin(Step)) * 1.0f - 25.0f * AbilityPose;	// (the top of the dome stays out, or only a shadow would slide along)
		BodyRot = FRotator(-20.0f * FMath::Sin(PI * AbilityPose), FMath::Sin(G * 3.0f) * 3.0f, FMath::Sin(Step) * 1.5f);
		if (ShadowBlob)
		{
			// a crab in the sand casts no shadow on it
			ShadowBlob->SetRelativeScale3D(FVector(FMath::Max(0.01f, 1.0f - AbilityPose)));
		}
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			if (i == 0)
			{
				PivotLocal[LimbPivots[i]].SetRotation(FRotator(FMath::Sin(G * 2.0f) * 4.0f, FMath::Sin(G * 3.0f - 1.0f) * 12.0f + FMath::RadiansToDegrees(-Trail) * 0.5f, 0).Quaternion());
				PivotBend[LimbPivots[i]] = SwimBend(0.0f, 44.0f, 0.8f, G * 3.0f - 1.6f, 1.2f, 0.3f);
				continue;
			}
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			const float Phase = Step + (((i - 1) % 3 + (Side > 0.0f ? 1 : 0)) % 2) * PI;
			PivotLocal[LimbPivots[i]].SetRotation(FRotator(0, -Side * FMath::Sin(Phase) * 18.0f, -Side * FMath::Max(0.0f, FMath::Cos(Phase)) * 10.0f).Quaternion());
		}
		break;
	}
	case ETDEnemyType::CleanerShrimp:
	{
		// a light-footed walk on six thin legs, with the long white feelers waving to draw its customers in
		const float Step = G * 16.0f;
		BodyOffset.Z = FMath::Abs(FMath::Sin(Step * 0.5f)) * 2.0f;
		BodyRot = FRotator(FMath::Sin(G * 4.0f) * 2.5f, FMath::Sin(G * 2.3f) * 4.0f, 0);
		// the abdomen flexes up and down, the tail fan last
		FTDBend Abdomen = SwimBend(-8.0f, 34.0f, 0.8f, G * 4.0f, 1.0f, 0.0f);
		Abdomen.SwingUp = 0.28f;
		Abdomen.BendSide = Trail;
		BendBody(Abdomen, { 0 });
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			FRotator Pose = FRotator::ZeroRotator;
			if (i == 0)
			{
				continue;	// (the tail fan goes with the body)
			}
			else if (i <= 2)
			{
				Pose = FRotator(FMath::Sin(G * 3.1f + i * 1.7f) * 7.0f, FMath::Sin(G * 2.4f + i * 2.1f) * 10.0f, 0);
				PivotBend[LimbPivots[i]] = ArmBend(FTDBend::Forward, 55.0f, 0.7f, G * 4.0f + i * 1.9f, 2.6f, 0.4f, 0.35f);
			}
			else
			{
				const float Phase = Step + (((i - 3) % 3 + (Side > 0.0f ? 1 : 0)) % 2) * PI;
				Pose = FRotator(FMath::Sin(Phase) * 16.0f, 0, -Side * FMath::Max(0.0f, FMath::Cos(Phase)) * 12.0f);
			}
			PivotLocal[LimbPivots[i]].SetRotation(Pose.Quaternion());
		}
		break;
	}
	case ETDEnemyType::Parrotfish:
	{
		// rows with its side fins, the tail trailing
		BodyOffset.Z = FMath::Sin(G * 3.5f) * 2.5f;
		BodyRot.Yaw = FMath::Sin(G * 8.0f - 1.6f) * 4.0f;
		FTDBend Swim = SwimBend(8.0f, 66.0f, 0.8f, G * 8.0f, 2.2f, 0.62f);
		Swim.BendSide = Trail;
		BendBody(Swim, { 0 });
		for (int32 i = 1; i < LimbPivots.Num(); ++i)
		{
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			PivotLocal[LimbPivots[i]].SetRotation(FRotator(FMath::Cos(G * 9.0f) * 12.0f, -Side * (12.0f + FMath::Sin(G * 9.0f) * 28.0f), -Side * FMath::Sin(G * 9.0f + 1.0f) * 16.0f).Quaternion());
		}
		break;
	}
	case ETDEnemyType::Nautilus:
	{
		// rocks in the water as it jets along, arms rippling; withdrawn, arms and head pull in, then the leathery hood folds down over
		// the opening like a door, and the shell tips forward and settles
		const float PullIn = FMath::SmoothStep(0.0f, 0.7f, AbilityPose);
		const float Shut = FMath::SmoothStep(0.3f, 1.0f, AbilityPose);
		const FVector HeadInside(7.0f, 0.0f, -22.0f);	// where the head and arms tuck away, inside the shell
		const float Jet = FMath::Sin(G * 2.2f);
		BodyOffset = FVector(Jet * 3.0f, 0, FMath::Sin(G * 1.6f) * 5.0f - 10.0f * AbilityPose);
		BodyRot = FRotator(Jet * 4.0f - 10.0f * AbilityPose, 0, FMath::Sin(G * 1.3f) * 2.5f);
		if (AbilityPose > 0.5f)
		{
			BodyRot.Roll += FMath::Sin(AnimTime * 17.0f) * 1.2f;	// it rattles under the blows
		}
		for (int32 i = 0; i < LimbPivots.Num(); ++i)
		{
			FTransform& Arm = PivotLocal[LimbPivots[i]];
			if (i == 10)	// the head
			{
				Arm.SetTranslation(FMath::Lerp(LimbRest[i], HeadInside, PullIn));
				Arm.SetScale3D(FVector(1.0f - 0.62f * PullIn));
				continue;
			}
			if (i == 11)	// the hood
			{
				Arm.SetRotation(FRotator(FMath::Sin(G * 2.2f + 0.6f) * 2.0f * (1.0f - Shut) - 30.0f * Shut, 0, 0).Quaternion());
				Arm.SetTranslation(FMath::Lerp(LimbRest[i], FVector(11.8f, 0.0f, -21.6f), Shut));
				Arm.SetScale3D(FVector(1.0f - 0.12f * Shut, 1.0f + 0.32f * Shut, 1.0f));
				continue;
			}
			Arm.SetRotation(FRotator(FMath::Sin(G * 3.0f + i * 0.9f) * 7.0f, FMath::Sin(G * 2.6f + i * 1.7f) * 7.0f, 0).Quaternion());
			PivotBend[LimbPivots[i]] = ArmBend(FTDBend::Forward, 43.0f, 0.6f, G * 3.4f + i * 1.3f, 2.6f, 0.6f * (1.0f - PullIn), 0.55f * (1.0f - PullIn));
			Arm.SetTranslation(FMath::Lerp(LimbRest[i], HeadInside, 0.9f * PullIn));
			Arm.SetScale3D(FVector(1.0f - 0.88f * PullIn, 1.0f - 0.7f * PullIn, 1.0f - 0.7f * PullIn));
		}
		break;
	}
	case ETDEnemyType::Anglerfish:
	{
		// hangs in the water, tail sculling lazily under the swaying lure; it rears up and gapes as the lure flashes
		BodyOffset.Z = FMath::Sin(G * 1.5f) * 5.0f;
		BodyRot = FRotator(FMath::Sin(G * 1.5f + 0.8f) * 2.0f + 9.0f * AbilityPose, FMath::Sin(G * 4.2f - 1.6f) * 4.0f, 0);
		FTDBend Swim = SwimBend(-14.0f, 80.0f, 0.7f, G * 4.2f, 1.9f, 0.8f);
		Swim.BendSide = Trail;
		BendBody(Swim, { 0 });
		for (int32 i = 1; i < LimbPivots.Num(); ++i)
		{
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			FRotator Pose = FRotator::ZeroRotator;
			switch (i)
			{
			case 1:
			case 2:		Pose = FRotator(0, -Side * FMath::Sin(G * 5.0f) * 16.0f, -Side * FMath::Cos(G * 5.0f) * 10.0f); break;
			case 3:
				// the rod whips the lure about
				PivotBend[LimbPivots[i]] = ArmBend(FTDBend::Forward, 52.0f, 0.6f, G * 2.6f, 1.5f, 0.45f, 0.35f);
				Pose = FRotator(FMath::Sin(G * 2.2f) * 7.0f - 12.0f * AbilityPose, FMath::Sin(G * 1.7f) * 9.0f, 0);
				break;
			default:	Pose.Pitch = -3.0f - FMath::Sin(G * 1.5f) * 3.0f - 20.0f * AbilityPose; break;
			}
			// (the side fins sit where the body bends, so they are carried along)
			PivotLocal[LimbPivots[i]] = FTransform(Pose, LimbRest[i]) * (i <= 2 ? Swim.Follow(LimbRest[i]) : FTransform::Identity);
		}
		break;
	}
	case ETDEnemyType::Megalodon:
	{
		// slow heavy sweeps of the tail; a charge drives them harder, with the jaws open
		const float Beat = G * 5.0f;
		const float Drive = 1.0f + 0.5f * AbilityPose;
		BodyOffset.Z = FMath::Sin(G * 1.4f) * 4.0f - 6.0f * AbilityPose;
		BodyRot = FRotator(FMath::Sin(G * 1.4f + 0.8f) * 1.5f + 4.0f * AbilityPose, FMath::Sin(Beat - 1.4f) * 5.0f * Drive, 0);
		BodyOffset.Y = FMath::Sin(Beat + 1.6f) * 3.0f * Drive;	// the whole body swings against the tail
		FTDBend Swim = SwimBend(20.0f, 160.0f, 0.8f, Beat, 2.2f, 0.5f * Drive);
		Swim.BendSide = Trail * 0.8f;
		BendBody(Swim, { 0, 4, 5, 6 });	// (the rear body is in several sections)
		for (int32 i = 1; i <= 3 && i < LimbPivots.Num(); ++i)
		{
			const float Side = LimbRest[i].Y >= 0.0f ? 1.0f : -1.0f;
			PivotLocal[LimbPivots[i]].SetRotation((i <= 2 ? FRotator(0, -Side * 14.0f * AbilityPose, -Side * FMath::Sin(G * 1.4f) * 6.0f)
				: FRotator(-2.0f - FMath::Sin(G * 1.4f) * 2.0f - 20.0f * AbilityPose, 0, 0)).Quaternion());
		}
		break;
	}
	default:
		break;
	}
	if (StunWobble > 0.01f)
	{
		// stunned: a dizzy wobble
		BodyRot.Yaw += FMath::Sin(AnimTime * 11.0f) * 7.0f * StunWobble;
		BodyRot.Roll += FMath::Sin(AnimTime * 7.0f) * 5.0f * StunWobble;
	}
	PivotLocal[BodyPivot] = FTransform(BodyRot.Quaternion(), BodyBase + BodyOffset, BodyScale);

	UpdateVisuals();
}

void ATDEnemy::TickGround(float DeltaTime)
{
	if (!Grid)
	{
		return;
	}

	float Move = GetCurrentSpeed() * TD::TileSize * DeltaTime;
	for (int32 Guard = 0; Move > 0.0f && Guard < 8; ++Guard)
	{
		const FVector Target = TD::CellToWorld(NextCell);
		const float Remaining = FVector::Dist2D(PathPos, Target);
		if (Move < Remaining)
		{
			PathPos += (Target - PathPos).GetSafeNormal2D() * Move;
			break;
		}

		// arrived at the next tile: pick a new one from the current field
		PathPos = Target;
		Move -= Remaining;
		if (NextCell != CurrentCell)
		{
			MoveDir = NextCell - CurrentCell;
		}
		CurrentCell = NextCell;

		if (CurrentCell == TD::GoalCell(Lane))
		{
			ReachGoal();
			return;
		}

		FIntPoint Step;
		if (!Grid->GetNextStep(CurrentCell, MoveDir, Step, Lane))
		{
			break;	// no route (placement rules should prevent this); wait in place
		}
		NextCell = Step;
	}

	// visual position: path position plus a sideways offset, smoothed through turns
	const FIntPoint Heading = (NextCell != CurrentCell) ? (NextCell - CurrentCell) : MoveDir;
	const FVector Forward = TD::GridDirToWorld(Heading);
	const FVector Side(-Forward.Y, Forward.X, 0.0f);
	const FVector Desired = PathPos + Side * Lateral;
	VisualLocation = FMath::VInterpTo(VisualLocation, Desired, DeltaTime, 10.0f);
	const float OldYaw = VisualRotation.Yaw;
	VisualRotation = FMath::RInterpTo(VisualRotation, Forward.Rotation(), DeltaTime, GetDef().bBoss ? 4.5f : 8.0f);	// something that big swings round, it doesn't snap

	// lean into the turn: swimmers bank harder than crawlers
	const bool bSwimmer = Type == ETDEnemyType::Piranha || Type == ETDEnemyType::Cuttlefish || Type == ETDEnemyType::ShockEel
		|| Type == ETDEnemyType::Parrotfish || Type == ETDEnemyType::Anglerfish || Type == ETDEnemyType::Megalodon;
	const float TurnRate = DeltaTime > 0.0f ? FMath::FindDeltaAngleDegrees(OldYaw, VisualRotation.Yaw) / DeltaTime : 0.0f;
	const float MaxBank = bSwimmer ? 20.0f : 8.0f;
	Bank = FMath::FInterpTo(Bank, FMath::Clamp(TurnRate * (bSwimmer ? 0.09f : 0.04f), -MaxBank, MaxBank), DeltaTime, 8.0f);
}

void ATDEnemy::TickFlying(float DeltaTime)
{
	const FVector Goal = TD::CellToWorld(TD::GoalCell(Lane));
	const float Move = GetCurrentSpeed() * TD::TileSize * DeltaTime;
	const FVector ToGoal = Goal - PathPos;
	const float Remaining = ToGoal.Size2D();
	if (Remaining <= Move)
	{
		ReachGoal();
		return;
	}

	const FVector Dir = ToGoal.GetSafeNormal2D();
	PathPos += Dir * Move;
	CurrentCell = TD::WorldToCell(PathPos);
	NextCell = CurrentCell;

	const FVector Side(-Dir.Y, Dir.X, 0.0f);
	VisualLocation = PathPos + Side * Lateral;
	VisualRotation = Dir.Rotation();
}

void ATDEnemy::TickAbility(float DeltaTime)
{
	if (Type == ETDEnemyType::Anglerfish)
	{
		// the lure: a flash that lulls the towers around it, then a slow fade
		AbilityPose = FMath::Max(0.0f, AbilityPose - DeltaTime / 1.2f);
		AbilityTime -= DeltaTime;
		if (AbilityTime <= 0.0f)
		{
			AbilityTime = LullEvery;
			AbilityPose = 1.0f;
			if (ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>())
			{
				GameMode->LullTowers(this);
			}
		}
		return;
	}

	float OffSeconds = 0.0f, OnSeconds = 0.0f;
	switch (Type)
	{
	case ETDEnemyType::HorseshoeCrab:	OffSeconds = BurrowEvery; OnSeconds = BurrowSeconds; break;
	case ETDEnemyType::Nautilus:		OffSeconds = WithdrawEvery; OnSeconds = WithdrawSeconds; break;
	case ETDEnemyType::Megalodon:		OffSeconds = FMath::Lerp(ChargeEveryHurt, ChargeEvery, MaxHealth > 0.0f ? Health / MaxHealth : 1.0f); OnSeconds = ChargeSeconds; break;
	default:							return;
	}

	AbilityTime -= DeltaTime;
	const FVector Ground(VisualLocation.X, VisualLocation.Y, 6.0f);
	const FLinearColor Sand(0.78f, 0.68f, 0.5f);
	if (AbilityTime <= 0.0f)
	{
		bAbilityOn = !bAbilityOn;
		AbilityTime = bAbilityOn ? OnSeconds : OffSeconds;
		if (Type == ETDEnemyType::HorseshoeCrab)
		{
			ATDFx::SpawnSplash(GetWorld(), Ground, Sand, 0.7f);
		}
		else if (bAbilityOn && Type == ETDEnemyType::Nautilus)
		{
			ATDFx::SpawnBurst(GetWorld(), GetAimLocation(), 60.0f, FLinearColor(1.0f, 0.85f, 0.65f));
			TDAudio::Play(this, ETDSound::ShellShut);
		}
		else if (bAbilityOn && Type == ETDEnemyType::Megalodon)
		{
			ATDFx::SpawnBurst(GetWorld(), GetAimLocation() - VisualRotation.Vector() * 90.0f, 55.0f, FLinearColor(0.8f, 0.95f, 1.0f));
			TDAudio::Play(this, ETDSound::Charge);
		}
	}
	AbilityPose = FMath::FInterpConstantTo(AbilityPose, bAbilityOn ? 1.0f : 0.0f, DeltaTime, 3.5f);

	// puffs of sand trail a buried crab, so the eye can follow it
	if (IsBuried())
	{
		DigPuffTime -= DeltaTime;
		if (DigPuffTime <= 0.0f)
		{
			DigPuffTime = 0.4f;
			ATDFx::SpawnSplash(GetWorld(), Ground, Sand, 0.35f);
		}
	}
}

void ATDEnemy::TickHealing(float DeltaTime)
{
	if (HealRate <= 0.0f || Health >= MaxHealth || HealedShare >= HealLimit)
	{
		return;
	}
	// a sea star heals no further than its last split, or it would split there again
	const float Cap = SplitsLeft > 1 && SplitHealth > 0.0f ? FMath::Min(MaxHealth, FMath::CeilToFloat(Health / SplitHealth) * SplitHealth) : MaxHealth;
	const float Before = Health;
	Health = FMath::Max(Health, FMath::Min(Cap, Health + MaxHealth * HealRate * DeltaTime));
	HealedShare += (Health - Before) / MaxHealth;
}

void ATDEnemy::ReachGoal()
{
	bFinished = true;
	if (ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>())
	{
		GameMode->OnEnemyLeaked(this);
	}
	else
	{
		Destroy();
	}
}

// ---------------------------------------------------------------------------------------------
// Info
// ---------------------------------------------------------------------------------------------

FString ATDEnemy::GetDisplayName() const
{
	FString Name = bSplitCopy ? FString::Printf(TEXT("Small %s"), GetDef().Name) : FString(GetDef().Name);
	if (Mods & TDMod::Shielded)	Name = TEXT("Shielded ") + Name;
	if (Mods & TDMod::Fast)		Name = TEXT("Fast ") + Name;
	if (Mods & TDMod::Elite)	Name = TEXT("Elite ") + Name;
	if (Mods & TDMod::Titan)	Name = TEXT("Abyssal ") + Name;
	return Name;
}

void ATDEnemy::ApplyModifiers(uint8 InMods)
{
	Mods = InMods;
	USceneComponent* Root = GetRootComponent();

	auto Glow = [this, Root](ETDShape Shape, const FVector& Loc, const FVector& Size, const FLinearColor& Color, float Opacity)
	{
		UStaticMeshComponent* Comp = TD::AddShape(this, Root, Shape, Loc, Size, Color, FRotator::ZeroRotator, TD::SharedFxMaterial(Color, Opacity));
		Comp->SetCastShadow(false);
		return Comp;
	};

	if (Mods & TDMod::Elite)
	{
		// mini-boss: much tougher, bigger, gold-ringed and crowned
		MaxHealth *= 6.0f;
		Health = MaxHealth;
		SplitHealth = SplitsLeft > 0 ? MaxHealth / SplitsLeft : 0.0f;
		SetActorScale3D(GetActorScale3D() * 1.5f);
		Glow(ETDShape::Cylinder, FVector(0, 0, 2), FVector(90, 90, 0.5f), FLinearColor(1.0f, 0.75f, 0.2f), 0.45f);
		for (int32 i = 0; i < 3; ++i)
		{
			const FVector Spot = FRotator(0, i * 120.0f, 0).RotateVector(FVector(9, 0, 0));
			UStaticMeshComponent* Spike = TD::AddShape(this, Root, ETDShape::Cone, Spot + FVector(0, 0, GetBarHeight() / GetActorScale3D().Z - 4.0f), FVector(8, 8, 14), FLinearColor(1.0f, 0.78f, 0.2f));
			Spike->SetCastShadow(false);
		}
	}
	if (Mods & TDMod::Titan)
	{
		// final boss: several times the health (TitanHealthFactor) behind a shield of 5% of that, heavier armor, resists slows and bleed, immune to stuns,
		// and enrages below half health. Leaking it costs every remaining life.
		// the wave pressure factor keeps regular waves up with the towers; the titan is tuned on its own
		MaxHealth *= TitanHealthFactor / TD::WavePressure(Wave);
		Health = MaxHealth;
		MaxShield = MaxHealth * TitanShieldFraction;
		Shield = MaxShield;
		SpeedMultiplier *= 0.8f;
		SetActorScale3D(GetActorScale3D() * 2.0f);
		Glow(ETDShape::Cylinder, FVector(0, 0, 2), FVector(110, 110, 0.5f), FLinearColor(0.9f, 0.1f, 0.25f), 0.5f);
		const float D = (GetBarHeight() / GetActorScale3D().Z + 10.0f) * 1.2f;
		ShieldBubble = Glow(ETDShape::Sphere, FVector(0, 0, D * 0.4f), FVector(D, D, D * 0.9f), FLinearColor(0.75f, 0.2f, 0.9f), 0.3f);
		for (int32 i = 0; i < 5; ++i)
		{
			const FVector Spot = FRotator(0, i * 72.0f, 0).RotateVector(FVector(11, 0, 0));
			UStaticMeshComponent* Spike = TD::AddShape(this, Root, ETDShape::Cone, Spot + FVector(0, 0, GetBarHeight() / GetActorScale3D().Z - 4.0f), FVector(8, 8, 18), FLinearColor(0.85f, 0.1f, 0.2f));
			Spike->SetCastShadow(false);
		}
	}
	if (Mods & TDMod::Fast)
	{
		SpeedMultiplier *= 1.45f;
		Glow(ETDShape::Cylinder, FVector(0, 0, 2.5f), FVector(64, 64, 0.5f), FLinearColor(1.0f, 0.95f, 0.3f), 0.4f);
	}
	if (Mods & TDMod::Shielded)
	{
		MaxShield = MaxHealth * ShieldedShieldFraction;
		Shield = MaxShield;
		const float D = (GetBarHeight() / GetActorScale3D().Z + 10.0f) * 1.2f;
		ShieldBubble = Glow(ETDShape::Sphere, FVector(0, 0, D * 0.4f), FVector(D, D, D * 0.9f), FLinearColor(0.4f, 0.85f, 1.0f), 0.28f);
	}
	UpdateVisuals();
}

int32 ATDEnemy::GetReward() const
{
	return GetDef().Reward * (IsTitan() ? 25 : IsElite() ? 5 : 1);
}

float ATDEnemy::GetDropChance() const
{
	// elites have an even chance of an item
	return (GetDef().DropChance + (IsElite() ? 0.5f : 0.0f) + (IsTitan() ? 4.0f : 0.0f)) * TD::DropRateScale;
}

float ATDEnemy::GetBaseArmor() const
{
	const float Armor = GetDef().Armor + GetDef().ArmorGain * FMath::Max(0, Wave - 1) + TD::EndlessArmorBonus(Wave) + (IsTitan() ? TitanArmorBonus : 0.0f);
	// Armored Tide (mutator)
	return Armor > 0.0f ? Armor * TD::Run().ArmorScale() : Armor;
}

float ATDEnemy::GetGoalDistance() const
{
	if (IsFlying() || !Grid)
	{
		return FVector::Dist2D(PathPos, TD::CellToWorld(TD::GoalCell(Lane))) / TD::TileSize;
	}

	const int32 Steps = Grid->GetDistance(NextCell, Lane);
	const float ToNext = FVector::Dist2D(PathPos, TD::CellToWorld(NextCell)) / TD::TileSize;
	return (Steps >= 0 ? Steps : 999) + ToNext;
}

FVector ATDEnemy::GetAimLocation() const
{
	switch (Type)
	{
	case ETDEnemyType::Kraken:	return GetActorLocation() + FVector(0, 0, 70);
	case ETDEnemyType::Turtle:	return GetActorLocation() + FVector(0, 0, 22);
	default:					return PivotInActor.IsValidIndex(BodyPivot) ? GetRootComponent()->GetComponentTransform().TransformPosition(PivotInActor[BodyPivot].GetTranslation()) : GetActorLocation();
	}
}

float ATDEnemy::GetBarHeight() const
{
	const float Scale = GetActorScale3D().Z;
	switch (Type)
	{
	case ETDEnemyType::Crab:	return 55.0f * Scale;
	case ETDEnemyType::Piranha:	return 60.0f * Scale;
	case ETDEnemyType::Turtle:	return 70.0f * Scale;
	case ETDEnemyType::Manta:	return (FlyHeight + 40.0f) * Scale;
	case ETDEnemyType::Kraken:	return 175.0f * Scale;
	case ETDEnemyType::Parrotfish:	return 68.0f * Scale;
	case ETDEnemyType::Nautilus:	return 135.0f * Scale;
	case ETDEnemyType::Anglerfish:	return 130.0f * Scale;
	case ETDEnemyType::Megalodon:	return 125.0f * Scale;
	default:					return 60.0f * Scale;
	}
}

void ATDEnemy::GetStatuses(TArray<ETDStatus>& OutStatuses) const
{
	OutStatuses.Reset();
	if (SlowTime > 0.0f || AuraSlow < 1.0f)
	{
		OutStatuses.Add(ETDStatus::Slow);
	}
	if (Dots.Has(ETDDot::Poison))
	{
		OutStatuses.Add(ETDStatus::Poison);
	}
	if (Dots.Has(ETDDot::Bleed))
	{
		OutStatuses.Add(ETDStatus::Bleed);
	}
	if (StunTime > 0.0f)
	{
		OutStatuses.Add(ETDStatus::Stun);
	}
	if (ArmorAura.Up > 0.0f)
	{
		OutStatuses.Add(ETDStatus::ArmorUp);
	}
	if (ArmorAura.Down < 0.0f)
	{
		OutStatuses.Add(ETDStatus::ArmorDown);
	}
	if (HealRate > 0.0f && Health < MaxHealth && HealedShare < HealLimit)
	{
		OutStatuses.Add(ETDStatus::Healing);
	}
	if (IsWithdrawn())
	{
		OutStatuses.Add(ETDStatus::Withdrawn);
	}
}

float ATDEnemy::GetStatusTime(ETDStatus Status) const
{
	switch (Status)
	{
	case ETDStatus::Slow:	return FMath::Max(0.0f, SlowTime);
	case ETDStatus::Stun:	return FMath::Max(0.0f, StunTime);
	case ETDStatus::Poison:	return Dots.LongestRemaining(ETDDot::Poison);
	case ETDStatus::Bleed:	return Dots.LongestRemaining(ETDDot::Bleed);
	case ETDStatus::Withdrawn:	return IsWithdrawn() ? FMath::Max(0.0f, AbilityTime) : 0.0f;
	default:				return 0.0f;
	}
}

// ---------------------------------------------------------------------------------------------
// Combat
// ---------------------------------------------------------------------------------------------

void ATDEnemy::DeliverHit(ATDEnemy* Target, const FTDHit& Hit)
{
	if (!Target || !Target->IsAlive())
	{
		return;
	}

	UWorld* World = Target->GetWorld();
	const FVector At = Target->GetActorLocation();
	const bool bAir = Target->IsFlying();
	Target->ApplyHit(Hit);

	// Miasma: a poison cloud stays where the spine hit
	if (Hit.CloudSeconds > 0.0f && !Hit.bSecondary && !bAir && World)
	{
		ATDVenomCloud::Spawn(World, At, TD::TileSize, Hit.PoisonPerTick, Hit.PoisonDuration, Hit.CloudSeconds, Hit.Source.Get());
	}

	// Tear of the Moon: a critical hit arcs to the nearest other creature for half the damage
	const ATDGameMode* ArcMode = (Hit.bArcOnCrit && Hit.bCrit && !Hit.bSecondary && World) ? World->GetAuthGameMode<ATDGameMode>() : nullptr;
	if (ArcMode)
	{
		ATDEnemy* Nearest = nullptr;
		float Best = TD::TearArcRange * TD::TileSize;
		for (ATDEnemy* Other : ArcMode->GetEnemies())
		{
			if (Other && Other != Target && Other->IsTargetable())
			{
				const float Distance = FVector::Dist2D(Other->GetActorLocation(), At);
				if (Distance <= Best)
				{
					Best = Distance;
					Nearest = Other;
				}
			}
		}
		if (Nearest)
		{
			FTDHit Arc = Hit;
			Arc.Damage *= TD::TearArcShare;
			Arc.bSecondary = true;
			Arc.bArcOnCrit = false;
			ATDFx::SpawnBolt(World, { At + FVector(0, 0, 40), Nearest->GetAimLocation() }, FLinearColor(0.75f, 0.88f, 1.0f));
			Nearest->ApplyHit(Arc);
		}
	}

	if (Hit.bSecondary || (Hit.SplashRadius <= 0.0f && Hit.ChainExtra <= 0))
	{
		return;
	}

	const ATDGameMode* GameMode = World ? World->GetAuthGameMode<ATDGameMode>() : nullptr;
	if (!GameMode)
	{
		return;
	}

	// gather first: secondary hits may kill and remove enemies from the list
	TArray<ATDEnemy*> SplashTargets;
	TArray<TPair<float, ATDEnemy*>> ChainCandidates;
	for (ATDEnemy* Other : GameMode->GetEnemies())
	{
		if (!Other || Other == Target || !Other->IsTargetable())
		{
			continue;
		}
		const float Distance = FVector::Dist2D(Other->GetActorLocation(), At);
		if (Hit.SplashRadius > 0.0f && Other->IsFlying() == bAir && Distance <= Hit.SplashRadius * TD::TileSize)
		{
			SplashTargets.Add(Other);
		}
		else if (Hit.ChainExtra > 0 && Distance <= 1.6f * TD::TileSize)
		{
			ChainCandidates.Add(TPair<float, ATDEnemy*>(Distance, Other));
		}
	}

	FTDHit Secondary = Hit;
	Secondary.bSecondary = true;
	Secondary.XpScale = Hit.XpScale * TD::XpScaleSecondary;
	Secondary.SplashRadius = 0.0f;
	Secondary.ChainExtra = 0;

	if (SplashTargets.Num() > 0)
	{
		FTDHit Splash = Secondary;
		Splash.Damage *= Hit.SplashFraction;
		for (ATDEnemy* Other : SplashTargets)
		{
			Other->ApplyHit(Splash);
		}
	}

	if (ChainCandidates.Num() > 0)
	{
		ChainCandidates.Sort([](const TPair<float, ATDEnemy*>& A, const TPair<float, ATDEnemy*>& B) { return A.Key < B.Key; });
		FTDHit Chain = Secondary;
		Chain.Damage *= Hit.ChainFraction;
		for (int32 i = 0; i < FMath::Min(Hit.ChainExtra, ChainCandidates.Num()); ++i)
		{
			ChainCandidates[i].Value->ApplyHit(Chain);
		}
	}
}

void ATDEnemy::StartDying()
{
	if (bDying)
	{
		return;
	}
	bDying = true;
	bFinished = true;
	DyingTime = 0.0f;
	DeathLocation = VisualLocation;
	DeathRotation = VisualRotation + FRotator(0, 0, Bank);
	DeathBody = PivotLocal[BodyPivot];
	// the limbs as they were mid-stride, which the death pose blends out of instead of snapping
	DeathLimbs.Reset();
	for (const int32 Limb : LimbPivots)
	{
		DeathLimbs.Add(PivotLocal[Limb]);
	}
	DeathBends = PivotBend;
	FlinchTime = 0.0f;
	if (ShieldBubble)
	{
		ShieldBubble->DestroyComponent();
		ShieldBubble = nullptr;
	}
	// a little puff of sand where a crawler hits the seabed
	if (!IsFlying())
	{
		ATDFx::SpawnSplash(GetWorld(), FVector(VisualLocation.X, VisualLocation.Y, 6.0f), FLinearColor(0.78f, 0.68f, 0.5f), 0.6f);
	}
	SetActorTickEnabled(true);
}

void ATDEnemy::TickDying(float DeltaTime)
{
	DyingTime += DeltaTime;
	const float Alpha = DyingTime / TD::DeathSeconds;
	const TD::FTDDeathPose Pose = TD::DeathPose(Alpha, IsFlying());
	// the whole creature spirals, hops and sinks; the kraken is tall, so it sinks further to be gone by the end
	const float SinkScale = (Type == ETDEnemyType::Kraken ? 2.6f : (GetDef().bBoss ? 2.2f : 1.0f)) * GetActorScale3D().Z;
	VisualLocation = DeathLocation + FVector(0, 0, Pose.Hop - Pose.Sink * SinkScale);
	VisualRotation = DeathRotation + FRotator(0, Pose.Spin, 0);
	// the body rolls over about its own middle (not the ground under it), so it flips in place instead of swinging into the floor;
	// a swimmer (the manta) also falls from the height it swims at
	const float CenterAbovePivot = Type == ETDEnemyType::Turtle ? 16.0f : (Type == ETDEnemyType::Kraken ? 74.0f : 0.0f);
	const FVector Center = DeathBody.GetTranslation() + FVector(0, 0, CenterAbovePivot);
	const FQuat Roll(FVector::XAxisVector, FMath::DegreesToRadians(Pose.Roll));
	const FVector Fall(0, 0, IsFlying() ? -Pose.Drop * BodyBase.Z : 0.0f);
	PivotLocal[BodyPivot] = FTransform(Roll * DeathBody.GetRotation(), Center + Roll.RotateVector(DeathBody.GetTranslation() - Center) + Fall, DeathBody.GetScale3D());
	const float Bulge = 1.0f + (1.0f - Pose.Squash) * 0.6f;
	VisualScale = FVector(Pose.Scale * Bulge, Pose.Scale * Bulge, Pose.Scale * Pose.Squash);

	// limbs: a fading twitch, while they curl up (crawlers) or go slack (swimmers)
	const float Twitch = FMath::Exp(-DyingTime * 5.0f);
	const float L = Pose.Limp;
	for (int32 i = 0; i < DeathBends.Num(); ++i)
	{
		// one last spasm runs down body and arms and dies away, leaving them slack
		FTDBend& Bend = PivotBend[i];
		Bend = DeathBends[i];
		const float Fade = FMath::Exp(-DyingTime * 3.0f);
		Bend.Phase += DyingTime * 16.0f;
		Bend.RipplePhase += DyingTime * 16.0f;
		Bend.SwingSide *= Fade;
		Bend.SwingUp *= Fade;
		Bend.Ripple *= Fade;
		if (Type == ETDEnemyType::Kraken && i != BodyPivot)
		{
			// the arms curl up
			Bend.BendSide += FMath::Sign(Bend.BendSide) * 1.2f * L;
		}
		else if (Type == ETDEnemyType::Manta || Type == ETDEnemyType::SeaStar)
		{
			// wings and arms droop
			Bend.BendUp -= 0.5f * L;
		}
	}
	for (int32 i = 0; i < LimbPivots.Num(); ++i)
	{
		FTransform& Limb = PivotLocal[LimbPivots[i]];
		const float Jerk = FMath::Sin(DyingTime * 34.0f + i * 1.9f) * Twitch;
		const float Side = Limb.GetTranslation().Y >= 0.0f ? 1.0f : -1.0f;
		switch (Type)
		{
		case ETDEnemyType::Crab:
		case ETDEnemyType::Turtle:
			// legs fold in over the belly, kicking feebly
			Limb.SetRotation(FRotator(Jerk * 16.0f, 0, Side * L * 40.0f).Quaternion());
			break;
		case ETDEnemyType::Kraken:
			// arms curl in under the mantle
			Limb.SetRotation(FRotator(-12.0f * L + Jerk * 8.0f, LimbYaws[i], 0).Quaternion());
			break;
		case ETDEnemyType::Cuttlefish:
			// arms splay and go still
			Limb.SetRotation(FRotator(-12.0f * L, (i - LimbPivots.Num() * 0.5f) * 4.0f * L + Jerk * 10.0f, 0).Quaternion());
			break;
		case ETDEnemyType::HorseshoeCrab:
		case ETDEnemyType::CleanerShrimp:
			// the legs fold in, and the tail (and the shrimp's feelers) droop
			if (i == 0 && Type == ETDEnemyType::CleanerShrimp)
			{
				break;	// (bends with the body)
			}
			Limb.SetRotation((i == 0 || (Type == ETDEnemyType::CleanerShrimp && i <= 2) ? FRotator(-22.0f * L + Jerk * 14.0f, 0, 0) : FRotator(Jerk * 16.0f, 0, Side * L * 40.0f)).Quaternion());
			break;
		case ETDEnemyType::Parrotfish:
		case ETDEnemyType::Megalodon:
		case ETDEnemyType::Anglerfish:
			// the fins go slack, the lure droops and the jaw falls open (the tail bends with the body)
			if (i >= 1 && i <= 4 && !(Type == ETDEnemyType::Megalodon && i == 4))
			{
				Limb.SetRotation((i <= 2 ? FRotator(0, 0, Side * (24.0f * L + Jerk * 12.0f)) : FRotator(-24.0f * L + Jerk * 6.0f, 0, 0)).Quaternion());
			}
			break;
		case ETDEnemyType::Nautilus:
			// the arms spill out and hang
			Limb.SetRotation((i < 10 ? FRotator(-38.0f * L + Jerk * 10.0f, Side * 14.0f * L, 0) : FRotator(i == 11 ? -8.0f * L : 0.0f, 0, 0)).Quaternion());
			Limb.SetTranslation(LimbRest[i]);
			Limb.SetScale3D(FVector::OneVector);
			break;
		default:
			break;
		}
		// ease out of the stride the creature died in over the first few frames
		if (DeathLimbs.IsValidIndex(i))
		{
			const float Blend = FMath::SmoothStep(0.0f, DeathLimbBlendSeconds, DyingTime);
			const FTransform& From = DeathLimbs[i];
			Limb.SetRotation(FQuat::Slerp(From.GetRotation(), Limb.GetRotation(), Blend));
			Limb.SetTranslation(FMath::Lerp(From.GetTranslation(), Limb.GetTranslation(), Blend));
		}
	}
	UpdateVisuals();
	if (Alpha >= 1.0f)
	{
		Destroy();
	}
}

void ATDEnemy::ApplyHit(const FTDHit& Hit)
{
	if (!IsTargetable())
	{
		return;	// (a buried Horseshoe Crab: the shot hits only sand)
	}
	// hits never recolor the creature (no hit or crit flash, by request)
	TDAudio::Play(this, ETDSound::Hit, 0.5f);

	float Damage = TD::ComputeHitDamage(Hit.Damage, Hit.DamageType, GetDef().ArmorType, GetArmor(), Hit.ArmorPierce, Hit.bIgnoreArmor, Hit.ArmoredBonus);
	Damage *= TD::ConditionalDamageMultiplier(Hit, GetDef().bBoss || IsElite(), IsFlying(), MaxHealth > 0.0f ? Health / MaxHealth : 1.0f);

	// Ripper sawfish: checked before this hit's own bleed lands, so the first tooth sets it up
	if (Hit.BleedingBonus > 0.0f && Dots.Has(ETDDot::Bleed))
	{
		Damage *= 1.0f + Hit.BleedingBonus;
	}

	ATDTower* Source = Hit.Source.Get();

	// advanced forms: marks and damage taken from earlier hits count first, then this hit leaves its own
	Damage *= 1.0f + GetDamageTakenBonus();
	if (!Hit.bCrit && CritMarkTime > 0.0f && FMath::FRand() < TD::CritMarkChance)
	{
		Damage *= Hit.CritMultiplier;	// Crystal Jelly's mark: hits against it crit more often
	}
	if (Hit.FirstHitMultiplier > 0.0f && Source && !Hit.bSecondary)
	{
		// Sniper Spout: the first jet from this tower to reach this creature
		const uint32 SourceId = Source->GetUniqueID();
		if (!FirstHitBy.Contains(SourceId))
		{
			FirstHitBy.Add(SourceId);
			Damage *= Hit.FirstHitMultiplier;
		}
	}
	if (Hit.VulnerableStep > 0.0f)
	{
		VulnerableBonus = FMath::Min(TD::CrossfireCap, VulnerableBonus + Hit.VulnerableStep);
		VulnerableTime = TD::CrossfireSeconds;
	}
	StaticTime = FMath::Max(StaticTime, Hit.StaticTime);
	CritMarkTime = FMath::Max(CritMarkTime, Hit.CritMarkTime);
	if (Hit.ArmorShred > 0.0f)
	{
		ArmorShred = FMath::Min(TD::ShellBreakerCap, ArmorShred + Hit.ArmorShred);
	}
	if (Hit.PinSeconds > 0.0f && !IsFlying())
	{
		// Harpoon Spearer: pinned in place, each crawler at most once every few seconds
		const double Now = GetWorld()->GetTimeSeconds();
		if (Now >= PinReadyAt)
		{
			ApplyStun(Hit.PinSeconds);
			PinReadyAt = Now + TD::PinCooldown;
		}
	}

	if (Hit.PoisonPerTick > 0.0f && Hit.PoisonDuration > 0.0f)
	{
		AddDot(ETDDot::Poison, Hit.PoisonPerTick, Hit.PoisonDuration, Source, Hit.PoisonStacks);
	}
	if (Hit.BleedPercent > 0.0f && Hit.BleedDuration > 0.0f)
	{
		ApplyBleed(Hit.BleedPercent, Hit.BleedDuration, Source);
	}
	if (Hit.SlowDuration > 0.0f && Hit.SlowFactor < 1.0f)
	{
		ApplySlow(Hit.SlowFactor, Hit.SlowDuration);
	}
	if (Hit.StunChance > 0.0f && FMath::FRand() < Hit.StunChance)
	{
		ApplyStun(Hit.StunDuration);
	}
	// Abyssal Anchor: holds a crawler in place, each creature at most once every few seconds
	if (Hit.bAnchor && !IsFlying())
	{
		const double Now = GetWorld()->GetTimeSeconds();
		if (TD::AnchorReady(Now, AnchorReadyAt))
		{
			ApplyStun(TD::AnchorHold);
			AnchorReadyAt = Now + TD::AnchorCooldown;
		}
	}

	DealDamage(Damage, Source, Hit.XpScale);
}

void ATDEnemy::DealDamage(float Amount, ATDTower* Source, float XpScale)
{
	if (!IsAlive() || Amount <= 0.0f)
	{
		return;
	}
	if (IsWithdrawn())
	{
		Amount *= WithdrawDamage;
	}

	// a shield soaks damage first and pops when empty
	if (Shield > 0.0f)
	{
		const float Absorbed = FMath::Min(Shield, Amount);
		Shield -= Absorbed;
		Amount -= Absorbed;
		if (Source)
		{
			Source->OnDamageDealt(Absorbed, XpScale);
		}
		if (Shield <= 0.0f && ShieldBubble)
		{
			ShieldBubble->DestroyComponent();
			ShieldBubble = nullptr;
			ATDFx::SpawnSplash(GetWorld(), GetAimLocation(), FLinearColor(0.5f, 0.9f, 1.0f), 0.8f);
			TDAudio::Play(this, ETDSound::ShieldPop);
		}
		if (Amount <= 0.0f)
		{
			return;
		}
	}

	const float OldHealth = Health;
	const float Dealt = FMath::Min(Amount, Health);
	Health -= Amount;
	// a big hit (a good share of max health) makes it flinch
	if (Health > 0.0f && MaxHealth > 0.0f && Dealt >= MaxHealth * TD::FlinchHealthShare)
	{
		FlinchTime = TD::FlinchSeconds;
	}
	if (Source)
	{
		Source->OnDamageDealt(Dealt, XpScale);
	}

	ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();

	// sea star: spawn a smaller copy every time health crosses a split threshold (original rule)
	if (GameMode && TD::CrossesSplitThreshold(OldHealth, Health, SplitHealth, SplitsLeft))
	{
		GameMode->SpawnSplit(this);
		TDAudio::Play(this, ETDSound::Split, 0.7f);
	}

	if (Health <= 0.0f)
	{
		Health = 0.0f;
		bFinished = true;
		SpreadBlackTide();
		SpreadOnDeath();
		if (GameMode)
		{
			GameMode->OnEnemyKilled(this, Source);
		}
		else
		{
			Destroy();
		}
	}
}

void ATDEnemy::SpreadBlackTide()
{
	const ATDGameMode* GameMode = GetWorld() ? GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr;
	if (!GameMode)
	{
		return;
	}
	for (const FTDDotSet::FEntry& Entry : Dots.Entries)
	{
		const TWeakObjectPtr<ATDTower>* SourcePtr = DotSources.Find(Entry.SourceId);
		ATDTower* Source = SourcePtr ? SourcePtr->Get() : nullptr;
		if (!Source || !Source->HasUnique(ETDUnique::BlackTide) || Entry.Remaining <= 0.0f)
		{
			continue;
		}
		ATDEnemy* Nearest = nullptr;
		float Best = TD::BlackTideRange * TD::TileSize;
		for (ATDEnemy* Other : GameMode->GetEnemies())
		{
			if (Other && Other != this && Other->IsAlive())
			{
				const float Distance = FVector::Dist2D(Other->GetActorLocation(), GetActorLocation());
				if (Distance <= Best)
				{
					Best = Distance;
					Nearest = Other;
				}
			}
		}
		if (Nearest)
		{
			Nearest->AddDot(Entry.Kind, Entry.Amount, Entry.Remaining, Source);
		}
	}
}

void ATDEnemy::ApplyPoison(float DamagePerTick, float Duration, ATDTower* Source)
{
	AddDot(ETDDot::Poison, DamagePerTick, Duration, Source);
}

void ATDEnemy::ApplyBurnAura(float Share, ATDTower* Source)
{
	if (Share > BurnShare)
	{
		BurnShare = Share;
		BurnSource = Source;
	}
}

float ATDEnemy::GetDamageTakenBonus() const
{
	float Bonus = VulnerableBonus + (StaticTime > 0.0f ? TD::StaticFieldBonus : 0.0f) + ((bMethane && IsSlowed()) ? TD::MethaneBonus : 0.0f);
	// Fingernail Jelly: while its poison lasts, every tower's hits land harder
	for (const FTDDotSet::FEntry& Entry : Dots.Entries)
	{
		const TWeakObjectPtr<ATDTower>* SourcePtr = Entry.Kind == ETDDot::Poison && Entry.Remaining > 0.0f ? DotSources.Find(Entry.SourceId) : nullptr;
		const ATDTower* Source = SourcePtr ? SourcePtr->Get() : nullptr;
		if (Source && Source->GetAdv() == ETDAdvForm::FingernailJelly)
		{
			Bonus += TD::FingernailBonus;
			break;
		}
	}
	return Bonus;
}

void ATDEnemy::Knockback(float Tiles)
{
	// (the Abyssal Kraken can't be moved, as it can't be stunned)
	const double Now = GetWorld()->GetTimeSeconds();
	if (IsFlying() || IsTitan() || !IsTargetable() || !Grid || Now < KnockbackReadyAt)
	{
		return;
	}
	KnockbackReadyAt = Now + TD::KnockbackCooldown;
	// back along the way it came, but no further than the middle of the tile it's leaving, so it stays on its route
	const FVector Back = TD::CellToWorld(CurrentCell) - PathPos;
	PathPos += Back.GetClampedToMaxSize2D(Tiles * TD::TileSize);
}

void ATDEnemy::SpreadOnDeath()
{
	const ATDGameMode* GameMode = GetWorld() ? GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr;
	if (!GameMode)
	{
		return;
	}
	for (const FTDDotSet::FEntry& Entry : Dots.Entries)
	{
		const TWeakObjectPtr<ATDTower>* SourcePtr = DotSources.Find(Entry.SourceId);
		ATDTower* Source = SourcePtr ? SourcePtr->Get() : nullptr;
		if (!Source || Entry.Remaining <= 0.0f)
		{
			continue;
		}
		const bool bContagion = Source->GetAdv() == ETDAdvForm::Contagion && Entry.Kind == ETDDot::Poison;
		const bool bHemorrhage = Source->GetAdv() == ETDAdvForm::Hemorrhage && Entry.Kind == ETDDot::Bleed;
		if (!bContagion && !bHemorrhage)
		{
			continue;
		}
		// Contagion: the 2 nearest within 2 tiles catch the poison, at full length. Hemorrhage: everything within a tile starts bleeding.
		const float Reach = (bContagion ? 2.0f : 1.0f) * TD::TileSize;
		TArray<TPair<float, ATDEnemy*>> Near;
		for (ATDEnemy* Other : GameMode->GetEnemies())
		{
			if (Other && Other != this && Other->IsAlive())
			{
				const float Distance = FVector::Dist2D(Other->GetActorLocation(), GetActorLocation());
				if (Distance <= Reach)
				{
					Near.Add(TPair<float, ATDEnemy*>(Distance, Other));
				}
			}
		}
		Near.Sort([](const TPair<float, ATDEnemy*>& A, const TPair<float, ATDEnemy*>& B) { return A.Key < B.Key; });
		const int32 Count = bContagion ? FMath::Min(2, Near.Num()) : Near.Num();
		const float Duration = bContagion ? FMath::Max(Entry.Remaining, Source->GetStats().PoisonDuration) : Source->GetStats().BleedDuration;
		const float Amount = bContagion ? Entry.Amount : Source->GetStats().BleedPercent;
		for (int32 i = 0; i < Count; ++i)
		{
			Near[i].Value->AddDot(Entry.Kind, Amount, Duration, Source);
		}
		if (Count > 0)
		{
			ATDFx::SpawnRing(GetWorld(), GetActorLocation() + FVector(0, 0, 20), Reach, bContagion ? FLinearColor(0.35f, 0.95f, 0.3f) : FLinearColor(1.0f, 0.25f, 0.25f));
		}
	}
}

void ATDEnemy::ApplyBleed(float Percent, float Duration, ATDTower* Source)
{
	AddDot(ETDDot::Bleed, Percent, Duration, Source);
}

void ATDEnemy::AddDot(ETDDot Kind, float Amount, float Duration, ATDTower* Source, int32 Stacks)
{
	if (!IsAlive() || (Kind == ETDDot::Poison && SlipsFree()))
	{
		return;
	}
	if (Kind == ETDDot::Poison && Source && Source->GetAdv() == ETDAdvForm::Tetrodotoxin && IsBossOrElite())
	{
		Amount *= 1.0f + TD::TetrodotoxinBossBonus;	// too big to finish off, so it hurts them more instead
	}
	if (Kind == ETDDot::Bleed)
	{
		// a shield can't bleed: it has to be broken by hits first. Bosses and elites bleed less, the Abyssal Kraken least.
		if (Shield > 0.0f)
		{
			return;
		}
		Amount *= IsTitan() ? TitanBleedScale : (GetDef().bBoss || IsElite()) ? BossBleedScale : 1.0f;
	}
	uint64 SourceId = Source ? (uint64)Source->GetUniqueID() : 0;
	if (Stacks > 1 && Source)
	{
		// Sea Wasp, Devil Firefish: up to Stacks stacks from one tower, each its own entry (extra stacks carry the stack number in the
		// id's top bits); a new one fills a free stack, or else refreshes the one closest to running out
		uint64 Pick = SourceId;
		float PickRemaining = TNumericLimits<float>::Max();
		for (int32 Stack = 0; Stack < Stacks; ++Stack)
		{
			const uint64 Id = SourceId | ((uint64)Stack << 48);
			const FTDDotSet::FEntry* Found = Dots.Entries.FindByPredicate([Id, Kind](const FTDDotSet::FEntry& E) { return E.SourceId == Id && E.Kind == Kind; });
			const float Remaining = Found ? Found->Remaining : -1.0f;
			if (Remaining < PickRemaining)
			{
				PickRemaining = Remaining;
				Pick = Id;
			}
			if (!Found)
			{
				break;
			}
		}
		SourceId = Pick;
	}
	DotSources.Add(SourceId, Source);
	Dots.Apply(Kind, Amount, Duration, SourceId);
}

void ATDEnemy::TickEffects(float DeltaTime)
{
	if (Dots.Entries.Num() == 0)
	{
		return;
	}
	Dots.Tick(DeltaTime, [this]() { return IsAlive() ? Health : 0.0f; }, [this](uint64 SourceId, float Damage)
	{
		const TWeakObjectPtr<ATDTower>* SourcePtr = DotSources.Find(SourceId);
		ATDTower* Source = SourcePtr ? SourcePtr->Get() : nullptr;
		DealDamage(Damage, Source, TD::XpScaleDot);
		const ETDAdvForm Adv = Source ? Source->GetAdv() : ETDAdvForm::None;
		if (!IsAlive() || Adv == ETDAdvForm::None)
		{
			return;
		}
		if (Adv == ETDAdvForm::Tetrodotoxin && !IsBossOrElite() && MaxHealth > 0.0f && Health / MaxHealth < TD::TetrodotoxinThreshold)
		{
			// the venom finishes it: the shield goes too, so the last of the health can't hide behind it
			Shield = 0.0f;
			DealDamage(Health, Source, TD::XpScaleDot);
		}
		else if (Adv == ETDAdvForm::Stonefish && FMath::FRand() < TD::StonefishStunChance)
		{
			ApplyStun(TD::StonefishStun);
		}
	});
}

bool ATDEnemy::SlipsFree()
{
	if (Type != ETDEnemyType::Parrotfish || !IsAlive())
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (SlipUntil < 0.0)
	{
		SlipUntil = Now + SlipSeconds;
		ATDFx::SpawnSplash(GetWorld(), GetAimLocation(), FLinearColor(1.0f, 0.5f, 0.8f), 0.9f);	// a puff of pink scales
	}
	return Now < SlipUntil;
}

void ATDEnemy::ApplyStun(float Duration)
{
	// bosses shrug off half of it, the Abyssal Kraken all of it
	if (IsTitan() || SlipsFree())
	{
		return;
	}
	StunTime = FMath::Max(StunTime, GetDef().bBoss ? Duration * 0.5f : Duration);
}

void ATDEnemy::ApplySlow(float Factor, float Duration)
{
	if (SlipsFree())
	{
		return;
	}
	if (GetDef().bBoss)
	{
		Factor = 1.0f - (1.0f - Factor) * 0.5f;
	}

	// keep the strongest active slow, refresh the duration
	if (SlowTime <= 0.0f || Factor <= SlowFactor)
	{
		SlowFactor = Factor;
	}
	SlowTime = FMath::Max(SlowTime, Duration);
}

// ---------------------------------------------------------------------------------------------
// Status display
// ---------------------------------------------------------------------------------------------

FLinearColor TD::StatusColor(ETDStatus Status)
{
	switch (Status)
	{
	case ETDStatus::Slow:		return FLinearColor(0.45f, 0.85f, 1.0f);
	case ETDStatus::Poison:		return FLinearColor(0.35f, 0.95f, 0.3f);
	case ETDStatus::Bleed:		return FLinearColor(1.0f, 0.25f, 0.25f);
	case ETDStatus::Stun:		return FLinearColor(1.0f, 0.95f, 0.3f);
	case ETDStatus::ArmorUp:	return FLinearColor(0.35f, 0.5f, 1.0f);
	case ETDStatus::ArmorDown:	return FLinearColor(1.0f, 0.6f, 0.2f);
	case ETDStatus::Healing:	return FLinearColor(1.0f, 0.55f, 0.8f);
	case ETDStatus::Withdrawn:	return FLinearColor(0.95f, 0.85f, 0.7f);
	default:					return FLinearColor::White;
	}
}

const TCHAR* TD::StatusName(ETDStatus Status)
{
	switch (Status)
	{
	case ETDStatus::Slow:		return TEXT("Slowed");
	case ETDStatus::Poison:		return TEXT("Poisoned");
	case ETDStatus::Bleed:		return TEXT("Bleeding");
	case ETDStatus::Stun:		return TEXT("Stunned");
	case ETDStatus::ArmorUp:	return TEXT("Armor raised");
	case ETDStatus::ArmorDown:	return TEXT("Armor lowered");
	case ETDStatus::Healing:	return TEXT("Healing");
	case ETDStatus::Withdrawn:	return TEXT("Withdrawn");
	default:					return TEXT("");
	}
}

const TCHAR* TD::StatusDescription(ETDStatus Status)
{
	switch (Status)
	{
	case ETDStatus::Slow:		return TEXT("Moves slower (jellyfish, auras, items).");
	case ETDStatus::Poison:		return TEXT("Takes flat damage every half second. One poison per tower.");
	case ETDStatus::Bleed:		return TEXT("Loses a share of its current health every half second. Shields block it; bosses resist it.");
	case ETDStatus::Stun:		return TEXT("Cannot move.");
	case ETDStatus::ArmorUp:	return TEXT("A nearby Cuttlefish raises its armor.");
	case ETDStatus::ArmorDown:	return TEXT("A nearby Acid Vent lowers its armor.");
	case ETDStatus::Healing:	return TEXT("A nearby Cleaner Shrimp heals it.");
	case ETDStatus::Withdrawn:	return TEXT("In its shell: takes a quarter of the damage.");
	default:					return TEXT("");
	}
}
