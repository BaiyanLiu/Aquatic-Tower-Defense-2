// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#include "TDTypes.h"
#include "TDModels.h"
#include "TDRun.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Actor.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/Package.h"

namespace
{
	const FTDTowerDef GTowers[] =
	{
		// Name					Description											Cost	Range	Damage	Rate	Damage type				Proj	Attacks	Flying	Support
		{ TEXT("Coral Wall"),		TEXT("Cheap blocker. Shapes the maze, never attacks."),	4,		0.0f,	0.0f,	0.0f,	ETDDamageType::None,	0.0f,	false,	false,	false },
		{ TEXT("Archerfish"),		TEXT("Spits a long-range homing water jet. Hits swimming."),		22,		5.0f,	22.0f,	0.55f,	ETDDamageType::Normal,	12.0f,	true,	true,	false },
		{ TEXT("Jellyfish"),			TEXT("Pulse hits everything in range and slows it."),	28,		2.3f,	3.0f,	1.1f,	ETDDamageType::Light,	0.0f,	true,	true,	false },
		{ TEXT("Puffer Mortar"),		TEXT("Lobbed bomb with splash. Crawling only."),			40,		3.8f,	22.0f,	0.55f,	ETDDamageType::Heavy,	4.5f,	true,	false,	false },
		{ TEXT("Electric Eel"),		TEXT("Chain lightning that ignores armor."),			65,		3.0f,	16.0f,	0.8f,	ETDDamageType::Light,	0.0f,	true,	true,	false },
		{ TEXT("Mantis Shrimp"),		TEXT("Instant heavy punch that stuns. Short range, crawling only."),	30,		1.6f,	34.0f,	0.5f,	ETDDamageType::Heavy,	0.0f,	true,	false,	false },
		{ TEXT("Octopus"),		TEXT("Two arms take turns throwing light stones, very fast. Hits swimming."),			15,		2.2f,	3.0f,	4.0f,	ETDDamageType::Light,	10.0f,	true,	true,	false },
		{ TEXT("Lionfish"),		TEXT("Venom spines poison targets: damage every half second."),	20,		2.6f,	3.0f,	1.0f,	ETDDamageType::Normal,	7.0f,	true,	true,	false },
		{ TEXT("Thresher Shark"),	TEXT("Thrown teeth bleed targets for a share of their health."),	30,		2.2f,	6.0f,	1.0f,	ETDDamageType::Light,	8.0f,	true,	true,	false },
		{ TEXT("Humpback"),			TEXT("Aura: whale song makes nearby towers attack faster."),				30,		2.5f,	0.0f,	0.0f,	ETDDamageType::None,	0.0f,	false,	false,	true },
		{ TEXT("Acid Vent"),		TEXT("Aura: acid plume lowers armor of nearby enemies."),			40,		2.0f,	0.0f,	0.0f,	ETDDamageType::None,	0.0f,	false,	false,	true },
	};
	static_assert(UE_ARRAY_COUNT(GTowers) == (int32)ETDTowerType::Count, "Tower table out of sync");

