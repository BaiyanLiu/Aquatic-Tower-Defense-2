// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDTypes.h"
#include "TDItems.h"
#include "TDRules.h"
#include "TDTower.generated.h"

class ATDEnemy;
class UStaticMeshComponent;
class UPointLightComponent;

/** Final tower stats after level, items and skills (auras from other towers / enemies are applied on top) */
struct FTDTowerStats
{
	float Damage = 0.0f;
	float Rate = 0.0f;
	float Range = 0.0f;
	float Crit = 0.0f;
	float CritMultiplier = 2.0f;			// damage multiplier on a critical hit
	float SlowFactor = TD::BaseSlowFactor;	// jellyfish pulse
	int32 Chain = TD::BaseChainCount;		// eel
	float Splash = TD::BaseSplash;			// puffer
	float XpMult = 1.0f;
	float BountyPct = 0.0f;
	float ArmorPierce = 0.0f;
	float ProjectileSpeed = 0.0f;			// tiles per second
	float ItemChance = 0.0f;				// bonus drop chance on kills
	float GoldTrickle = 0.0f;				// pearls per second during waves
	float XpTrickle = 0.0f;					// XP per second during waves
	float SellBonus = 0.0f;

	// on-hit effects
	float PoisonPerTick = 0.0f;
	float PoisonDuration = 0.0f;
	float BleedPercent = 0.0f;
	float BleedDuration = 0.0f;
	float OnHitSlow = 0.0f;					// slow amount (0.1 = 10% slower)
	float ExtraSplash = 0.0f;				// tiles, for towers without native splash
	int32 ExtraChain = 0;					// extra targets for towers without native chain
	float StunChance = 0.0f;

	// conditional damage bonuses (items)
	float ArmoredBonus = 0.0f;				// vs enemies with armor
	float BossBonus = 0.0f;					// vs bosses and elites
	float ExecuteBonus = 0.0f;				// vs enemies below TD::ExecuteThreshold health
	float AirBonus = 0.0f;					// vs flying enemies

	// support tower auras
	float AuraRate = 0.0f;
	float AuraDamage = 0.0f;
	float AuraXpTrickle = 0.0f;
	float AuraArmor = 0.0f;
	float AuraSlow = 1.0f;
	float AuraRange = 0.0f;					// Sonar Whale: range given to attack towers, in tiles
	float AuraCrit = 0.0f;					// Echolocator: crit chance given to attack towers
	float AuraXpMult = 0.0f;				// Song of Tides: XP gain given to towers
	bool bAuraHitsFlying = false;			// Spotter Whale: towers in the aura can hit swimming creatures
	bool bAuraStacks = false;				// Grand Choir: adds to the strongest Humpback aura instead of competing with it
};

/**
 *  A tower occupying one tile. Built entirely from basic shapes.
 *  Attack towers gain XP from damage and kills (up to TD::MaxTowerLevel), equip one item per slot and learn skills.
 *  Support towers (Humpback, Acid Vent) do the same but project auras and learn through XP trickle.
 *  Also used (with bGhost) as the placement preview, in which case it never attacks.
 */
UCLASS()
class ATDTower : public AActor
{
	GENERATED_BODY()

public:

	ATDTower();

	/** Builds visuals and sets up stats. Must be called right after spawning. */
	void InitTower(ETDTowerType InType, const FIntPoint& InCell, bool bInGhost);

	virtual void Tick(float DeltaTime) override;

	/** Turns an attack tower towards the creature entrance nearest to InCell. It holds that facing until it first aims at a creature. */
	void FaceEntrance(const FIntPoint& InCell);

	/** World yaw the turret faces */
	float GetFacingYaw() const;

	ETDTowerType GetTowerType() const { return Type; }
	const FTDTowerDef& GetDef() const { return TD::Tower(Type); }
	FIntPoint GetCell() const { return Cell; }
	bool IsAttackTower() const { return GetDef().bAttacks; }
	bool IsSupportTower() const { return GetDef().bSupport; }
	/** An attack tower on a warm vent tile (see TD::WarmRateBonus) */
	bool IsOnWarmTile() const { return IsAttackTower() && TD::IsWarmCell(Cell); }

	/** Walls don't level, hold items or learn skills */
	bool CanProgress() const { return Type != ETDTowerType::Wall; }

	/** Recomputes the stats (after the run's boons changed) */
	void RefreshStats() { RecalculateStats(); }

