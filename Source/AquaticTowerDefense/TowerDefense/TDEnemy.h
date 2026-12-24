// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDTypes.h"
#include "TDItems.h"
#include "TDRules.h"
#include "TDCrowd.h"
#include "TDModels.h"
#include "TDEnemy.generated.h"

class ATDGrid;
class UMaterialInterface;
class UStaticMeshComponent;
class ATDTower;

/** Active status effects, shown as colored chips above creatures */
enum class ETDStatus : uint8
{
	Slow,
	Poison,
	Bleed,
	Stun,
	ArmorUp,		// cuttlefish aura
	ArmorDown,		// acid vent aura
	Healing,		// cleaner shrimp aura
	Withdrawn,		// Elder Nautilus in its shell
	Count
};

/** Wave modifier bits */
namespace TDMod
{
	constexpr uint8 Fast = 1;
	constexpr uint8 Shielded = 2;
	constexpr uint8 Elite = 4;
	constexpr uint8 Titan = 8;		// the Abyssal Kraken of the final wave (and every 50th endless wave)
}

namespace TD
{
	FLinearColor StatusColor(ETDStatus Status);
	const TCHAR* StatusName(ETDStatus Status);
	const TCHAR* StatusDescription(ETDStatus Status);
}

/**
 *  A sea creature walking (or swimming above) the board towards the reef.
 *  Ground enemies follow the grid's distance field tile by tile and re-route from their next tile.
 *  Flyers (mantas) swim in a straight line from spawn to goal, ignoring walls.
 *  Armor is a percentage reduction modified by damage type vs armor type, auras and pierce.
 */
UCLASS()
class ATDEnemy : public AActor
{
	GENERATED_BODY()

public:

	ATDEnemy();

	/** Sets up stats and visuals. Must be called right after spawning. */
	void InitEnemy(ETDEnemyType InType, float HealthMultiplier, int32 InWave, ATDGrid* InGrid, int32 InLane = 0);

	/** Turns this enemy into a smaller, faster copy of a splitting parent, continuing from its position */
	void InitAsSplit(const ATDEnemy* Parent);

	virtual void Tick(float DeltaTime) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	ETDEnemyType GetEnemyType() const { return Type; }
	const FTDEnemyDef& GetDef() const { return TD::Enemy(Type); }
	FString GetDisplayName() const;

	/** Wave modifiers (TDMod bits): fast and shielded creatures, and the elite mini-boss */
	void ApplyModifiers(uint8 InMods);
	bool IsElite() const { return (Mods & TDMod::Elite) != 0; }
	/** How far round the colour wheel (0 to 1) an elite of this type has its colours turned */
	static float EliteHue(ETDEnemyType Type);
	bool IsTitan() const { return (Mods & TDMod::Titan) != 0; }

	/** Shield of the Shielded modifier, as a share of max health (shields block bleed) */
	static constexpr float ShieldedShieldFraction = 0.5f;

	/** Abyssal Kraken: health multiplier over a regular kraken of the same wave, its shield (share of max health) and extra armor */
	static constexpr float TitanHealthFactor = 3.4f;
	static constexpr float TitanShieldFraction = 0.05f;
	static constexpr float TitanArmorBonus = 20.0f;

	/** Bleed strength against bosses and elites, and against the Abyssal Kraken (bleed takes a share of health, so it ignores how big they are) */
	static constexpr float BossBleedScale = 0.5f;
	static constexpr float TitanBleedScale = 0.25f;

	/** Scales the creature's base speed (endless mode, mutators, dev speed) */
	void ScaleSpeed(float Scale) { SpeedMultiplier *= Scale; }

	/** Pearls and item drop chance for killing this creature, before the killing tower's bonuses */
	int32 GetReward() const;
	/** Share of the reward and drop chance this creature gives (Swarm creatures give half) */
	float GetRewardScale() const { return RewardScale; }
	void SetRewardScale(float Scale) { RewardScale = Scale; }
	float GetDropChance() const;

	float GetShield() const { return Shield; }
	float GetMaxShield() const { return MaxShield; }
	bool IsFlying() const { return GetDef().bFlying; }
	bool IsAlive() const { return !bFinished && Health > 0.0f; }

	/** Towers can aim at it and hit it: alive and not a buried Horseshoe Crab (poison and auras still reach that one) */
	bool IsTargetable() const { return IsAlive() && !IsBuried(); }
	bool IsBuried() const { return bAbilityOn && Type == ETDEnemyType::HorseshoeCrab; }
	bool IsWithdrawn() const { return bAbilityOn && Type == ETDEnemyType::Nautilus; }
	bool IsCharging() const { return bAbilityOn && Type == ETDEnemyType::Megalodon; }