	const FTDEnemyDef GEnemies[] =
	{
		// Name				Hp		Speed	Reward	Armor	Gain	Armor type				Lives	Flying	Boss	Drop	ItemLv	Splits	Description
		{ TEXT("Crab"),			28.0f,	1.15f,	2,		5.0f,	0.3f,	ETDArmorType::Normal,	1,		false,	false,	0.005f,	0,		0,		TEXT("Common scuttler.") },
		{ TEXT("Piranha"),		16.0f,	2.1f,	1,		0.0f,	0.1f,	ETDArmorType::Light,	1,		false,	false,	0.0025f,	0,		0,		TEXT("Fast and fragile.") },
		{ TEXT("Sea Turtle"),	110.0f,	0.65f,	5,		25.0f,	0.5f,	ETDArmorType::Heavy,	2,		false,	false,	0.015f,	0,		0,		TEXT("Slow, heavily armored.") },
		{ TEXT("Manta"),			40.0f,	1.35f,	3,		5.0f,	0.2f,	ETDArmorType::Light,	1,		true,	false,	0.01f,	0,		0,		TEXT("Swims straight over walls.") },
		{ TEXT("Kraken"),		800.0f,	0.45f,	40,		30.0f,	1.0f,	ETDArmorType::Heavy,	5,		false,	true,	1.5f,	5,		0,		TEXT("Boss. Resists slows, stuns and bleed. Drops several high-level items.") },
		{ TEXT("Sea Star"),		60.0f,	1.0f,	3,		5.0f,	0.5f,	ETDArmorType::Normal,	1,		false,	false,	0.00625f,	0,		2,		TEXT("Splits into faster copies when hurt.") },
		{ TEXT("Cuttlefish"),	70.0f,	1.0f,	4,		10.0f,	0.5f,	ETDArmorType::Normal,	1,		false,	false,	0.0075f,	0,		0,		TEXT("Aura: +armor to nearby creatures.") },
		{ TEXT("Shock Eel"),		70.0f,	1.0f,	4,		10.0f,	0.5f,	ETDArmorType::Normal,	1,		false,	false,	0.0075f,	0,		0,		TEXT("Aura: nearby towers deal 10% less damage.") },
		{ TEXT("Horseshoe Crab"),	75.0f,	0.95f,	4,		15.0f,	0.5f,	ETDArmorType::Heavy,	1,		false,	false,	0.0075f,	0,		0,		TEXT("Burrows. Can't be hit while buried.") },
		{ TEXT("Cleaner Shrimp"),	45.0f,	1.1f,	4,		0.0f,	0.2f,	ETDArmorType::Light,	1,		false,	false,	0.0075f,	0,		0,		TEXT("Aura: heals nearby creatures.") },
		{ TEXT("Parrotfish"),	95.0f,	0.95f,	5,		10.0f,	0.4f,	ETDArmorType::Normal,	1,		false,	false,	0.01f,	0,		0,		TEXT("Slippery. Shakes off the first slow, stun or poison.") },
		{ TEXT("Elder Nautilus"),	1500.0f,	0.45f,	120,	20.0f,	0.6f,	ETDArmorType::Heavy,	10,		false,	true,	3.0f,	5,		0,		TEXT("Boss. Withdraws into its shell, taking far less damage.") },
		{ TEXT("Gloom Angler"),	3000.0f,	0.5f,	160,	15.0f,	0.6f,	ETDArmorType::Normal,	10,		false,	true,	4.0f,	5,		0,		TEXT("Boss. Its lure lulls nearby towers to sleep.") },
		{ TEXT("Megalodon"),		3600.0f,	0.5f,	200,	10.0f,	0.5f,	ETDArmorType::Normal,	10,		false,	true,	5.0f,	5,		0,		TEXT("Boss. Charges, more often as it gets hurt.") },
	};
	static_assert(UE_ARRAY_COUNT(GEnemies) == (int32)ETDEnemyType::Count, "Enemy table out of sync");