	/** Mastery trim: a band at the plinth's foot in the tower type's mastery rank colour (none below Bronze) */
	void UpdateMasteryTrim();

	/** Sold in the build phase it was bought in (the full-refund window) */
	bool IsInRefundWindow(int32 CurrentBuildPhaseId, bool bInBuildPhase) const { return bInBuildPhase && bPurchasedInBuildPhase && PurchasePhase == CurrentBuildPhaseId; }

	/** Free skill points (Siren's Debt) */
	void AddSkillPoints(int32 Count) { SkillPoints += FMath::Max(0, Count); }

	// ---- Stats (final values) ----

	const FTDTowerStats& GetStats() const { return Stats; }

	/** Damage including auras */
	float GetDamage() const { return Stats.Damage * FMath::Max(0.1f, 1.0f + AuraDamageUp + AuraDamageDown) * (1.0f + NeighbourBonus); }

	/** Attack speed including auras (and the Frenzy shark's bleeding-prey bonus) */
	float GetRate() const { return Stats.Rate * (1.0f + AuraRateUp) * (1.0f + NeighbourBonus) * (1.0f + FrenzyBonus); }
	/** The model's top above its tile, standing still and at the most its idle and attack motion reaches. Neither changes as it moves. */
	void GetModelTops(float& OutRest, float& OutMotion) const;
	/** Range including the Sonar Whale aura (support towers' aura radius isn't boosted) */
	float GetRange() const { return Stats.Range + AuraRangeUp; }
	float GetAuraRangeUp() const { return AuraRangeUp; }

	float GetAuraDamageUp() const { return AuraDamageUp; }
	float GetAuraDamageDown() const { return AuraDamageDown; }
	float GetAuraRateUp() const { return AuraRateUp; }

	/** Short description of the special effect with current stats */
	FString GetSpecialText() const;

	/** One-line stat summary for logs */
	FString DescribeStats() const;

	// ---- Auras (set every frame by the game mode) ----

	void ResetAuras()
	{
		AuraRateUp = 0.0f; AuraDamageUp = 0.0f; AuraDamageDown = 0.0f; AuraXpTrickle = 0.0f; AuraRangeUp = 0.0f; NeighbourBonus = 0.0f;
		AuraCritUp = 0.0f; AuraXpMultUp = 0.0f; bAuraHitsFlying = false;
		ChoirRate = 0.0f; ChoirDamage = 0.0f; ChoirXpTrickle = 0.0f; ChoirRange = 0.0f;
	}

	/** Echolocator, Song of Tides and Spotter Whale auras (the strongest counts) */
	void ApplyAdvancedAura(float Crit, float XpMult, bool bHitsFlying)
	{
		AuraCritUp = FMath::Max(AuraCritUp, Crit);
		AuraXpMultUp = FMath::Max(AuraXpMultUp, XpMult);
		bAuraHitsFlying |= bHitsFlying;
	}

	/** Grand Choir: its song adds to the strongest Humpback aura instead of competing with it */
	void AddChoirAura(float Rate, float Damage, float XpTrickle, float Range) { ChoirRate += Rate; ChoirDamage += Damage; ChoirXpTrickle += XpTrickle; ChoirRange += Range; }

	/** Folds the Grand Choir songs into the aura bonuses, once all auras are in */
	void FinishAuras() { AuraRateUp += ChoirRate; AuraDamageUp += ChoirDamage; AuraXpTrickle += ChoirXpTrickle; AuraRangeUp += ChoirRange; }

	/** Kraken's Heart (unique) on a tower next to this one: +damage and +attack speed (the strongest one counts) */
	void ApplyNeighbourBonus(float Bonus) { NeighbourBonus = FMath::Max(NeighbourBonus, Bonus); }

	/** A unique legendary this tower has equipped */
	bool HasUnique(ETDUnique Unique) const { return (UniqueBits & TD::UniqueBit(Unique)) != 0; }

	/** Heart of Coral: waves cleared while equipped (saved with the tower) */
	int32 GetHeartWaves() const { return HeartWaves; }
	void SetHeartWaves(int32 Waves) { HeartWaves = FMath::Clamp(Waves, 0, TD::HeartMaxWaves); RecalculateStats(); }
	void AddHeartWave() { if (HasUnique(ETDUnique::HeartOfCoral) && HeartWaves < TD::HeartMaxWaves) { ++HeartWaves; RecalculateStats(); } }