	// ---- what the later creatures do (seconds, tiles, shares) ----

	/** Horseshoe Crab: time on the sand, then time under it */
	static constexpr float BurrowEvery = 3.5f;
	static constexpr float BurrowSeconds = 2.0f;
	/** Cleaner Shrimp: share of max health healed per second (the strongest aura counts), less on bosses and elites */
	static constexpr float HealShare = 0.03f;
	static constexpr float HealBossShare = 0.004f;
	/** The most one creature is ever healed, as a share of its max health: without a limit a crowd that slows and stuns hold in place could outheal the towers for good, and the wave would never end */
	static constexpr float HealLimit = 0.5f;
	/** Parrotfish: once in its life, slows, stuns and poison slide off for this long, from the first one that lands */
	static constexpr float SlipSeconds = 1.5f;
	/** Elder Nautilus: time out of its shell, time inside, and the damage that still gets through */
	static constexpr float WithdrawEvery = 7.0f;
	static constexpr float WithdrawSeconds = 2.5f;
	static constexpr float WithdrawDamage = 0.25f;
	/** Gloom Angler: how often the lure flashes */
	static constexpr float LullEvery = 7.0f;
	/** Megalodon: seconds between charges (unhurt and nearly dead), their length and speed */
	static constexpr float ChargeEvery = 7.0f;
	static constexpr float ChargeEveryHurt = 3.0f;
	static constexpr float ChargeSeconds = 1.6f;
	static constexpr float ChargeSpeed = 2.4f;

	/** Killed: plays the death animation as a visual-only remnant (already out of the game's creature list), then goes */
	void StartDying();
	bool IsDying() const { return bDying; }
	float GetHealth() const { return Health; }
	float GetMaxHealth() const { return MaxHealth; }
	bool IsSlowed() const { return SlowTime > 0.0f || AuraSlow < 1.0f; }
	int32 GetWave() const { return Wave; }

	/** Which of the map's lanes it follows (its trench and reef) */
	int32 GetLane() const { return Lane; }

	/** Base armor at this wave (without auras) */
	float GetBaseArmor() const;

	/** Armor including auras and Shell Breaker punches, in percent */
	float GetArmor() const { return GetBaseArmor() + ArmorAura.Total() - ArmorShred; }

	bool IsBleeding() const { return Dots.Has(ETDDot::Bleed); }
	bool IsBossOrElite() const { return GetDef().bBoss || IsElite(); }

	/** Tail Whip: pushes a crawler back towards the middle of the tile it is leaving (flyers aren't pushed) */
	void Knockback(float Tiles);

	/** Extra damage taken from tower hits: Crossfire Pair, Static Field, Fingernail Jelly poison and the Methane Seep */
	float GetDamageTakenBonus() const;

	/** Current movement speed in tiles per second */
	float GetCurrentSpeed() const;

	FIntPoint GetCurrentCell() const { return CurrentCell; }
	FIntPoint GetNextCell() const { return NextCell; }

	/** Remaining distance to the goal, in tiles (used for "closest to goal" targeting) */
	float GetGoalDistance() const;

	/** Where projectiles should aim */
	FVector GetAimLocation() const;

	/** Height above the actor for the health bar */
	float GetBarHeight() const;

	/** Active statuses for UI chips */
	void GetStatuses(TArray<ETDStatus>& OutStatuses) const;

	/** Remaining time of a status (0 for auras / none) */
	float GetStatusTime(ETDStatus Status) const;

	// ---- Combat ----

	/** Applies a hit to Target, then its splash / chain extras to nearby enemies */
	static void DeliverHit(ATDEnemy* Target, const FTDHit& Hit);

	/** Applies a tower hit: armor, type multiplier, effects and stun. Credits XP to the source tower. */
	void ApplyHit(const FTDHit& Hit);

	/** Raw damage (no armor), credited to Source for XP and kill bounty. Kills at zero health. */
	void DealDamage(float Amount, ATDTower* Source, float XpScale = 1.0f);

	/** Poison: flat damage every Interval for Duration. One stack per source tower (re-applying refreshes it). */
	void ApplyPoison(float DamagePerTick, float Duration, ATDTower* Source);

	/** Bleed: Percent of current health every 0.5s for Duration. One stack per source. */
	void ApplyBleed(float Percent, float Duration, ATDTower* Source);

	void ApplyStun(float Duration);

	/** Slows movement to Factor of normal speed for Duration seconds (bosses take half the effect) */
	void ApplySlow(float Factor, float Duration);