	/**
	 *  Round shapes come from TDModels with only the sides their size shows. Cubes and planes stay the engine's:
	 *  those are the floor and slabs, whose distance fields feed the ambient light.
	 */
	UStaticMesh* GetShapeMesh(ETDShape Shape, float Size)
	{
		if (Shape == ETDShape::Sphere || Shape == ETDShape::Cylinder || Shape == ETDShape::Cone)
		{
			return TD::UnitShapeMesh(Shape, Size);
		}
		static TStrongObjectPtr<UStaticMesh> Cube(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
		static TStrongObjectPtr<UStaticMesh> Plane(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
		return Shape == ETDShape::Plane ? Plane.Get() : Cube.Get();
	}

	UMaterialInterface* GetBaseMaterial()
	{
		return LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	}

	const FName ColorParam(TEXT("Color"));
}

namespace
{
	struct FTDMapDef
	{
		const TCHAR* Name;
		const TCHAR* Description;
		/** One each, or two of one kind on a map with two lanes */
		TArray<FIntPoint> Spawns;
		TArray<FIntPoint> Goals;
		TArray<FIntPoint> Rocks;
		/** Seabed tint multiplier: faint, so each map has its own mood without fighting the towers for attention */
		FLinearColor Tint;
		/** Board outline, one string per row ('#' = seabed, '-' = open water off the board); empty = full rectangle */
		TArray<const TCHAR*> Shape;
		/** Special cells, one string per row: '<' '>' '^' 'v' = a current flowing that way on the grid, '*' = a warm vent tile; empty = none */
		TArray<const TCHAR*> Marks;
		/** Lane names, on maps with two lanes */
		TArray<const TCHAR*> LaneNames;
	};

	const TArray<FTDMapDef>& Maps()
	{
		static const TArray<FTDMapDef> Defs =
		{
			{ TEXT("Reef Channel"), TEXT("Straight across: trench on the left, reef on the right."), { FIntPoint(0, 6) }, { FIntPoint(17, 6) },
				{ FIntPoint(4, 2), FIntPoint(4, 3), FIntPoint(5, 10), FIntPoint(8, 9), FIntPoint(9, 9), FIntPoint(12, 3),
				  FIntPoint(13, 3), FIntPoint(14, 10), FIntPoint(15, 1), FIntPoint(2, 11), FIntPoint(10, 0) },
				// warm coral sand
				FLinearColor(1.14f, 0.97f, 0.88f), {} },
			{ TEXT("Twin Trench"), TEXT("Corner to corner along a diagonal shelf: the longest natural path."), { FIntPoint(0, 1) }, { FIntPoint(17, 11) },
				{ FIntPoint(3, 3), FIntPoint(4, 3), FIntPoint(6, 8), FIntPoint(7, 8), FIntPoint(9, 4), FIntPoint(10, 5),
				  FIntPoint(12, 9), FIntPoint(13, 9), FIntPoint(15, 4), FIntPoint(2, 9), FIntPoint(11, 1), FIntPoint(14, 11) },
				// cold deep blue; the far corners drop off into open water
				FLinearColor(0.86f, 0.94f, 1.16f),
				{ TEXT("############------"),
				  TEXT("##############----"),
				  TEXT("###############---"),
				  TEXT("################--"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("-#################"),
				  TEXT("---###############"),
				  TEXT("----##############"),
				  TEXT("------############") } },
			{ TEXT("Kelp Crossing"), TEXT("Top to bottom across the short side: build wide."), { FIntPoint(8, 0) }, { FIntPoint(9, 12) },
				{ FIntPoint(3, 4), FIntPoint(4, 4), FIntPoint(13, 4), FIntPoint(14, 4), FIntPoint(6, 7), FIntPoint(11, 7),
				  FIntPoint(8, 9), FIntPoint(2, 10), FIntPoint(15, 10), FIntPoint(5, 1), FIntPoint(12, 1) },
				// kelp green; a rounded clearing with the corners overgrown
				FLinearColor(0.88f, 1.06f, 0.84f),
				{ TEXT("----##########----"),
				  TEXT("--##############--"),
				  TEXT("-################-"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("-################-"),
				  TEXT("--##############--"),
				  TEXT("----##########----") } },
			{ TEXT("Sunken Ruins"), TEXT("Two stone pillars split the middle; the edges have crumbled away."), { FIntPoint(0, 10) }, { FIntPoint(17, 2) },
				{ FIntPoint(6, 5), FIntPoint(6, 6), FIntPoint(6, 7), FIntPoint(11, 5), FIntPoint(11, 6), FIntPoint(11, 7),
				  FIntPoint(3, 2), FIntPoint(14, 10), FIntPoint(9, 1), FIntPoint(8, 11), FIntPoint(15, 1), FIntPoint(2, 11) },
				// dusky violet stone; broken edges
				FLinearColor(1.08f, 0.9f, 1.1f),
				{ TEXT("--###---##########"),
				  TEXT("-####---##########"),
				  TEXT("######-###########"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("###########-######"),
				  TEXT("##########---####-"),
				  TEXT("##########---###--") } },
			{ TEXT("Pincer Bay"), TEXT("Two entrances: creatures take turns between the left and the right trench. Both paths must stay open."),
				{ FIntPoint(0, 3), FIntPoint(17, 3) }, { FIntPoint(9, 12) },
				{ FIntPoint(4, 5), FIntPoint(5, 5), FIntPoint(12, 5), FIntPoint(13, 5), FIntPoint(8, 7), FIntPoint(9, 7),
				  FIntPoint(2, 9), FIntPoint(15, 9), FIntPoint(6, 10), FIntPoint(12, 10), FIntPoint(3, 1), FIntPoint(14, 1) },
				// pale turquoise; the bay cuts into the middle of the far side
				FLinearColor(0.88f, 1.07f, 1.04f),
				{ TEXT("-####--------####-"),
				  TEXT("######------######"),
				  TEXT("#######----#######"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("-################-"),
				  TEXT("---############---") },
				{}, { TEXT("left trench"), TEXT("right trench") } },
			{ TEXT("Forked Reef"), TEXT("Two reefs to protect: creatures take turns between the upper and the lower one. Both share your lives."),
				{ FIntPoint(0, 6) }, { FIntPoint(17, 2), FIntPoint(17, 10) },
				{ FIntPoint(7, 5), FIntPoint(7, 6), FIntPoint(7, 7), FIntPoint(9, 5), FIntPoint(9, 6), FIntPoint(9, 7), FIntPoint(12, 2),
				  FIntPoint(12, 10), FIntPoint(3, 11), FIntPoint(3, 1), FIntPoint(14, 4), FIntPoint(14, 8) },
				// rosy sand; the shelf splits into two arms
				FLinearColor(1.12f, 0.92f, 0.98f),
				{ TEXT("--################"),
				  TEXT("-#################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("################--"),
				  TEXT("##############----"),
				  TEXT("#############-----"),
				  TEXT("##############----"),
				  TEXT("################--"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("-#################"),
				  TEXT("--################") },
				{}, { TEXT("upper reef"), TEXT("lower reef") } },
			{ TEXT("Riptide Run"), TEXT("Strong currents: crawlers swept along move 30% faster, crawlers going against the flow 35% slower. Swimmers pass above them."),
				{ FIntPoint(0, 2) }, { FIntPoint(17, 10) },
				{ FIntPoint(5, 4), FIntPoint(6, 4), FIntPoint(11, 8), FIntPoint(12, 8), FIntPoint(2, 8), FIntPoint(15, 4),
				  FIntPoint(8, 0), FIntPoint(14, 0), FIntPoint(3, 12), FIntPoint(9, 12) },
				// clear, cool blue
				FLinearColor(0.9f, 1.02f, 1.12f), {},
				{ TEXT(""),
				  TEXT("    <<<<<<<<<<"),
				  TEXT("    <<<<<<<<<<"),
				  TEXT("    <<<<<<<<<<"),
				  TEXT(""),
				  TEXT(">>>>>>>>>>>>>>>>>>"),
				  TEXT(">>>>>>>>>>>>>>>>>>"),
				  TEXT(">>>>>>>>>>>>>>>>>>"),
				  TEXT(""),
				  TEXT("    <<<<<<<<<<"),
				  TEXT("    <<<<<<<<<<"),
				  TEXT("    <<<<<<<<<<"),
				  TEXT("") } },
			{ TEXT("Ember Vents"), TEXT("Warm vents: attack towers built on a glowing tile attack 30% faster."), { FIntPoint(4, 0) }, { FIntPoint(14, 12) },
				{ FIntPoint(2, 5), FIntPoint(8, 3), FIntPoint(9, 3), FIntPoint(8, 9), FIntPoint(9, 9), FIntPoint(15, 7),
				  FIntPoint(6, 6), FIntPoint(11, 6), FIntPoint(14, 3), FIntPoint(3, 9), FIntPoint(1, 2) },
				// ashen, a little warm; broken corners
				FLinearColor(1.06f, 0.9f, 0.86f),
				{ TEXT("--###########-----"),
				  TEXT("-##############---"),
				  TEXT("################--"),
				  TEXT("#################-"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("##################"),
				  TEXT("-#################"),
				  TEXT("--################"),
				  TEXT("---##############-"),
				  TEXT("-----###########--") },
				{ TEXT(""),
				  TEXT(""),
				  TEXT(""),
				  TEXT("      *    *"),
				  TEXT(""),
				  TEXT(""),
				  TEXT("   *    **    *"),
				  TEXT(""),
				  TEXT(""),
				  TEXT("      *    *"),
				  TEXT(""),
				  TEXT(""),
				  TEXT("") } },
		};
		return Defs;
	}

	int32 GCurrentMap = 0;
	int32 GBoardEpoch = 0;

	const FTDMapDef& MapDef(int32 Index)
	{
		return Maps()[FMath::Clamp(Index, 0, Maps().Num() - 1)];
	}

	/** The special mark on a cell, or a space */
	TCHAR MapMark(int32 Index, const FIntPoint& Cell)
	{
		const TArray<const TCHAR*>& Marks = MapDef(Index).Marks;
		if (!TD::InBounds(Cell) || !Marks.IsValidIndex(Cell.Y) || Cell.X >= FCString::Strlen(Marks[Cell.Y]))
		{
			return TEXT(' ');
		}
		return Marks[Cell.Y][Cell.X];
	}

	const FIntPoint& LaneEnd(const TArray<FIntPoint>& Ends, int32 Lane)
	{
		return Ends[FMath::Clamp(Lane, 0, Ends.Num() - 1)];
	}
}

const TCHAR* TD::MapName(int32 Index) { return MapDef(Index).Name; }
const TCHAR* TD::MapDescription(int32 Index) { return MapDef(Index).Description; }
const TArray<FIntPoint>& TD::MapRocks(int32 Index) { return MapDef(Index).Rocks; }
const TArray<FIntPoint>& TD::MapSpawns(int32 Index) { return MapDef(Index).Spawns; }
const TArray<FIntPoint>& TD::MapGoals(int32 Index) { return MapDef(Index).Goals; }
int32 TD::MapLaneCount(int32 Index) { return FMath::Clamp(FMath::Max(MapDef(Index).Spawns.Num(), MapDef(Index).Goals.Num()), 1, MaxLanes); }

const TCHAR* TD::MapLaneName(int32 Index, int32 Lane)
{
	const TArray<const TCHAR*>& Names = MapDef(Index).LaneNames;
	return Names.IsValidIndex(Lane) ? Names[Lane] : TEXT("");
}

FIntPoint TD::MapCurrent(int32 Index, const FIntPoint& Cell)
{
	switch (MapMark(Index, Cell))
	{
	case TEXT('>'):	return FIntPoint(1, 0);
	case TEXT('<'):	return FIntPoint(-1, 0);
	case TEXT('v'):	return FIntPoint(0, 1);
	case TEXT('^'):	return FIntPoint(0, -1);
	default:		return FIntPoint::ZeroValue;
	}
}

bool TD::IsMapWarm(int32 Index, const FIntPoint& Cell) { return MapMark(Index, Cell) == TEXT('*'); }
bool TD::MapHasFeature(int32 Index) { return MapLaneCount(Index) > 1 || MapDef(Index).Marks.Num() > 0; }
FLinearColor TD::MapTint(int32 Index) { return MapDef(Index).Tint; }

bool TD::IsMapCell(int32 Index, const FIntPoint& Cell)
{
	if (!InBounds(Cell))
	{
		return false;
	}
	const TArray<const TCHAR*>& Shape = MapDef(Index).Shape;
	if (!Shape.IsValidIndex(Cell.Y) || !Shape[Cell.Y])
	{
		return true;
	}
	const TCHAR* Row = Shape[Cell.Y];
	return FCString::Strlen(Row) <= Cell.X || Row[Cell.X] != TEXT('-');
}

bool TD::IsOnBoard(const FIntPoint& Cell) { return IsMapCell(GCurrentMap, Cell); }
void TD::SetMap(int32 Index) { GCurrentMap = FMath::Clamp(Index, 0, MapCount - 1); }
int32 TD::GetMap() { return GCurrentMap; }
int32 TD::LaneCount() { return MapLaneCount(GCurrentMap); }
FIntPoint TD::SpawnCell(int32 Lane) { return LaneEnd(MapDef(GCurrentMap).Spawns, Lane); }
bool TD::IsSpawnCell(const FIntPoint& Cell) { return MapDef(GCurrentMap).Spawns.Contains(Cell); }
FIntPoint TD::NearestSpawnCell(const FIntPoint& Cell)
{
	FIntPoint Best = SpawnCell(0);
	for (int32 Lane = 1; Lane < LaneCount(); ++Lane)
	{
		const FIntPoint Spawn = SpawnCell(Lane);
		if ((Spawn - Cell).SizeSquared() < (Best - Cell).SizeSquared())
		{
			Best = Spawn;
		}
	}
	return Best;
}
bool TD::IsGoalCell(const FIntPoint& Cell) { return MapDef(GCurrentMap).Goals.Contains(Cell); }
FIntPoint TD::SpawnDir(int32 Lane) { return SpawnCell(Lane).X == Cols - 1 ? FIntPoint(-1, 0) : FIntPoint(1, 0); }
bool TD::IsWarmCell(const FIntPoint& Cell) { return IsMapWarm(GCurrentMap, Cell); }

float TD::CurrentSpeedScale(const FIntPoint& Cell, const FIntPoint& Dir)
{
	const FIntPoint Flow = MapCurrent(GCurrentMap, Cell);
	const int32 Along = Flow.X * Dir.X + Flow.Y * Dir.Y;
	return Along > 0 ? CurrentWithSpeed : (Along < 0 ? CurrentAgainstSpeed : 1.0f);
}

int32 TD::BoardEpoch() { return GBoardEpoch; }
void TD::BumpBoardEpoch() { ++GBoardEpoch; }
FIntPoint TD::GoalCell(int32 Lane) { return LaneEnd(MapDef(GCurrentMap).Goals, Lane); }

FVector TD::CellToWorld(const FIntPoint& Cell, float Z)
{
	// board is centered on the world origin
	const float X = (Rows * 0.5f - Cell.Y - 0.5f) * TileSize;
	const float Y = (Cell.X - Cols * 0.5f + 0.5f) * TileSize;
	return FVector(X, Y, Z);
}

FIntPoint TD::WorldToCell(const FVector& World)
{
	const int32 Col = FMath::FloorToInt(World.Y / TileSize + Cols * 0.5f);
	const int32 Row = FMath::FloorToInt(Rows * 0.5f - World.X / TileSize);
	return FIntPoint(Col, Row);
}

FVector TD::GridDirToWorld(const FIntPoint& Dir)
{
	return FVector(-Dir.Y, Dir.X, 0.0f).GetSafeNormal();
}

const FTDTowerDef& TD::Tower(ETDTowerType Type)
{
	return GTowers[FMath::Clamp((int32)Type, 0, (int32)ETDTowerType::Count - 1)];
}

const FTDEnemyDef& TD::Enemy(ETDEnemyType Type)
{
	return GEnemies[(int32)Type];
}

float TD::TowerDamage(ETDTowerType Type, int32 Level)
{
	return Tower(Type).Damage * (1.0f + 0.10f * (Level - 1));
}

float TD::TowerDamageSpread(ETDTowerType Type)
{
	switch (Type)
	{
	case ETDTowerType::Archerfish:		return 0.10f;	// a sniper: almost every hit the same
	case ETDTowerType::Jelly:		return 0.15f;
	case ETDTowerType::Mantis:		return 0.15f;	// a trained punch
	case ETDTowerType::Lionfish:	return 0.20f;	// the venom does the steady work
	case ETDTowerType::Thresher:		return 0.25f;
	case ETDTowerType::Octopus:		return 0.30f;	// thrown stones of any size
	case ETDTowerType::Puffer:		return 0.40f;	// bombs land anywhere
	case ETDTowerType::Eel:			return 0.50f;	// lightning is wild
	default:						return 0.0f;
	}
}

float TD::TowerRange(ETDTowerType Type, int32 Level)
{
	// levels past 20 add half as much, so the higher cap doesn't undo the range cut
	return Tower(Type).Range + 0.05f * (FMath::Min(Level, 20) - 1) + 0.025f * FMath::Max(Level - 20, 0);
}

float TD::TowerRate(ETDTowerType Type, int32 Level)
{
	return Tower(Type).Rate * (1.0f + TowerRatePerLevel * (Level - 1));
}

const TCHAR* TD::DamageTypeName(ETDDamageType Type)
{
	switch (Type)
	{
	case ETDDamageType::Light:	return TEXT("Light");
	case ETDDamageType::Normal:	return TEXT("Normal");
	case ETDDamageType::Heavy:	return TEXT("Heavy");
	default:					return TEXT("None");
	}
}

const TCHAR* TD::ArmorTypeName(ETDArmorType Type)
{
	switch (Type)
	{
	case ETDArmorType::Light:	return TEXT("Light");
	case ETDArmorType::Heavy:	return TEXT("Heavy");
	default:					return TEXT("Normal");
	}
}

float TD::DamageTypeMultiplier(ETDDamageType Damage, ETDArmorType Armor)
{
	// rows: armor Light / Normal / Heavy, columns: damage Light / Normal / Heavy
	static const float Table[3][3] =
	{
		{ 1.0f, 1.1f, 1.2f },
		{ 0.8f, 1.0f, 1.1f },
		{ 0.6f, 0.8f, 1.0f },
	};
	if (Damage == ETDDamageType::None)
	{
		return 1.0f;
	}
	return Table[(int32)Armor][(int32)Damage];
}

FLinearColor TD::EnemyIconColor(ETDEnemyType Type)
{
	switch (Type)
	{
	case ETDEnemyType::Crab:		return FLinearColor(1.0f, 0.45f, 0.15f);
	case ETDEnemyType::Piranha:		return FLinearColor(0.85f, 0.25f, 0.2f);
	case ETDEnemyType::Turtle:		return FLinearColor(0.3f, 0.6f, 0.25f);
	case ETDEnemyType::Manta:		return FLinearColor(0.35f, 0.4f, 0.55f);
	case ETDEnemyType::Kraken:		return FLinearColor(0.6f, 0.25f, 0.8f);
	case ETDEnemyType::SeaStar:		return FLinearColor(1.0f, 0.6f, 0.3f);
	case ETDEnemyType::Cuttlefish:	return FLinearColor(0.9f, 0.75f, 0.55f);
	case ETDEnemyType::ShockEel:	return FLinearColor(0.3f, 0.75f, 0.85f);
	case ETDEnemyType::HorseshoeCrab:	return FLinearColor(0.62f, 0.5f, 0.25f);
	case ETDEnemyType::CleanerShrimp:	return FLinearColor(1.0f, 0.3f, 0.35f);
	case ETDEnemyType::Parrotfish:	return FLinearColor(0.15f, 0.8f, 0.7f);
	case ETDEnemyType::Nautilus:	return FLinearColor(0.95f, 0.55f, 0.35f);
	case ETDEnemyType::Anglerfish:	return FLinearColor(0.45f, 0.9f, 0.75f);
	case ETDEnemyType::Megalodon:	return FLinearColor(0.5f, 0.62f, 0.75f);
	default:						return FLinearColor::White;
	}
}

float TD::WaveHealthMultiplier(int32 Wave)
{
	// endless mode keeps the normal curve going and compounds on top of it (the factor is 1 up to the final wave)
	const float N = (float)(Wave - 1);
	return (1.0f + N * 0.2f + N * N * 0.016f + N * N * N * WaveHealthCubic) * WavePressure(Wave) * EndlessHealthFactor(Wave);
}

float TD::WavePressure(int32 Wave)
{
	const int32 W = FMath::Min(Wave, FinalWave);
	return FMath::Pow(WavePressureMid, (float)FMath::Max(0, W - WavePressureMidFrom)) * WavePressureLatePart(Wave);
}

float TD::WavePressureLatePart(int32 Wave)
{
	const int32 W = FMath::Min(Wave, FinalWave);
	return FMath::Pow(WavePressureLate, (float)FMath::Max(0, W - WavePressureLateFrom))
		* FMath::Pow(WavePressureFinal, (float)FMath::Max(0, W - WavePressureFinalFrom));
}

float TD::EndlessHealthFactor(int32 Wave)
{
	return FMath::Pow(1.09f, (float)FMath::Min(EndlessWaves(Wave), 700));	// capped well short of float overflow
}

float TD::EndlessSpeedMultiplier(int32 Wave)
{
	return 1.0f + FMath::Min(0.75f, 0.015f * EndlessWaves(Wave));
}

float TD::EndlessArmorBonus(int32 Wave)
{
	return 0.5f * EndlessWaves(Wave);
}

namespace
{
	float GViewWidth = 1300.0f;
}

void TD::SetViewWidth(float Width) { GViewWidth = Width; }
float TD::ViewWidth() { return GViewWidth; }

TD::FTDDeathPose TD::DeathPose(float Alpha, bool bSwimming)
{
	const float A = FMath::Clamp(Alpha, 0.0f, 1.0f);
	FTDDeathPose Pose;
	// the killing blow squashes the body for the first eighth
	constexpr float Impact = 0.12f;
	if (A < Impact)
	{
		Pose.Squash = 1.0f - 0.22f * FMath::Sin(PI * A / Impact);
	}
	// shrinks a little while it sinks, so it slips away instead of clipping through the floor
	Pose.Scale = 1.0f - 0.35f * FMath::SmoothStep(0.6f, 1.0f, A);
	if (bSwimming)
	{
		// rolls belly-up while spiralling down to the floor, then a little way into it; fins go slack
		Pose.Drop = FMath::InterpEaseIn(0.0f, 1.0f, FMath::Min(1.0f, A / 0.8f), 1.6f);
		Pose.Spin = 400.0f * FMath::InterpEaseOut(0.0f, 1.0f, A, 1.5f);
		Pose.Roll = 160.0f * FMath::InterpEaseInOut(0.0f, 1.0f, FMath::Min(1.0f, A / 0.7f), 2.0f);
		Pose.Sink = 30.0f * FMath::SmoothStep(0.75f, 1.0f, A);
		Pose.Limp = FMath::Min(1.0f, A / 0.5f);
	}
	else
	{
		// thrown up and flipped onto its back in the first 35%, lands with a squash and a rocking settle, then sinks into the sand
		constexpr float Flip = 0.35f;
		const float F = FMath::Min(1.0f, A / Flip);
		Pose.Hop = 14.0f * FMath::Sin(PI * F);
		Pose.Roll = 170.0f * FMath::InterpEaseOut(0.0f, 1.0f, F, 2.0f);
		if (A > Flip)
		{
			const float T = A - Flip;
			Pose.Roll += 14.0f * FMath::Sin(T * 28.0f) * FMath::Exp(-T * 9.0f);
			if (T < 0.12f)
			{
				Pose.Squash = 1.0f - 0.15f * FMath::Sin(PI * T / 0.12f);
			}
		}
		Pose.Sink = 48.0f * FMath::SmoothStep(0.45f, 1.0f, A);
		Pose.Limp = FMath::InterpEaseOut(0.0f, 1.0f, FMath::Min(1.0f, A / 0.4f), 2.0f);
	}
	return Pose;
}

float TD::RecoilCurve(float U)
{
	if (U <= 0.0f || U >= 1.0f)
	{
		return 0.0f;
	}
	constexpr float Snap = 0.08f;
	if (U < Snap)
	{
		return FMath::SmoothStep(0.0f, Snap, U);
	}
	// a damped spring back to rest, dipping just past it once
	const float T = (U - Snap) / (1.0f - Snap);
	return FMath::Exp(-4.5f * T) * FMath::Cos(T * 2.4f * PI) * (1.0f - T);
}

float TD::SpawnPopScale(float Age)
{
	if (Age >= SpawnPopSeconds)
	{
		return 1.0f;
	}
	// ease-out-back from 30% size
	const float T = FMath::Max(0.0f, Age) / SpawnPopSeconds - 1.0f;
	constexpr float C1 = 1.70158f;
	const float Back = 1.0f + (C1 + 1.0f) * T * T * T + C1 * T * T;
	return 0.3f + 0.7f * Back;
}

float TD::ModifierChance(int32 Wave)
{
	if (Wave < 6)
	{
		return 0.0f;
	}
	const float Bonus = Run().ModifierChanceBonus();
	const float Late = ModifierChanceLatePerWave * FMath::Clamp(Wave - ModifierChanceLateFrom, 0, FinalWave - ModifierChanceLateFrom);
	const float Normal = FMath::Min(ModifierChanceCap + Bonus, ModifierChanceBase + Bonus + ModifierChancePerWave * Wave) + Late;
	return FMath::Min(0.75f + Bonus, Normal + 0.01f * EndlessWaves(Wave));
}

UMaterialInstanceDynamic* TD::MakeColorMaterial(UObject* Outer, const FLinearColor& Color)
{
	UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(GetBaseMaterial(), Outer);
	if (MID)
	{
		MID->SetVectorParameterValue(ColorParam, Color);
	}
	return MID;
}

UMaterialInterface* TD::SharedColorMaterial(const FLinearColor& Color)
{
	static TMap<uint64, TStrongObjectPtr<UMaterialInstanceDynamic>> Cache;

	// quantize to 1/128 so slightly different random tints share a material
	auto Q = [](float V) { return (uint64)FMath::Clamp(FMath::RoundToInt(V * 128.0f), 0, 0xFFFF); };
	const uint64 Key = Q(Color.R) | (Q(Color.G) << 16) | (Q(Color.B) << 32) | (Q(Color.A) << 48);

	if (const TStrongObjectPtr<UMaterialInstanceDynamic>* Found = Cache.Find(Key))
	{
		if (Found->IsValid())
		{
			return Found->Get();
		}
	}

	const FLinearColor Quantized(Q(Color.R) / 128.0f, Q(Color.G) / 128.0f, Q(Color.B) / 128.0f, Q(Color.A) / 128.0f);
	UMaterialInstanceDynamic* MID = MakeColorMaterial(GetTransientPackage(), Quantized);
	Cache.Add(Key, TStrongObjectPtr<UMaterialInstanceDynamic>(MID));
	return MID;
}

UStaticMeshComponent* TD::AddShape(AActor* Owner, USceneComponent* Parent, ETDShape Shape, const FVector& Location, const FVector& Size,
	const FLinearColor& Color, const FRotator& Rotation, UMaterialInterface* SharedMaterial)
{
	UStaticMeshComponent* Comp = NewObject<UStaticMeshComponent>(Owner);
	Comp->SetStaticMesh(GetShapeMesh(Shape, Size.GetMax()));
	Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Comp->SetGenerateOverlapEvents(false);
	Comp->SetCanEverAffectNavigation(false);
	Comp->SetupAttachment(Parent ? Parent : Owner->GetRootComponent());
	Comp->SetRelativeLocationAndRotation(Location, Rotation);
	Comp->SetRelativeScale3D(Size / 100.0f);
	// tiny details (eyes, tips, pips) don't need their own shadow draws
	Comp->SetCastShadow(Size.GetMax() >= 16.0f);
	Comp->SetMaterial(0, SharedMaterial ? SharedMaterial : SharedColorMaterial(Color));
	Comp->RegisterComponent();
	Owner->AddInstanceComponent(Comp);
	return Comp;
}

void TD::SetShapeColor(UStaticMeshComponent* Shape, const FLinearColor& Color)
{
	if (!Shape)
	{
		return;
	}

	UMaterialInstanceDynamic* MID = Cast<UMaterialInstanceDynamic>(Shape->GetMaterial(0));
	if (!MID || MID->GetOuter() != Shape)
	{
		MID = UMaterialInstanceDynamic::Create(GetBaseMaterial(), Shape);
		Shape->SetMaterial(0, MID);
	}
	MID->SetVectorParameterValue(ColorParam, Color);
}

USceneComponent* TD::AddPivot(AActor* Owner, USceneComponent* Parent, const FVector& Location)
{
	USceneComponent* Pivot = NewObject<USceneComponent>(Owner);
	Pivot->SetupAttachment(Parent ? Parent : Owner->GetRootComponent());
	Pivot->SetRelativeLocation(Location);
	Pivot->RegisterComponent();
	Owner->AddInstanceComponent(Pivot);
	return Pivot;
}