	/** Strongest positive and strongest negative aura apply (original rule) */
	void ApplyTowerAura(float Rate, float Damage, float XpTrickle, float Range = 0.0f);
	/** The Gloom Angler's lure: asleep for a while, so it doesn't attack */
	void ApplyLull(float Seconds) { LullTime = FMath::Max(LullTime, Seconds); }
	bool IsLulled() const { return LullTime > 0.0f; }

	void ApplyDamageDebuff(float Amount) { AuraDamageDown = FMath::Min(AuraDamageDown, Amount); }

	// ---- XP / levels / record ----

	int32 GetLevel() const { return Level; }
	float GetXp() const { return Xp; }
	int32 GetXpToNext() const { return TD::XpToNextLevel(Level); }
	bool IsMaxLevel() const { return Level >= TD::MaxTowerLevel; }
	float GetDamageDone() const { return DamageDone; }
	int32 GetKills() const { return Kills; }

	/** Adds XP (scaled by XP gain bonuses) and handles level-ups */
	void AddXp(float Amount);

	/** Credits damage for the record and XP */
	void OnDamageDealt(float Amount, float XpScale = 1.0f);
	void AddKill() { ++Kills; }

	/** XP and pearl trickle during waves. Returns whole pearls earned this frame. */
	int32 TickTrickle(float DeltaTime);

	// ---- Skills ----

	int32 GetSkillPoints() const { return SkillPoints; }
	int32 GetSkillRank(int32 Index) const { return SkillRanks.IsValidIndex(Index) ? SkillRanks[Index] : 0; }

	/** Checks rank cap, level and skill point requirements (pearls are checked by the game mode) */
	bool CanLearnSkill(int32 Index, FString* OutReason = nullptr) const;
	void LearnSkill(int32 Index, int32 PaidCost);

	// ---- Specialisation (form) ----

	/** 0 = not chosen, 1 or 2 = TD::Form(Type, Form) */
	int32 GetForm() const { return Form; }

	/** 0 = not chosen, 1 or 2 = TD::AdvancedForm(Type, Form, Advanced) */
	int32 GetAdvancedForm() const { return AdvancedForm; }
	ETDAdvForm GetAdv() const { return Adv; }

	/** A tower with a form picks one of its two advanced forms, once, at TD::AdvancedFormLevel */
	bool CanChooseAdvancedForm(FString* OutReason = nullptr) const;
	void ChooseAdvancedForm(int32 InAdvanced);

	/** Targeting priority chosen for the tower (First by default) */
	ETDTargeting GetTargeting() const { return Targeting; }
	void SetTargeting(ETDTargeting Mode) { Targeting = (int32)Mode < TD::TargetingCount ? Mode : ETDTargeting::First; }

	/** The priority it really uses: the Deep Lobber puffer always lobs at the toughest creature */
	ETDTargeting GetEffectiveTargeting() const { return (Type == ETDTowerType::Puffer && Form == 2) ? ETDTargeting::Strongest : Targeting; }

	/** Attack towers that aim at one creature choose a priority (walls, aura towers, the jellyfish pulse and the Deep Lobber don't) */
	bool CanChooseTargeting() const { return IsAttackTower() && Type != ETDTowerType::Jelly && !(Type == ETDTowerType::Puffer && Form == 2); }

	/** Every tower but the wall specialises, once, from TD::FormLevel */
	bool CanSpecialise() const { return !bGhost && CanProgress() && TD::Form(Type, 1) != nullptr; }
	bool CanChooseForm(FString* OutReason = nullptr) const;
	void ChooseForm(int32 InForm);

	/** Swimming and crawling, or crawling only (the Spearer mantis shrimp learns to hit flyers) */
	bool HitsFlying() const;

	// ---- Items ----

	const FTDItem& GetEquipped(ETDItemSlot Slot) const { return Equipped[(int32)Slot]; }
	int32 GetEquippedCount() const;

	/** Equips an item into its slot and returns whatever was there before (may be invalid) */
	FTDItem Equip(const FTDItem& Item);

	/** Removes and returns the item in a slot (may be invalid) */
	FTDItem Unequip(ETDItemSlot Slot);

	// ---- Economy ----

	void SetPurchaseInfo(int32 Cost, int32 BuildPhaseId, bool bBoughtInBuildPhase);

	/** Refund for selling right now */
	int32 GetSellValue(int32 CurrentBuildPhaseId, bool bInBuildPhase) const;