	// ---- Auras (set every frame by the game mode) ----

	void ResetAuras()
	{
		ArmorAura.Reset();
		AuraSlow = 1.0f;
		bMethane = false;
		BurnShare = 0.0f;
		HealRate = 0.0f;
		// Sulfur Plume: armor it cut stays off for a while after the creature leaves the aura
		if (SulfurTime > 0.0f)
		{
			ArmorAura.Add(SulfurArmor);
		}
	}
	void ApplyArmorAura(float Amount) { ArmorAura.Add(Amount); }
	void ApplySlowAura(float Factor) { AuraSlow = FMath::Min(AuraSlow, Factor); }
	/** Cleaner Shrimp: heals a share of max health per second while near one */
	void ApplyHealAura() { HealRate = IsBossOrElite() ? HealBossShare : HealShare; }

	// advanced vent auras
	/** Methane Seep: a slowed creature in the aura takes more damage */
	void ApplyMethaneAura() { bMethane = true; }
	/** Sulfur Plume: remembers the armor cut, which stays off for TD::SulfurLinger after the creature leaves */
	void ApplySulfurAura(float Armor) { SulfurArmor = FMath::Min(SulfurArmor, Armor); SulfurTime = TD::SulfurLinger; }
	/** Hydrothermal Chimney: burns a share of max health per second while in the aura (the strongest counts) */
	void ApplyBurnAura(float Share, ATDTower* Source);
	/** Brine Pool: a stun the first time the creature enters one */
	void ApplyBrineAura() { if (!bBrineStunned) { bBrineStunned = true; ApplyStun(TD::BrineStun); } }

protected:

	void BuildVisuals();
	void TickGround(float DeltaTime);
	void TickFlying(float DeltaTime);
	void TickEffects(float DeltaTime);
	void ReachGoal();

	/** Burrowing, withdrawing, charging and the lure: each runs on AbilityTime */
	void TickAbility(float DeltaTime);
	void TickHealing(float DeltaTime);

	bool bAbilityOn = false;
	/** Seconds until the ability switches on or off */
	float AbilityTime = 0.0f;
	/** 0..1, how far the body has eased into it (buried, withdrawn, mid-charge, or the lure's flash fading) */
	float AbilityPose = 0.0f;
	float DigPuffTime = 0.0f;
	float HealRate = 0.0f;
	/** Healed so far, as a share of max health (see HealLimit) */
	float HealedShare = 0.0f;
	/** When its slippery scales stop working; below zero until something first lands */
	double SlipUntil = -1.0;
	/** Parrotfish: true while a slow, stun or poison slides off (the first one starts the clock) */
	bool SlipsFree();

	ETDEnemyType Type = ETDEnemyType::Crab;
	int32 Wave = 0;
	int32 Lane = 0;
	float Health = 1.0f;
	float MaxHealth = 1.0f;

	uint8 Mods = 0;
	float Shield = 0.0f;
	float MaxShield = 0.0f;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> ShieldBubble;

	/** The dark disc on the ground under the creature */
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> ShadowBlob;
	bool bFinished = false;

	// sea star splitting
	int32 SplitsLeft = 0;
	float SplitHealth = 0.0f;
	float SpeedMultiplier = 1.0f;
	bool bSplitCopy = false;
	float RewardScale = 1.0f;

	float SlowFactor = 1.0f;
	float SlowTime = 0.0f;
	float StunTime = 0.0f;

	FTDAuraStack ArmorAura;
	float AuraSlow = 1.0f;

	/** Poison and bleed stacks, keyed by the source tower's unique id */
	FTDDotSet Dots;
	TMap<uint64, TWeakObjectPtr<ATDTower>> DotSources;

	/** Stacks > 1 lets one tower keep that many separate stacks running (Sea Wasp, Devil Firefish) */
	void AddDot(ETDDot Kind, float Amount, float Duration, ATDTower* Source, int32 Stacks = 1);

	UPROPERTY()
	TObjectPtr<ATDGrid> Grid;

	/** Logical position on the path, without the visual lateral offset */
	FVector PathPos = FVector::ZeroVector;

	/** Where the actor goes at the end of this frame's tick */
	FVector VisualLocation = FVector::ZeroVector;
	FRotator VisualRotation = FRotator::ZeroRotator;

	FIntPoint CurrentCell = FIntPoint(-1, -1);
	FIntPoint NextCell = FIntPoint(-1, -1);
	FIntPoint MoveDir = FIntPoint(1, 0);

	/** Random sideways offset so a crowd doesn't walk in single file */
	float Lateral = 0.0f;

	float AnimTime = 0.0f;

