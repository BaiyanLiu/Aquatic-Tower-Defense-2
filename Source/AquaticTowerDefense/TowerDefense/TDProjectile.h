// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TDItems.h"
#include "TDTypes.h"
#include "TDProjectile.generated.h"

class ATDEnemy;
class ATDTower;

/**
 *  Tower projectiles:
 *  - Bolt: homing shot (water jet, rock, spine) that hits a single target (continues to the last known spot if the target dies).
 *    With Piercing Bolt it continues on to further enemies.
 *  - Bomb: puffer mortar lobbed in an arc, splashing ground enemies on landing and optionally leaving shrapnel.
 */
UCLASS()
class ATDProjectile : public AActor
{
	GENERATED_BODY()

public:

	ATDProjectile();

	/** Homing projectile. Speed is in tiles per second; Style picks the look (water jet, rock, venom spine, tooth). */
	static ATDProjectile* LaunchBolt(UWorld* World, const FVector& Start, ATDEnemy* Target, const FTDHit& Hit, int32 Pierce, float Speed, ETDTowerType Style);
	/** Bursts: Chain Burst bomblets burst once more into 2 smaller bomblets on landing.
	 *  Look: the bomb's sculpted model, in the colours of the tower's form (see BombLook); null for the plain one */
	static ATDProjectile* LaunchBomb(UWorld* World, const FVector& Start, const FVector& Land, const FTDHit& Hit, float SplashTiles, float ShrapnelFraction, float Speed, int32 Bursts = 0,
		const TCHAR* Look = nullptr);
	/** The bomb of a puffer tower's form (0 for none) and advanced form, null for the plain puffer's */
	static const TCHAR* BombLook(int32 Form, ETDAdvForm Adv);
	/** Adds the names of the forms' bombs (see TD::GetBakedPropMesh) */
	static void AddBombLooks(TArray<FString>& BakedProps);

	virtual void Tick(float DeltaTime) override;

protected:

	void TickBolt(float DeltaTime);
	void TickBomb(float DeltaTime);
	void Explode();

	bool bBomb = false;
	FTDHit Hit;
	float Splash = 0.0f;
	float ShrapnelFraction = 0.0f;
	int32 Bursts = 0;
	const TCHAR* Look = nullptr;	// a string literal from BombLook
	float BombSpeed = 1.0f;
	int32 PierceLeft = 0;
	float Speed = 1100.0f;		// uu per second
	bool bSpin = false;

	TWeakObjectPtr<ATDEnemy> Target;
	TArray<TWeakObjectPtr<ATDEnemy>> AlreadyHit;
	FVector LastTargetLocation = FVector::ZeroVector;

	FVector Start = FVector::ZeroVector;
	FVector Land = FVector::ZeroVector;
	float Elapsed = 0.0f;
	float FlightTime = 1.0f;
};

/**
 *  Shrapnel patch left by the puffer mortar: damages ground enemies standing in it for 2 seconds.
 */
UCLASS()
class ATDSpinePatch : public AActor
{
	GENERATED_BODY()

public:

	ATDSpinePatch();

	static ATDSpinePatch* Spawn(UWorld* World, const FVector& Location, float RadiusUU, float TotalDamage, ATDTower* Source);

	virtual void Tick(float DeltaTime) override;

protected:

	float Radius = 60.0f;
	float Dps = 0.0f;
	float TickAccumulator = 0.0f;
	TWeakObjectPtr<ATDTower> Source;
};

/**
 *  Miasma: a poison cloud left on the path by an advanced lionfish, poisoning every creature in it for a few seconds.
 */
UCLASS()
class ATDVenomCloud : public AActor
{
	GENERATED_BODY()

public:

	ATDVenomCloud();

	static ATDVenomCloud* Spawn(UWorld* World, const FVector& Location, float RadiusUU, float PoisonPerTick, float PoisonDuration, float Seconds, ATDTower* Source);

	virtual void Tick(float DeltaTime) override;

protected:

	float Radius = 100.0f;
	float PoisonPerTick = 0.0f;
	float PoisonDuration = 0.0f;
	float TickAccumulator = 0.0f;
	TWeakObjectPtr<ATDTower> Source;
};