	int32 GetTotalSpent() const { return TotalSpent; }
	int32 GetSkillSpent() const { return SkillSpent; }

	/** Restores progress from a save game */
	void RestoreState(int32 InLevel, float InXp, int32 InSkillPoints, const TArray<int32>& InRanks, const TArray<FTDItem>& InItems,
		int32 InTotalSpent, int32 InSkillSpent, float InDamageDone, int32 InKills, int32 InForm = 0, int32 InAdvancedForm = 0);

	/**
	 *  Walls are reef rocks that join up with neighboring walls.
	 *  Bits: 1 = next column, 2 = previous column, 4 = next row, 8 = previous row,
	 *  then the diagonals: 16 = next column and next row, 32 = next column and previous row,
	 *  64 = previous column and next row, 128 = previous column and previous row.
	 */
	void SetWallLinks(uint8 Mask);
	uint8 GetWallLinks() const { return WallLinks; }

	/** Adds the names of the Coral Wall's sculpted pieces (see TD::GetBakedPropMesh) */
	static void AddWallPieces(TArray<FString>& BakedProps);

	/** Builds the platform mesh the first tower of a game would otherwise build on the spot, and has the pips, badges and trims made in the background */
	static void PrewarmBoardMeshes();

protected:

	void BuildVisuals();

	/** Joins the sculpted pieces for WallLinks: a centre and a ridge towards each linked wall */
	void ShowWallMesh();

	/** Builds the creature on top of the platform: the base model, or its form's model once a form is chosen */
	void BuildTowerModel();

	/** Swaps the model for the chosen form's (kept if it already shows that form) */
	void RebuildTowerModel();
	void UpdateLevelPips();

	/** Glowing band and gem in the form's colour, so a specialised tower reads at a glance */
	void UpdateFormBadge();
	void RecalculateStats();

	/** Builds a hit with crit rolled and per-tower effects applied */
	FTDHit MakeHit(float DamageScale = 1.0f) const;

	/** Picks the creature in range by the tower's targeting priority (optionally skipping some). Secondary targets
	 *  (the Twin Archers' second jet, the Octopus volley) follow the same priority. */
	ATDEnemy* FindTarget(bool bAllowFlying, const TArray<ATDEnemy*>* Exclude = nullptr) const;

	/** Launches a bolt from From, or the Muzzle when From is null */
	void FireProjectile(ATDEnemy* Target, int32 Pierce, float DamageScale = 1.0f, const USceneComponent* From = nullptr);
	void FireArcherfish(ATDEnemy* Target);
	void FireThresher(ATDEnemy* Target);
	void FireJelly();
	void FirePuffer(ATDEnemy* Target);
	void FireEel(ATDEnemy* Target);
	void FireOctopus(ATDEnemy* Target);
	void FireMantis(ATDEnemy* Target);

	ETDTowerType Type = ETDTowerType::Wall;
	FIntPoint Cell = FIntPoint(-1, -1);
	bool bGhost = false;

	int32 Level = 1;
	float Xp = 0.0f;
	int32 SkillPoints = 1;
	TArray<int32> SkillRanks;
	int32 Form = 0;
	int32 AdvancedForm = 0;
	ETDAdvForm Adv = ETDAdvForm::None;

	/** Moon Jelly: counts pulses, every third one stuns (every fourth for Lion's Mane). Capacitor Eel: counts bolts. */
	int32 PulseCount = 0;

	/** Frenzy: attack speed bonus from bleeding creatures in range, counted every frame */
	float FrenzyBonus = 0.0f;

	/** Sniper Spout's triple damage, Mimic Octopus's borrowed effects, the Cyclone's slash, the Tail Whip's knockback */
	void FireSlash(ATDEnemy* Target, float RadiusTiles, float DamageScale, float KnockbackTiles);
	void AddMimicEffects(FTDHit& Hit) const;
	TArray<FTDItem> Equipped;
	FTDTowerStats Stats;

	float DamageDone = 0.0f;
	int32 Kills = 0;
	float GoldAccumulator = 0.0f;

	float AuraRateUp = 0.0f;
	float AuraDamageUp = 0.0f;
	float AuraDamageDown = 0.0f;
	float LullTime = 0.0f;
	float AuraXpTrickle = 0.0f;
	float AuraRangeUp = 0.0f;
	float AuraCritUp = 0.0f;
	float AuraXpMultUp = 0.0f;
	bool bAuraHitsFlying = false;
	float ChoirRate = 0.0f;
	float ChoirDamage = 0.0f;
	float ChoirXpTrickle = 0.0f;
	float ChoirRange = 0.0f;