	/** Locomotion clock: runs at the creature's real pace, so slowed creatures move their limbs slower and stunned ones almost stop */
	float GaitTime = 0.0f;
	float GaitRate = 1.0f;
	/** 0..1, eases in while stunned: the creature wobbles dizzily */
	float StunWobble = 0.0f;
	/** Degrees of lean into the current turn */
	float Bank = 0.0f;
	/** Seconds since it appeared, for the spawn pop */
	float Age = 0.0f;
	/** Scale of the whole model this frame (spawn pop, death squash and shrink) */
	FVector VisualScale = FVector::OneVector;

	/** The model's pivots as plain transforms, in model order: pivot 0 is the actor, and each pivot's parent comes before it */
	TArray<int32> PivotParents;
	TArray<FTransform> PivotLocal;
	/** Each pivot relative to the actor, worked out from PivotLocal once per tick */
	TArray<FTransform> PivotInActor;

	int32 BodyPivot = 0;
	TArray<int32> LimbPivots;
	/** Which way each limb points at rest, which the Kraken's sway keeps */
	TArray<float> LimbYaws;
	/** Where each limb sits on its parent at rest (the model's pivot offsets) */
	TArray<FVector> LimbRest;

	/** How each pivot's parts bend (see FTDBend), worked out anew every tick. The solid parts bend in their material; the shell parts
	 *  ride along on the curve */
	TArray<FTDBend> PivotBend;
	/** The middle of each shell part, on its own pivot */
	TArray<FVector> ShellCentres;
	/** The way the creature's rear still points: it trails behind the turns, and long bodies curve round after the head */
	float TrailYaw = 0.0f;

	/** Bends the body along Bend, whose offsets are from the body pivot, and the given limbs with it as if they were one piece */
	void BendBody(const FTDBend& Bend, std::initializer_list<int32> LimbsAlong = {});

	/** Rest position of the body pivot, which the idle animation bobs around */
	FVector BodyBase = FVector::ZeroVector;

	/** Solid parts, which live in the crowd */
	struct FSolidPart
	{
		FTDCrowdPart Crowd;
		int32 Pivot = 0;
		int32 MeshIndex = 0;
	};
	TArray<FSolidPart> SolidParts;
	/** The merged meshes of SolidParts */
	TArray<FTDMergedMesh> SolidMeshes;

	UPROPERTY()
	TObjectPtr<ATDCrowd> Crowd;

	/** See-through and glowing parts, attached straight to the root (the ground blob isn't one of them) */
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> ShellParts;
	TArray<int32> ShellPivots;

	/** Moves the actor and every part to where this tick left them */
	void UpdateVisuals();

	// death animation and flinch
	bool bDying = false;
	float DyingTime = 0.0f;
	FVector DeathLocation = FVector::ZeroVector;
	FRotator DeathRotation = FRotator::ZeroRotator;
	/** The body pivot as it was at the moment of death, which the death roll turns about its middle */
	FTransform DeathBody = FTransform::Identity;
	/** Each limb as it was at the moment of death, which the death pose blends out of */
	TArray<FTransform> DeathLimbs;
	/** How each pivot was bent at the moment of death */
	TArray<FTDBend> DeathBends;
	float FlinchTime = 0.0f;
	void TickDying(float DeltaTime);

	/** Abyssal Anchor (unique): world time when it may be held again */
	double AnchorReadyAt = -100.0;

	/** Black Tide Pearl (unique): its tower's poison and bleed jump to the nearest creature when this one dies */
	void SpreadBlackTide();

	/** Contagion and Hemorrhage: poison and bleed pass on to creatures nearby when this one dies */
	void SpreadOnDeath();

	// advanced form effects on this creature
	float CritMarkTime = 0.0f;		// Crystal Jelly
	float VulnerableBonus = 0.0f;	// Crossfire Pair
	float VulnerableTime = 0.0f;
	float StaticTime = 0.0f;		// Static Field
	float ArmorShred = 0.0f;		// Shell Breaker
	float SulfurArmor = 0.0f;		// Sulfur Plume
	float SulfurTime = 0.0f;
	bool bBrineStunned = false;		// Brine Pool
	bool bMethane = false;			// Methane Seep
	float BurnShare = 0.0f;			// Hydrothermal Chimney
	TWeakObjectPtr<ATDTower> BurnSource;
	double KnockbackReadyAt = -100.0;	// Tail Whip
	double PinReadyAt = -100.0;		// Harpoon Spearer
	/** Towers that have hit this creature (Sniper Spout: the first hit triples) */
	TArray<uint32, TInlineAllocator<4>> FirstHitBy;
};