	int32 TotalSpent = 0;
	int32 SkillSpent = 0;
	int32 PurchasePhase = -1;
	bool bPurchasedInBuildPhase = false;

	float Cooldown = 0.0f;
	float AnimTime = 0.0f;
	float FireKick = 0.0f;

	/** Time until a support tower's next aura pulse */
	float PulseCooldown = 0.0f;

	/** Rest position of the animated part */
	FVector AnimBase = FVector::ZeroVector;

	/** Pivot the model is built on, so a form can swap the whole model; and the form it was built for */
	UPROPERTY()
	TObjectPtr<USceneComponent> ModelBase;
	int32 ModelForm = 0;
	int32 ModelAdvanced = 0;

	/** Rotating / bobbing / puffing part of the tower */
	UPROPERTY()
	TObjectPtr<USceneComponent> AnimPivot;

	/** Spinning detail (orbiting cleaner fish, drifting shell plates) */
	UPROPERTY()
	TObjectPtr<USceneComponent> Spinner;

	/** Projectile spawn point */
	UPROPERTY()
	TObjectPtr<USceneComponent> Muzzle;

	/** Second projectile spawn point, on models that have one (the Twin Archers' second fish) */
	UPROPERTY()
	TObjectPtr<USceneComponent> Muzzle2;

	/** Third projectile spawn point (the Archer School's third fish) */
	UPROPERTY()
	TObjectPtr<USceneComponent> Muzzle3;

	/** The Capacitor Eel's arcs, each turning about its lightning rod's ball */
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Arcs;

	/** Fish tail that wags */
	UPROPERTY()
	TObjectPtr<USceneComponent> Tail;

	/** The Twin Archers' second tail, which wags out of step with the first */
	UPROPERTY()
	TObjectPtr<USceneComponent> Tail2;

	/** The Archer School's third tail */
	UPROPERTY()
	TObjectPtr<USceneComponent> Tail3;

	/** Octopus arms that take turns throwing, and how far through its throw each one is */
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Throwers;
	TArray<float> ThrowKicks;
	int32 NextThrower = 0;

	UPROPERTY()
	TObjectPtr<UPointLightComponent> Light;

	/** One mesh of the pips earned so far */
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> LevelPips;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> FormBadge;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> MasteryTrim;

	ETDTargeting Targeting = ETDTargeting::First;

	// unique legendaries
	uint32 UniqueBits = 0;
	int32 HeartWaves = 0;
	int32 AttackCount = 0;
	float NeighbourBonus = 0.0f;
	/** Trident of the Deep King: the extra strikes on the 2 nearest other creatures in range */
	void TridentStrike(ATDEnemy* Target);

	/** Idle loops ease towards a smaller sway while the tower has a target */
	float IdleBlend = 1.0f;
	/** Whether last tick found a target: idle eases down and the next shot winds up while engaged */
	bool bEngaged = false;
	/** Idle loops fade out while zoomed far out (1 = full motion) */
	float IdleLodBlend = 1.0f;
	/** The wind-up pose as shown, easing towards what the cooldown calls for (see Tick) */
	float WindupShown = 0.0f;
	/** How locked forward the mantis shrimp's eyes are: follows the wind-up up, eases off after the punch */
	float EyeLock = 0.0f;
	/** Acid vent smoke clock, which runs faster for a moment on each aura pulse */
	float PuffClock = 0.0f;
	int32 ShownPips = 0;

	/** Parts that sway on their own: jelly tentacles, shrimp eyes, fins, flippers and tube worms */
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Tentacles;

	/** Mantis shrimp clubs that whip forward on a punch */
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Clubs;

	/** Acid vent smoke puffs and where they start */
	UPROPERTY()
	TArray<TObjectPtr<USceneComponent>> Puffs;
	TArray<FVector> PuffBases;

	/** See GetModelTops; measured when the model is built */
	float ModelRestTop = 0.0f;
	float ModelMotionTop = 0.0f;
	void MeasureModelTops();
	float MeasureTop() const;

	/** Wall pieces, rebuilt when neighboring walls change */
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> WallParts;

	uint8 WallLinks = 0xFF;
};
