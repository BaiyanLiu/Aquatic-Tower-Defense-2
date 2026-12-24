// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#include "TDTower.h"
#include "TDAudio.h"
#include "TDEnemy.h"
#include "TDGameMode.h"
#include "TDGrid.h"
#include "TDProjectile.h"
#include "TDFx.h"
#include "TDRules.h"
#include "TDRun.h"
#include "TDMastery.h"
#include "TDModels.h"
#include "TDModelDetail.h"
#include "AquaticTowerDefense.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"

namespace
{
	/** Ghost previews are washed out towards a pale aqua; real towers keep the meshes' own materials */
	TFunction<FLinearColor(const FLinearColor&, uint8)> GhostRecolor(bool bGhost)
	{
		if (!bGhost)
		{
			return nullptr;
		}
		return [](const FLinearColor& Color, uint8 Flags) { return FMath::Lerp(Color, FLinearColor(0.75f, 1.0f, 0.95f), 0.5f); };
	}

	constexpr float EelJumpRange = 1.9f;	// tiles

	/** Round stone platform every tower stands on */
	constexpr float PlinthHeight = 34.0f;

	/** Models are built facing the bottom left of the screen: the camera looks along yaw 45, so screen down-left is world -Y.
	 *  The whole model (ModelBase) is turned, so the turret's own yaw stays relative to it. Attack towers then turn their turret
	 *  to the creature entrance (FaceEntrance) until they first aim. */
	constexpr float TowerFacingYaw = -90.0f;

	// merged mesh keys
	constexpr uint64 PlatformKey = 1;
	// (10-99 and 9000-9199 held the plain pips and badges before the low detail look was removed)
	constexpr uint64 DetailedPipsKeyBase = 9200;	// the pips set in bezels, clear of the enemies' shadow blob (200)
	constexpr uint64 DetailedFormBadgeKeyBase = 9300;	// + form (1 or 2) + 10 x advanced form (1 or 2)
	constexpr uint64 DetailedMasteryKeyBase = 9400;	// + mastery rank (1-5)

	static_assert((int32)ETDModel::AcidVentBlack - (int32)ETDModel::ArcherfishTwin + 1 == ((int32)ETDTowerType::AcidVent - (int32)ETDTowerType::Archerfish + 1) * TD::FormsPerTower,
		"two form models per tower, in tower order");

	static_assert((int32)ETDModel::AcidVentSulfur - (int32)ETDModel::ArcherfishSchool + 1 == (int32)ETDAdvForm::Count - 1,
		"four advanced form models per tower, in ETDAdvForm order");

	/** The tower's model, or once it has specialised its form's (two per tower, in TD::Form order after the base models), or its advanced form's */
	ETDModel TowerModel(ETDTowerType Type, int32 Form, int32 Advanced = 0)
	{
		const ETDAdvForm Adv = TD::AdvancedFormId(Type, Form, Advanced);
		if (Adv != ETDAdvForm::None)
		{
			return (ETDModel)((int32)ETDModel::ArcherfishSchool + (int32)Adv - 1);
		}
		if (Form >= 1 && Form <= TD::FormsPerTower && Type >= ETDTowerType::Archerfish && Type <= ETDTowerType::AcidVent)
		{
			const int32 Index = (int32)ETDModel::ArcherfishTwin + ((int32)Type - (int32)ETDTowerType::Archerfish) * TD::FormsPerTower + (Form - 1);
			return (ETDModel)Index;
		}
		switch (Type)
		{
		case ETDTowerType::Jelly:		return ETDModel::Jelly;
		case ETDTowerType::Puffer:		return ETDModel::Puffer;
		case ETDTowerType::Eel:			return ETDModel::Eel;
		case ETDTowerType::Mantis:		return ETDModel::Mantis;
		case ETDTowerType::Octopus:		return ETDModel::Octopus;
		case ETDTowerType::Lionfish:		return ETDModel::Lionfish;
		case ETDTowerType::Thresher:		return ETDModel::Thresher;
		case ETDTowerType::Humpback:	return ETDModel::Humpback;
		case ETDTowerType::AcidVent:	return ETDModel::AcidVent;
		default:						return ETDModel::Archerfish;
		}
	}

	/** Gold pips in front of a tower show its level tier */
	constexpr int32 LevelsPerPip = 4;
	constexpr int32 PipCount = TD::MaxTowerLevel / LevelsPerPip;
	constexpr float EelJumpFalloff = 0.85f;
	/** Where the Capacitor Eel's arcs meet, inside its head, relative to the Anim pivot (END in Tools/atdm_tweaks/capacitor_rods.py) */
	const FVector EelArcAnchor(6.0, 0.0, 114.0);
	/** Share of an octopus arm's throw (0.25 s) spent swinging forward, so the arc shows before it springs back */
	constexpr float OctopusThrowRise = 0.25f;
	constexpr float JellySlowDuration = 1.3f;
	constexpr float MantisStun = 0.3f;
	constexpr float AuraPulseInterval = 3.0f;
	constexpr int32 VentMainPuffs = 5;

	// skill indices per tower type (see TDItems.cpp)
	constexpr int32 ArcherfishPiercingJet = 0, ArcherfishQuickSpit = 1, ArcherfishToxicSpit = 2;
	constexpr int32 JellyDeepSting = 0, JellyNeurotoxin = 1, JellyWideBloom = 2;
	constexpr int32 PufferBigSpines = 0, PufferShrapnel = 1, PufferConcussion = 2;
	constexpr int32 EelOvercharge = 0, EelParalyze = 1, EelConductor = 2;
	constexpr int32 MantisClubs = 0, MantisShell = 1, MantisEyes = 2;
	constexpr int32 OctopusRough = 0, OctopusArms = 1, OctopusThrow = 2;
	constexpr int32 LionfishVenom = 0, LionfishLingering = 1, LionfishForager = 2;
	constexpr int32 ThresherSerrated = 0, ThresherTeeth = 1, ThresherSnout = 2;
	constexpr int32 HumpbackMelody = 0, HumpbackChannel = 1, HumpbackSongs = 2;
	constexpr int32 VentAcid = 0, VentSilt = 1, VentGrowth = 2;
}

ATDTower::ATDTower()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ATDTower::InitTower(ETDTowerType InType, const FIntPoint& InCell, bool bInGhost)
{
	Type = InType;
	Cell = InCell;
	bGhost = bInGhost;
	Level = 1;
	Xp = 0.0f;
	SkillPoints = CanProgress() ? 1 : 0;
	SkillRanks.Init(0, TD::SkillsPerTower);
	Equipped.SetNum((int32)ETDItemSlot::Count);
	Cooldown = 0.25f;
	AnimTime = FMath::FRandRange(0.0f, 10.0f);
	PulseCooldown = FMath::FRandRange(0.0f, AuraPulseInterval);

	BuildVisuals();
	if (!bGhost)
	{
		FaceEntrance(Cell);	// (the ghost turns as it moves from tile to tile, see ATDGrid::UpdatePreview)
	}
	RecalculateStats();
	UpdateLevelPips();
	UpdateMasteryTrim();

	// walls have no animation or attack
	if (Type == ETDTowerType::Wall)
	{
		SetActorTickEnabled(false);
	}
}

// ---------------------------------------------------------------------------------------------
// Visuals
// ---------------------------------------------------------------------------------------------

namespace
{
	/** Each map's stone for the tower platforms */
	struct FPlatformStyle
	{
		FLinearColor Stone;
		FLinearColor Top;
		FLinearColor Moss;
		FLinearColor MossDark;
		int32 Map = 0;
	};

	/** 0 Reef Channel: pale sandstone, 1 Twin Trench: dark basalt, 2 Kelp Crossing: coral-crusted, 3 Sunken Ruins: ancient tiles,
	 *  4 Pincer Bay: sea-worn limestone, 5 Forked Reef: rosy coral stone, 6 Riptide Run: blue slate, 7 Ember Vents: scorched rock.
	 *  Abyss tiers darken it in step with the water (TD::AbyssTint and a little less light). */
	FPlatformStyle PlatformStyle(int32 Map, int32 Tier)
	{
		FPlatformStyle Style;
		Style.Map = Map;
		switch (Map)
		{
		case 0:
			// warm enough to stay sandstone under the teal water light
			Style.Stone = FLinearColor(0.7f, 0.54f, 0.36f);
			Style.Top = FLinearColor(0.82f, 0.66f, 0.46f);
			Style.Moss = FLinearColor(0.42f, 0.47f, 0.28f);
			Style.MossDark = FLinearColor(0.33f, 0.39f, 0.22f);
			break;
		case 1:
			Style.Stone = FLinearColor(0.147f, 0.163f, 0.187f);
			Style.Top = FLinearColor(0.241f, 0.257f, 0.281f);
			Style.Moss = FLinearColor(0.097f, 0.252f, 0.305f);
			Style.MossDark = FLinearColor(0.067f, 0.179f, 0.222f);
			break;
		case 2:
			Style.Stone = FLinearColor(0.302f, 0.335f, 0.37f);
			Style.Top = FLinearColor(0.38f, 0.419f, 0.46f);
			Style.Moss = FLinearColor(0.2f, 0.42f, 0.22f);
			Style.MossDark = FLinearColor(0.14f, 0.32f, 0.17f);
			break;
		case 4:
			Style.Stone = FLinearColor(0.46f, 0.52f, 0.5f);
			Style.Top = FLinearColor(0.6f, 0.66f, 0.62f);
			Style.Moss = FLinearColor(0.2f, 0.44f, 0.38f);
			Style.MossDark = FLinearColor(0.14f, 0.34f, 0.3f);
			break;
		case 5:
			Style.Stone = FLinearColor(0.5f, 0.36f, 0.36f);
			Style.Top = FLinearColor(0.64f, 0.48f, 0.46f);
			Style.Moss = FLinearColor(0.34f, 0.4f, 0.26f);
			Style.MossDark = FLinearColor(0.26f, 0.32f, 0.2f);
			break;
		case 6:
			Style.Stone = FLinearColor(0.22f, 0.3f, 0.4f);
			Style.Top = FLinearColor(0.32f, 0.42f, 0.54f);
			Style.Moss = FLinearColor(0.12f, 0.36f, 0.36f);
			Style.MossDark = FLinearColor(0.08f, 0.27f, 0.28f);
			break;
		case 7:
			Style.Stone = FLinearColor(0.2f, 0.165f, 0.155f);
			Style.Top = FLinearColor(0.31f, 0.265f, 0.245f);
			Style.Moss = FLinearColor(0.36f, 0.24f, 0.1f);
			Style.MossDark = FLinearColor(0.26f, 0.16f, 0.07f);
			break;
		default:
			Style.Stone = FLinearColor(0.4f, 0.36f, 0.44f);
			Style.Top = FLinearColor(0.52f, 0.48f, 0.56f);
			Style.Moss = FLinearColor(0.22f, 0.38f, 0.3f);
			Style.MossDark = FLinearColor(0.16f, 0.29f, 0.23f);
			break;
		}
		const FLinearColor Depth = TD::AbyssTint(Tier) * (1.0f - 0.15f * TD::AbyssDepth(Tier));
		for (FLinearColor* Color : { &Style.Stone, &Style.Top, &Style.Moss, &Style.MossDark })
		{
			*Color = FLinearColor(Color->R * Depth.R, Color->G * Depth.G, Color->B * Depth.B, 1.0f);
		}
		return Style;
	}

	/** The detailed tower platform: two courses of dressed stone blocks around the side, flagstones on top, moss and pebbles at the foot,
	 *  plus each map's own touch (coral crust, inlaid tiles) */
	void AddPlatformTexture(TArray<FTDMergedPart>& Platform, const FPlatformStyle& Style, float Shade)
	{
		FRandomStream Rand(4127);
		auto Add = [&Platform](ETDShape Shape, const FVector& At, const FVector& Size, const FLinearColor& Color, float Yaw = 0.0f, float Pitch = 0.0f)
		{
			FTDMergedPart& Part = Platform.AddDefaulted_GetRef();
			Part.Shape = Shape;
			Part.Location = At;
			Part.Size = Size;
			Part.Color = Color;
			Part.Rotation = FRotator(Pitch, Yaw, 0.0f).Quaternion();
		};
		auto Tone = [&Rand](const FLinearColor& C, float Low, float High)
		{
			const float F = Rand.FRandRange(Low, High);
			return FLinearColor(C.R * F, C.G * F * Rand.FRandRange(0.97f, 1.03f), C.B * F, 1.0f);
		};

		// side: two courses of blocks, the upper one offset by half a block
		constexpr int32 Blocks = 12;
		const float Courses[2][2] = { { 4.5f, 17.0f }, { 17.5f, 29.5f } };
		for (int32 c = 0; c < 2; ++c)
		{
			const float Bottom = Courses[c][0], Top = Courses[c][1];
			for (int32 i = 0; i < Blocks; ++i)
			{
				const float A = 2.0f * PI * (i + (c == 1 ? 0.5f : 0.0f)) / Blocks + Rand.FRandRange(-0.02f, 0.02f);
				const float Width = 2.0f * PI * 45.0f / Blocks - Rand.FRandRange(1.0f, 2.2f);
				const float Proud = Rand.FRandRange(0.0f, 0.8f);
				Add(ETDShape::Cube, FVector(FMath::Cos(A) * (44.6f + Proud), FMath::Sin(A) * (44.6f + Proud), (Bottom + Top) * 0.5f),
					FVector(3.0f, Width, Top - Bottom - Rand.FRandRange(0.4f, 1.0f)), Tone(Style.Stone, 0.82f, 1.12f), FMath::RadiansToDegrees(A));
			}
		}

		// top: flagstones in two rings around the tower's footprint
		const struct { int32 Count; float Radius; float Depth; } Rings[] = { { 10, 37.5f, 13.5f }, { 7, 23.0f, 13.0f } };
		for (const auto& Ring : Rings)
		{
			const float Offset = Rand.FRand();
			for (int32 i = 0; i < Ring.Count; ++i)
			{
				const float A = 2.0f * PI * (i + Offset) / Ring.Count;
				const float Width = 2.0f * PI * Ring.Radius / Ring.Count - Rand.FRandRange(1.3f, 2.4f);
				Add(ETDShape::Cube, FVector(FMath::Cos(A) * Ring.Radius, FMath::Sin(A) * Ring.Radius, PlinthHeight + Rand.FRandRange(0.2f, 0.6f)),
					FVector(Ring.Depth - Rand.FRandRange(0.5f, 1.5f), Width, 1.6f), Tone(Style.Top, 0.86f, 1.1f), FMath::RadiansToDegrees(A),
					Rand.FRandRange(-1.5f, 1.5f));
			}
		}

		// everything so far is stone (the platform's layers, the blocks and the flagstones)
		auto MarkFrom = [&Platform](int32 First, ETDSurface Surface)
		{
			for (int32 i = First; i < Platform.Num(); ++i)
			{
				Platform[i].Surface = Surface;
			}
		};
		MarkFrom(0, ETDSurface::Stone);

		// moss creeping over the rim and down the side
		const int32 FirstMoss = Platform.Num();
		// each patch is a few overlapping cushions sunk into the blocks, so it reads as grown with an uneven edge, not painted on
		const FLinearColor Moss(Style.Moss.R * 0.88f, Style.Moss.G * 0.88f, Style.Moss.B * 0.88f, 1.0f);
		const FLinearColor MossDark(Style.MossDark.R * 0.88f, Style.MossDark.G * 0.88f, Style.MossDark.B * 0.88f, 1.0f);
		for (int32 i = 0; i < 4; ++i)
		{
			const float A = 2.0f * PI * (i + Rand.FRandRange(0.0f, 0.6f)) / 4.0f;
			const FLinearColor Color = (i % 2) ? Moss : MossDark;
			const float Yaw = FMath::RadiansToDegrees(A);
			auto At = [](float Angle, float R, float Z) { return FVector(FMath::Cos(Angle) * R, FMath::Sin(Angle) * R, Z); };
			Add(ETDShape::Sphere, At(A, 43.5f, PlinthHeight - 0.4f), FVector(10.0f, 14.0f, 3.6f), Color, Yaw);
			Add(ETDShape::Sphere, At(A, 44.6f, PlinthHeight - 5.0f), FVector(7.0f, 11.0f, 10.0f), Color, Yaw);
			Add(ETDShape::Sphere, At(A + 0.1f, 44.8f, PlinthHeight - 10.5f), FVector(6.5f, 7.5f, 7.5f), Color, Yaw);
			Add(ETDShape::Sphere, At(A - 0.08f, 45.0f, PlinthHeight - 14.0f), FVector(6.0f, 5.5f, 5.0f), Color, Yaw);
		}

		MarkFrom(FirstMoss, ETDSurface::Moss);

		// pebbles and a little sand at the foot
		const int32 FirstPebble = Platform.Num();
		for (int32 i = 0; i < 14; ++i)
		{
			const float A = Rand.FRand() * 2.0f * PI;
			const float R = Rand.FRandRange(46.5f, 49.0f);
			const float Size = Rand.FRandRange(2.5f, 4.5f);
			Add(ETDShape::Sphere, FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, Size * 0.3f), FVector(Size, Size * Rand.FRandRange(0.7f, 1.0f), Size * 0.6f),
				Tone(Style.Stone, 0.75f, 1.25f), Rand.FRand() * 180.0f);
		}
		// a few bigger stones half buried against the foot, to break up the outline
		for (int32 i = 0; i < 6; ++i)
		{
			const float A = 2.0f * PI * (i + Rand.FRandRange(0.1f, 0.8f)) / 6.0f;
			const float R = Rand.FRandRange(46.0f, 47.0f);
			const float Size = Rand.FRandRange(5.0f, 7.0f);
			Add(ETDShape::Sphere, FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, Size * 0.25f), FVector(Size, Size * Rand.FRandRange(0.75f, 0.95f), Size * 0.65f),
				Tone(Style.Stone, 0.7f, 1.15f), Rand.FRand() * 180.0f);
		}

		MarkFrom(FirstPebble, ETDSurface::Stone);

		// the higher-detail touches: a skirt of sand with shells and tufts of sea grass at the foot, and dark mortar lines between the courses
		{
			const int32 FirstSand = Platform.Num();
			// sand drifted against the foot: a thin skirt just past the base, under a ring of low mounds of varied size so the edge is uneven
			// part of the way to the map's stone, so on the dark maps it doesn't read as a pale plate under the plinth
			const FLinearColor SandColor = FMath::Lerp(FLinearColor(0.55f, 0.47f, 0.33f), FLinearColor(Style.Stone.R, Style.Stone.G, Style.Stone.B, 1.0f), 0.4f) * Shade;
			Add(ETDShape::Cylinder, FVector(0.0f, 0.0f, 0.5f), FVector(95.5f, 95.5f, 1.0f), SandColor);
			constexpr int32 Mounds = 16;
			for (int32 i = 0; i < Mounds; ++i)
			{
				const float A = 2.0f * PI * (i + Rand.FRandRange(-0.25f, 0.25f)) / Mounds;
				const float R = Rand.FRandRange(45.0f, 46.5f);
				const float Long = Rand.FRandRange(10.0f, 19.0f), Across = Rand.FRandRange(5.0f, 7.0f), Tall = Rand.FRandRange(2.4f, 4.2f);
				Add(ETDShape::Sphere, FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 0.3f), FVector(Across, Long, Tall), Tone(SandColor, 0.92f, 1.06f), FMath::RadiansToDegrees(A));
			}
			MarkFrom(FirstSand, ETDSurface::Sand);
			const int32 FirstMortar = Platform.Num();
			const FLinearColor Mortar(Style.Stone.R * 0.45f, Style.Stone.G * 0.45f, Style.Stone.B * 0.45f, 1.0f);
			Add(ETDShape::Cylinder, FVector(0.0f, 0.0f, 17.2f), FVector(90.6f, 90.6f, 0.9f), Mortar);
			Add(ETDShape::Cylinder, FVector(0.0f, 0.0f, 4.2f), FVector(90.6f, 90.6f, 0.9f), Mortar);
			MarkFrom(FirstMortar, ETDSurface::Stone);
			const int32 FirstShell = Platform.Num();
			for (int32 i = 0; i < 6; ++i)
			{
				const float A = Rand.FRand() * 2.0f * PI;
				const float R = Rand.FRandRange(47.5f, 49.0f);
				Add(ETDShape::Sphere, FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 1.4f), FVector(4.0f, 3.6f, 1.6f), FLinearColor(0.95f, 0.8f, 0.7f) * Shade, FMath::RadiansToDegrees(A));
			}
			MarkFrom(FirstShell, ETDSurface::Shell);
			const int32 FirstGrass = Platform.Num();
			for (int32 t = 0; t < 4; ++t)
			{
				const float A = Rand.FRand() * 2.0f * PI;
				for (int32 k = 0; k < 5; ++k)
				{
					const float Lean = (k - 2) * 12.0f;
					const float Height = Rand.FRandRange(8.0f, 14.0f);
					const FQuat Q = FQuat(FVector::UpVector, A) * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Lean));
					FTDMergedPart& Blade = Platform.AddDefaulted_GetRef();
					Blade.Shape = ETDShape::Cone;
					Blade.Location = FVector(FMath::Cos(A) * 47.5f, FMath::Sin(A) * 47.5f, 0.0f) + Q.RotateVector(FVector(0.0f, 0.0f, Height * 0.5f));
					Blade.Size = FVector(1.6f, 0.6f, Height);
					Blade.Rotation = Q;
					Blade.Color = FLinearColor(0.18f, 0.42f, 0.2f) * Shade;
				}
			}
			MarkFrom(FirstGrass, ETDSurface::Skin);
		}

		const int32 FirstMapTouch = Platform.Num();
		if (Style.Map == 2 || Style.Map == 5)
		{
			// coral crust: clumps of two or three knobs of pink, orange and violet coral on the side and over the rim
			const FLinearColor Corals[] = { FLinearColor(0.95f, 0.42f, 0.5f), FLinearColor(1.0f, 0.58f, 0.28f), FLinearColor(0.62f, 0.4f, 0.9f), FLinearColor(0.95f, 0.75f, 0.6f) };
			constexpr int32 Clumps = 7;
			for (int32 i = 0; i < Clumps; ++i)
			{
				const float A = 2.0f * PI * (i + Rand.FRandRange(0.0f, 0.7f)) / Clumps;
				const bool bRim = i % 3 == 0;
				const float Z = bRim ? PlinthHeight + 0.5f : Rand.FRandRange(9.0f, PlinthHeight - 7.0f);
				const int32 Knobs = 2 + (i % 2);
				const FLinearColor Color = Corals[i % 4];
				for (int32 k = 0; k < Knobs; ++k)
				{
					const float KA = A + (k - 0.5f * (Knobs - 1)) * 0.085f + Rand.FRandRange(-0.02f, 0.02f);
					const float Size = Rand.FRandRange(8.0f, 12.0f) * (k == 0 ? 1.0f : 0.85f);
					// side knobs are half sunk into the blocks; rim knobs sit just inside the edge
					const float R = bRim ? 41.0f : 45.0f;
					const float KZ = Z + (k == 1 ? Size * 0.45f : (k == 2 ? -Size * 0.35f : 0.0f));
					const float F = Rand.FRandRange(0.9f, 1.08f);
					Add(ETDShape::Sphere, FVector(FMath::Cos(KA) * R, FMath::Sin(KA) * R, KZ), FVector(Size * 0.8f, Size, Size * 0.85f),
						FLinearColor(Color.R * F, Color.G * F, Color.B * F, 1.0f) * Shade, FMath::RadiansToDegrees(KA));
				}
			}
			MarkFrom(FirstMapTouch, ETDSurface::Coral);
		}
		else if (Style.Map == 3)
		{
			// ancient tiles: a frieze of alternating teal and gold tiles inlaid in the capstone's side, a thin gold band under it and a
			// gold ring around the rim (all where the tower's own base can't hide them)
			constexpr int32 Tiles = 20;
			for (int32 i = 0; i < Tiles; ++i)
			{
				const float A = 2.0f * PI * i / Tiles;
				Add(ETDShape::Cube, FVector(FMath::Cos(A) * 46.6f, FMath::Sin(A) * 46.6f, PlinthHeight - 2.0f), FVector(1.6f, 2.0f * PI * 46.6f / Tiles - 2.2f, 2.8f),
					(i % 2 ? FLinearColor(0.2f, 0.55f, 0.55f) : FLinearColor(0.78f, 0.62f, 0.3f)) * Shade, FMath::RadiansToDegrees(A));
				Platform.Last().Surface = i % 2 ? ETDSurface::Plain : ETDSurface::Brass;
			}
			constexpr int32 Bands = 28;
			for (int32 i = 0; i < Bands; ++i)
			{
				const float A = 2.0f * PI * i / Bands;
				Add(ETDShape::Cube, FVector(FMath::Cos(A) * 46.3f, FMath::Sin(A) * 46.3f, PlinthHeight - 4.2f), FVector(1.4f, 2.0f * PI * 46.3f / Bands + 0.4f, 0.9f),
					FLinearColor(0.78f, 0.62f, 0.3f) * Shade, FMath::RadiansToDegrees(A));
				Platform.Last().Surface = ETDSurface::Brass;
				Add(ETDShape::Cube, FVector(FMath::Cos(A) * 45.3f, FMath::Sin(A) * 45.3f, PlinthHeight + 0.3f), FVector(1.5f, 2.0f * PI * 45.3f / Bands + 0.4f, 0.8f),
					FLinearColor(0.78f, 0.62f, 0.3f) * Shade, FMath::RadiansToDegrees(A));
				Platform.Last().Surface = ETDSurface::Brass;
			}
		}
		else if (Style.Map == 1 || Style.Map == 7)
		{
			// basalt: a few pale mineral glints in the dark stone (embers in the scorched rock)
			for (int32 i = 0; i < 6; ++i)
			{
				const float A = 2.0f * PI * (i + Rand.FRandRange(0.0f, 0.7f)) / 6.0f;
				const float Size = Rand.FRandRange(3.0f, 4.0f);
				Add(ETDShape::Sphere, FVector(FMath::Cos(A) * 46.0f, FMath::Sin(A) * 46.0f, Rand.FRandRange(7.0f, PlinthHeight - 6.0f)), FVector(Size * 0.7f, Size, Size * 0.85f),
					(Style.Map == 7 ? FLinearColor(0.95f, 0.42f, 0.12f) : FLinearColor(0.72f, 0.78f, 0.84f)) * Shade, FMath::RadiansToDegrees(A));
				Platform.Last().Surface = ETDSurface::Metal;
			}
		}

		for (FTDMergedPart& Part : Platform)
		{
			Part.bDetailed = true;
		}
	}
}

namespace
{
	/** The round stone platform every tower stands on: each map has its own stone, a little darker per Abyss tier; one cached mesh per map and tier,
	 *  and another for the placement ghosts, whose tint needs a section per colour */
	const FTDMergedMesh& PlatformMesh(bool bGhost)
	{
		TArray<FTDMergedPart> Platform;
		auto Layer = [&Platform](float Z, float Diameter, float Height, const FLinearColor& Color)
		{
			FTDMergedPart& Part = Platform.AddDefaulted_GetRef();
			Part.Shape = ETDShape::Cylinder;
			Part.Location = FVector(0, 0, Z);
			Part.Size = FVector(Diameter, Diameter, Height);
			Part.Color = Color;
		};
		const int32 Map = FMath::Clamp(TD::GetMap(), 0, TD::MapCount - 1);
		const int32 Tier = FMath::Clamp(TD::Run().Tier, 0, TD::MaxAbyssTier);
		const FPlatformStyle Style = PlatformStyle(Map, Tier);
		const float Shade = 1.0f - 0.15f * TD::AbyssDepth(Tier);
		Layer(2.0f, 94.0f, 4.0f, Style.Stone);
		Layer((PlinthHeight - 3.0f) * 0.5f, 90.0f, PlinthHeight - 3.0f, Style.Stone);
		Layer(PlinthHeight - 2.0f, 93.0f, 4.0f, Style.Top);
		const uint64 StyleBits = ((uint64)(Map + 1) << 42) | ((uint64)Tier << 46);
		AddPlatformTexture(Platform, Style, Shade);
		for (FTDMergedPart& Part : Platform)
		{
			Part.bVertexColor = !bGhost;	// about 80 shades of stone, sand and moss
		}
		return TD::GetMergedMesh(TD::MakeMergedKey(PlatformKey | ((bGhost ? 1ull : 3ull) << 40) | StyleBits), Platform);
	}
}

void ATDTower::BuildVisuals()
{
	USceneComponent* Root = GetRootComponent();
	const bool G = bGhost;

	switch (Type)
	{
	case ETDTowerType::Wall:
	{
		SetWallLinks(0);
		break;
	}

	default:
	{
		// every tower stands on a round stone platform, and its model sits on top
		TD::AddMergedMesh(this, Root, PlatformMesh(G), !G, GhostRecolor(G));
		BuildTowerModel();
		break;
	}
	}
}

void ATDTower::BuildTowerModel()
{
	const bool G = bGhost;
	ModelBase = TD::AddPivot(this, GetRootComponent(), FVector(0, 0, PlinthHeight));
	ModelBase->SetRelativeRotation(FRotator(0.0f, TowerFacingYaw, 0.0f));
	ModelForm = G ? 0 : Form;
	ModelAdvanced = G ? 0 : AdvancedForm;
	FTDModelOptions Options;
	Options.MinSize = 2.5f;
	Options.Recolor = GhostRecolor(G);
	Options.bShadows = !G;
	const FTDModelInstance Model = TD::BuildModel(this, ModelBase, TowerModel(Type, ModelForm, ModelAdvanced), Options);
	if (ModelForm != 0 && ModelAdvanced == 0)
	{
		// the two advanced forms it can take next are big models (about a third of a second each to build), so they're made ready now
		for (int32 Next = 1; Next <= TD::FormsPerTower; ++Next)
		{
			TD::RequestModelAsync(TowerModel(Type, ModelForm, Next), Options.MinSize);
		}
	}
	AnimPivot = Model.Find(TEXT("Anim"));
	Spinner = Model.Find(TEXT("Spinner"));
	Muzzle = Model.Find(TEXT("Muzzle"));
	Muzzle2 = Model.Find(TEXT("Muzzle2"));	// the second fish of the Twin Archers
	Muzzle3 = Model.Find(TEXT("Muzzle3"));	// and the Archer School's third
	Tail = Model.Find(TEXT("Tail"));
	Tail2 = Model.Find(TEXT("Tail2"));
	Tail3 = Model.Find(TEXT("Tail3"));
	for (USceneComponent* Thrower : Model.FindAll(TEXT("Thrower")))
	{
		Throwers.Add(Thrower);
		ThrowKicks.Add(0.0f);
	}
	for (USceneComponent* Tentacle : Model.FindAll(TEXT("Tentacle")))
	{
		Tentacles.Add(Tentacle);
	}
	for (USceneComponent* Club : Model.FindAll(TEXT("Club")))
	{
		Clubs.Add(Club);
	}
	for (USceneComponent* Arc : Model.FindAll(TEXT("Arc")))
	{
		Arcs.Add(Arc);
	}
	for (USceneComponent* Puff : Model.FindAll(TEXT("Puff")))
	{
		Puffs.Add(Puff);
		PuffBases.Add(Puff->GetRelativeLocation());
	}
	if (Type == ETDTowerType::AcidVent && Puffs.Num() > 0 && !bGhost)
	{
		// the vent's plume reads as smoke, not solid balls: soft see-through puffs in the form's own colour
		// (acid yellow-green, the Cold Seep's pale shimmer, the Black Smoker's sooty grey)
		const FLinearColor SmokeColor = ModelForm == 1 ? FLinearColor(0.72f, 0.86f, 0.9f) : (ModelForm == 2 ? FLinearColor(0.16f, 0.15f, 0.17f) : FLinearColor(0.62f, 0.78f, 0.36f));
		// low opacity per puff: the puffs overlap, so a stack of them still builds up to a visible plume (user asked for semi-transparent smoke)
		UMaterialInterface* Smoke = TD::SharedFxMaterial(SmokeColor, ModelForm == 2 ? 0.32f : 0.22f);
		for (USceneComponent* Puff : Puffs)
		{
			TArray<USceneComponent*> PuffMeshes;
			Puff->GetChildrenComponents(true, PuffMeshes);
			for (USceneComponent* Child : PuffMeshes)
			{
				if (UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Child))
				{
					for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
					{
						Mesh->SetMaterial(Slot, Smoke);
					}
					Mesh->SetCastShadow(false);
				}
			}
		}
	}

	if (Type == ETDTowerType::Eel && !bGhost && AnimPivot)
	{
		Light = NewObject<UPointLightComponent>(this);
		Light->SetupAttachment(AnimPivot);
		Light->SetRelativeLocation(FVector(10, 0, 116));
		Light->SetIntensity(5500.0f);
		Light->SetAttenuationRadius(260.0f);
		// the Storm Eel glows cyan and the Overload Eel orange, but its Capacitor form electric blue
		const bool bCapacitor = ModelForm == 2 && ModelAdvanced == 1;
		Light->SetLightColor(bCapacitor ? FLinearColor(0.35f, 0.7f, 1.0f) : ModelForm == 1 ? FLinearColor(0.5f, 0.9f, 1.0f) : ModelForm == 2 ? FLinearColor(1.0f, 0.5f, 0.15f) : FLinearColor(1.0f, 0.95f, 0.35f));
		Light->SetCastShadows(false);
		Light->RegisterComponent();
		AddInstanceComponent(Light);
	}
	if (AnimPivot)
	{
		AnimBase = AnimPivot->GetRelativeLocation();
	}
	if (!bGhost)
	{
		MeasureModelTops();
	}
}

float ATDTower::MeasureTop() const
{
	// the drawn parts only: shadow copies are hidden in game, and badges or pips that are switched off don't count
	float Top = 0.0f;
	TInlineComponentArray<UPrimitiveComponent*> Comps(this);
	for (const UPrimitiveComponent* Comp : Comps)
	{
		if (Comp && Comp->IsRegistered() && Comp->IsVisible() && !Comp->bHiddenInGame)
		{
			Top = FMath::Max(Top, (float)(Comp->Bounds.GetBox().Max.Z - GetActorLocation().Z));
		}
	}
	return Top;
}

void ATDTower::GetModelTops(float& OutRest, float& OutMotion) const
{
	// a wall never moves, and its pieces change with its neighbours
	OutRest = ModelBase ? ModelRestTop : MeasureTop();
	OutMotion = ModelBase ? ModelMotionTop : OutRest;
}

void ATDTower::MeasureModelTops()
{
	ModelRestTop = ModelMotionTop = MeasureTop();
	auto Sample = [this]() { ModelMotionTop = FMath::Max(ModelMotionTop, MeasureTop()); };

	// smoke at its fullest, just before it thins away
	for (int32 i = 0; i < Puffs.Num(); ++i)
	{
		const FVector Rest = Puffs[i]->GetRelativeScale3D();
		Puffs[i]->SetRelativeLocation(PuffBases[i] + FVector(0, 0, 0.8f * (i < VentMainPuffs ? 74.0f : 30.0f)));
		Puffs[i]->SetRelativeScale3D(FVector(2.0f));
		Sample();
		Puffs[i]->SetRelativeLocation(PuffBases[i]);
		Puffs[i]->SetRelativeScale3D(Rest);
	}
	if (!AnimPivot)
	{
		return;
	}

	// holds the model in the highest poses Tick gives it, one after another (keep these in step with the motion there)
	const FTransform PivotRest = AnimPivot->GetRelativeTransform();
	float Lift = 1.5f;
	FVector Scale = FVector::OneVector;
	float Lean = 0.0f;			// degrees, for the whole body
	float TailSwing = 0.0f;		// degrees of pitch either way
	float FinSwing = 0.0f;		// degrees of roll either way
	switch (Type)
	{
	case ETDTowerType::Jelly:		Lift = 11.0f; Scale = FVector(0.85f, 0.85f, 1.18f); break;
	case ETDTowerType::Puffer:		Scale = FVector(1.43f); break;
	case ETDTowerType::Lionfish:	Scale = FVector(1.18f); FinSwing = 5.0f; break;
	case ETDTowerType::Eel:			Scale = FVector(1.0f, 1.0f, 1.18f); Lean = 4.0f; break;
	case ETDTowerType::Humpback:	Lift = 7.0f; Scale = FVector(1.05f); TailSwing = 21.0f; FinSwing = 26.0f; break;
	case ETDTowerType::Archerfish:	Lean = 11.5f; break;
	case ETDTowerType::Mantis:		TailSwing = 16.0f; FinSwing = 17.0f; break;
	case ETDTowerType::Thresher:	TailSwing = (ModelForm == 2 || Adv == ETDAdvForm::Cyclone) ? 55.0f : 22.0f; FinSwing = 13.0f; break;
	default:						break;
	}

	auto Swing = [&Sample](USceneComponent* Part, const FQuat& A, const FQuat& B)
	{
		const FQuat Rest = Part->GetRelativeRotation().Quaternion();
		Part->SetRelativeRotation(A);
		Sample();
		Part->SetRelativeRotation(B);
		Sample();
		Part->SetRelativeRotation(Rest);
	};
	auto Roll = [](float Degrees) { return FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Degrees)); };
	auto Pitch = [](float Degrees) { return FQuat(FVector::YAxisVector, FMath::DegreesToRadians(Degrees)); };

	AnimPivot->SetRelativeLocation(PivotRest.GetLocation() + FVector(0, 0, Lift));
	AnimPivot->SetRelativeScale3D(PivotRest.GetScale3D() * Scale);
	Sample();
	if (Lean > 0.0f)
	{
		Swing(AnimPivot, PivotRest.GetRotation() * Pitch(Lean), PivotRest.GetRotation() * Pitch(-Lean));
	}
	if (Tail && TailSwing > 0.0f)
	{
		Swing(Tail, Pitch(TailSwing), Pitch(-TailSwing));
	}
	if (FinSwing > 0.0f)
	{
		for (USceneComponent* Fin : Tentacles)
		{
			Swing(Fin, Roll(FinSwing), Roll(-FinSwing));
		}
	}
	for (USceneComponent* Thrower : Throwers)
	{
		Swing(Thrower, Pitch(78.5f), Pitch(-30.0f));
	}
	for (USceneComponent* Club : Clubs)
	{
		Swing(Club, Pitch(35.0f), Pitch(-53.0f));
	}
	AnimPivot->SetRelativeTransform(PivotRest);
}

void ATDTower::FaceEntrance(const FIntPoint& InCell)
{
	if (!AnimPivot || !IsAttackTower())
	{
		return;
	}
	const FVector ToEntrance = TD::CellToWorld(TD::NearestSpawnCell(InCell)) - TD::CellToWorld(InCell);
	if (!ToEntrance.IsNearlyZero())
	{
		FRotator Rotation = AnimPivot->GetRelativeRotation();
		Rotation.Yaw = FRotator::NormalizeAxis(ToEntrance.Rotation().Yaw - TowerFacingYaw);
		AnimPivot->SetRelativeRotation(Rotation);
	}
}

float ATDTower::GetFacingYaw() const
{
	return FRotator::NormalizeAxis(TowerFacingYaw + (AnimPivot ? AnimPivot->GetRelativeRotation().Yaw : 0.0f));
}

void ATDTower::RebuildTowerModel()
{
	if (!ModelBase || bGhost || (ModelForm == Form && ModelAdvanced == AdvancedForm))
	{
		return;
	}

	// the new model keeps the old one's facing (towards the entrance, or its last target)
	const float KeptYaw = AnimPivot ? AnimPivot->GetRelativeRotation().Yaw : 0.0f;

	// the old model's pivots and meshes (and the eel's light) all hang off ModelBase
	TArray<USceneComponent*> Old;
	ModelBase->GetChildrenComponents(true, Old);
	for (USceneComponent* Comp : Old)
	{
		if (Comp)
		{
			Comp->DestroyComponent();
		}
	}
	ModelBase->DestroyComponent();
	ModelBase = nullptr;
	AnimPivot = nullptr;
	Spinner = nullptr;
	Muzzle = nullptr;
	Muzzle2 = nullptr;
	Muzzle3 = nullptr;
	Tail = nullptr;
	Tail2 = nullptr;
	Tail3 = nullptr;
	Light = nullptr;
	Throwers.Reset();
	ThrowKicks.Reset();
	NextThrower = 0;
	Tentacles.Reset();
	Clubs.Reset();
	Arcs.Reset();
	Puffs.Reset();
	PuffBases.Reset();

	const double Start = FPlatformTime::Seconds();
	BuildTowerModel();
	if (AnimPivot && IsAttackTower())
	{
		FRotator Rotation = AnimPivot->GetRelativeRotation();
		Rotation.Yaw = KeptYaw;
		AnimPivot->SetRelativeRotation(Rotation);
	}
	UE_LOG(LogAquaticTowerDefense, Log, TEXT("Rebuilt the %s model for form %d / advanced %d in %.1f ms"), TD::Tower(Type).Name, Form, AdvancedForm, (FPlatformTime::Seconds() - Start) * 1000.0);
}

namespace
{
	// the Coral Wall's pieces under Content/ATDModels, sculpted by Tools/realistic_models/coralwall.py
	const TCHAR* const WallCores[] = { TEXT("WallCore0"), TEXT("WallCore1"), TEXT("WallCore2"), TEXT("WallCore3") };
	/** Which way each centre's tube sponges point, in degrees */
	constexpr float WallSpongeYaw[] = { 132.0f, 40.0f, 206.0f, 298.0f };
	/** Ridges from the middle of a tile past its edge, along +X: with a sea fan, staghorn coral, anemones, a sea fan, staghorn coral */
	const TCHAR* const WallArms[] = { TEXT("WallArm0"), TEXT("WallArm1"), TEXT("WallArm2"), TEXT("WallArm3"), TEXT("WallArm4") };
	/** Lower ridges past a tile's corner, along +X */
	const TCHAR* const WallCorners[] = { TEXT("WallCorner0"), TEXT("WallCorner1") };

	// the way each link bit points (see ATDGrid::GetWallLinks; grid column is world +Y, grid row is world -X)
	constexpr float WallLinkYaw[8] = { 90.0f, -90.0f, 180.0f, 0.0f, 135.0f, 45.0f, -135.0f, -45.0f };
	const FIntPoint WallLinkStep[8] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } };
	/** The two straight links beside each diagonal one */
	constexpr uint8 WallLinkSides[4] = { 1 | 4, 1 | 8, 2 | 4, 2 | 8 };

	/** One piece of a wall and how far it is turned */
	struct FWallPiece
	{
		const TCHAR* Name;
		float Yaw;
	};

	uint32 WallHash(const FIntPoint& Cell, int32 Salt)
	{
		return HashCombine(GetTypeHash(Cell), GetTypeHash(Salt * 7919));
	}

	/** A centre, a ridge towards each linked wall, and a low ridge towards a diagonal one that no wall beside it already joins (or that
	 *  fills the middle of a square of four) */
	void PickWallPieces(const FIntPoint& Cell, uint8 Mask, TArray<FWallPiece>& Pieces)
	{
		auto HasDiagonal = [Mask](int32 d)
		{
			const uint8 Sides = Mask & WallLinkSides[d];
			return (Mask & (16 << d)) && (Sides == 0 || Sides == WallLinkSides[d]);
		};

		// the centre's sponges keep to the way the tile's hash picks, and move on only when a ridge is there
		const int32 Core = FMath::Abs(Cell.X * 3 + Cell.Y * 7) % UE_ARRAY_COUNT(WallCores);
		const int32 First = WallHash(Cell, 1) % 8;
		int32 Free = First;
		for (int32 i = 0; i < 8; ++i)
		{
			const int32 Bit = (First + i * 3) % 8;	// (3 steps through all eight)
			if (Bit < 4 ? !(Mask & (1 << Bit)) : !HasDiagonal(Bit - 4))
			{
				Free = Bit;
				break;
			}
		}
		Pieces.Add({ WallCores[Core], WallLinkYaw[Free] - WallSpongeYaw[Core] });

		for (int32 d = 0; d < 8; ++d)
		{
			if (d < 4 ? !(Mask & (1 << d)) : !HasDiagonal(d - 4))
			{
				continue;
			}
			// both walls of a link agree on its pick and take neighbouring entries, so its two ridges carry different corals
			const FIntPoint Other = Cell + WallLinkStep[d];
			const bool bFirst = Cell.X != Other.X ? Cell.X < Other.X : Cell.Y < Other.Y;
			const uint32 Pick = WallHash(bFirst ? Cell : Other, 2 + (Cell.X != Other.X ? 1 : 0) + (Cell.Y != Other.Y ? 2 : 0)) + (bFirst ? 0 : 1);
			Pieces.Add({ d < 4 ? WallArms[Pick % UE_ARRAY_COUNT(WallArms)] : WallCorners[Pick % UE_ARRAY_COUNT(WallCorners)], WallLinkYaw[d] });
		}
	}
}

void ATDTower::SetWallLinks(uint8 Mask)
{
	if (Type != ETDTowerType::Wall || Mask == WallLinks)
	{
		return;
	}
	WallLinks = Mask;
	ShowWallMesh();
}

void ATDTower::ShowWallMesh()
{
	for (UStaticMeshComponent* Part : WallParts)
	{
		TD::DestroyMergedMesh(Part);
	}
	WallParts.Reset();
	TArray<FWallPiece> Pieces;
	PickWallPieces(Cell, WallLinks, Pieces);
	for (const FWallPiece& Piece : Pieces)
	{
		if (const FTDMergedMesh* Merged = TD::GetBakedPropMesh(Piece.Name))
		{
			UStaticMeshComponent* Part = TD::AddMergedMesh(this, GetRootComponent(), *Merged, !bGhost, GhostRecolor(bGhost));
			Part->SetRelativeRotation(FRotator(0.0f, Piece.Yaw, 0.0f));
			WallParts.Add(Part);
		}
	}
}

void ATDTower::AddWallPieces(TArray<FString>& BakedProps)
{
	auto Add = [&BakedProps](TConstArrayView<const TCHAR*> Names)
	{
		for (const TCHAR* Name : Names)
		{
			BakedProps.Add(Name);
		}
	};
	Add(WallCores);
	Add(WallArms);
	Add(WallCorners);
}

namespace
{
	/** The level pips: one per tier along the front rim of the platform */
	TArray<FTDMergedPart> PipParts(int32 Tiers)
	{
		TArray<FTDMergedPart> Parts;
		auto Add = [&Parts](ETDShape Shape, const FVector& At, const FVector& Size, const FLinearColor& Color, ETDSurface Surface)
		{
			FTDMergedPart& Part = Parts.AddDefaulted_GetRef();
			Part.Shape = Shape;
			Part.Location = At;
			Part.Size = Size;
			Part.Color = Color;
			Part.Surface = Surface;
			Part.bDetailed = true;
		};
		for (int32 i = 0; i < Tiers; ++i)
		{
			// a polished gold pearl seated in a dark bezel ringed with tiny beads
			const float Angle = 180.0f + (i - (PipCount - 1) * 0.5f) * 15.0f;
			const FVector At = FRotator(0, Angle, 0).RotateVector(FVector(40, 0, PlinthHeight + 2.0f));
			Add(ETDShape::Sphere, At, FVector(8.5f, 8.5f, 7.5f), FLinearColor(1.0f, 0.8f, 0.25f), ETDSurface::Brass);
			Add(ETDShape::Cylinder, At - FVector(0, 0, 2.0f), FVector(12.0f, 12.0f, 3.0f), FLinearColor(0.12f, 0.1f, 0.08f), ETDSurface::Metal);
			for (int32 b = 0; b < 8; ++b)
			{
				Add(ETDShape::Sphere, At + FRotator(0, 45.0f * b, 0).RotateVector(FVector(6.2f, 0, -0.8f)), FVector(2.0f), FLinearColor(0.9f, 0.7f, 0.3f), ETDSurface::Brass);
			}
		}
		return Parts;
	}

	/** The badge of a form (1 or 2) and its advanced form (0 for none) */
	TArray<FTDMergedPart> FormBadgeParts(int32 Form, int32 AdvancedForm)
	{
		// a glowing band around the platform and a gem on its back rim, in the form's colour
		const FLinearColor Color = TD::FormColor(Form);
		TArray<FTDMergedPart> Parts;
		FTDMergedPart& Band = Parts.AddDefaulted_GetRef();
		Band.Shape = ETDShape::Cylinder;
		Band.Mat = ETDPartMaterial::Glow;
		Band.Location = FVector(0, 0, PlinthHeight - 9.0f);
		Band.Size = FVector(92.0f, 92.0f, 4.0f);
		Band.Color = Color;
		FTDMergedPart& Gem = Parts.AddDefaulted_GetRef();
		Gem.Shape = ETDShape::Sphere;
		Gem.Mat = ETDPartMaterial::Glow;
		Gem.Location = FVector(-40.0f, 0.0f, PlinthHeight + 8.0f);
		Gem.Size = FVector(11.0f, 11.0f, 17.0f);
		Gem.Color = Color;
		{
			// the gem cut into facets and held in a gold setting with four prongs; gold studs along the glowing band
			const FVector GemAt = Gem.Location;
			for (int32 f = 0; f < 6; ++f)
			{
				FTDMergedPart& Facet = Parts.AddDefaulted_GetRef();
				Facet.Shape = ETDShape::Cube;
				Facet.Mat = ETDPartMaterial::Glow;
				Facet.Location = GemAt + FRotator(0, 60.0f * f, 0).RotateVector(FVector(3.2f, 0, 0));
				Facet.Rotation = FRotator(0, 60.0f * f, 0).Quaternion();
				Facet.Size = FVector(1.2f, 5.5f, 13.0f);
				Facet.Color = FMath::Lerp(Color, FLinearColor::White, 0.35f);
			}
			FTDMergedPart& Cup = Parts.AddDefaulted_GetRef();
			Cup.Shape = ETDShape::Cylinder;
			Cup.Location = GemAt - FVector(0, 0, 8.0f);
			Cup.Size = FVector(13.0f, 13.0f, 4.0f);
			Cup.Color = FLinearColor(0.85f, 0.65f, 0.28f);
			Cup.Surface = ETDSurface::Brass;
			for (int32 k = 0; k < 4; ++k)
			{
				FTDMergedPart& Prong = Parts.AddDefaulted_GetRef();
				Prong.Shape = ETDShape::Cylinder;
				Prong.Location = GemAt + FRotator(0, 45.0f + 90.0f * k, 0).RotateVector(FVector(5.2f, 0, -3.0f));
				Prong.Rotation = (FRotator(0, 45.0f + 90.0f * k, 0).Quaternion() * FRotator(-14.0f, 0, 0).Quaternion());
				Prong.Size = FVector(1.6f, 1.6f, 9.0f);
				Prong.Color = FLinearColor(0.9f, 0.72f, 0.32f);
				Prong.Surface = ETDSurface::Brass;
			}
			for (int32 k = 0; k < 16; ++k)
			{
				FTDMergedPart& Stud = Parts.AddDefaulted_GetRef();
				Stud.Shape = ETDShape::Sphere;
				Stud.Location = FRotator(0, 22.5f * k + 11.25f, 0).RotateVector(FVector(46.5f, 0, PlinthHeight - 9.0f));
				Stud.Size = FVector(3.0f, 3.0f, 3.0f);
				Stud.Color = FLinearColor(0.9f, 0.72f, 0.32f);
				Stud.Surface = ETDSurface::Brass;
			}
		}

		if (AdvancedForm != 0)
		{
			// an advanced form adds a smaller gem either side of the first, in the advanced form's shade of the form colour
			const FLinearColor Shade = FMath::Lerp(Color, AdvancedForm == 1 ? FLinearColor::White : FLinearColor(0.05f, 0.05f, 0.2f), 0.3f);
			for (int32 Side = -1; Side <= 1; Side += 2)
			{
				const FVector At = FRotator(0, 180.0f + Side * 24.0f, 0).RotateVector(FVector(40.5f, 0, 0)) + FVector(0, 0, PlinthHeight + 4.0f);
				FTDMergedPart& Small = Parts.AddDefaulted_GetRef();
				Small.Shape = ETDShape::Sphere;
				Small.Mat = ETDPartMaterial::Glow;
				Small.Location = At;
				Small.Size = FVector(7.0f, 7.0f, 11.0f);
				Small.Color = Shade;
				FTDMergedPart& Seat = Parts.AddDefaulted_GetRef();
				Seat.Shape = ETDShape::Cylinder;
				Seat.Location = At - FVector(0, 0, 5.5f);
				Seat.Size = FVector(9.0f, 9.0f, 3.0f);
				Seat.Color = FLinearColor(0.85f, 0.65f, 0.28f);
				Seat.Surface = ETDSurface::Brass;
			}
		}

		for (FTDMergedPart& Part : Parts)
		{
			Part.bDetailed = true;
		}
		return Parts;
	}

	uint64 FormBadgeKey(int32 Form, int32 AdvancedForm)
	{
		return TD::MakeMergedKey(DetailedFormBadgeKeyBase + Form + 10 * AdvancedForm);
	}

	/** The trim of a mastery rank (1 and up) */
	TArray<FTDMergedPart> MasteryTrimParts(int32 Rank)
	{
		// metal bands round the plinth, each with a glowing line of the rank's colour, covering more of its side with every rank: one band to
		// about half way up on Bronze, two to three quarters on Silver, three up to the rim on Gold and Abyssal. Leviathan has its
		// own outline: glowing crystal spikes round a deep red base. Abyssal and Leviathan shine softly on the floor. The form badge's
		// gems on top of the plinth stay clear of the trim, and the colours are clear of the teal and violet forms.
		const FLinearColor Color = TD::MasteryColor(Rank);
		const FLinearColor Bright = FMath::Lerp(Color, FLinearColor::White, 0.15f);
		const bool bLeviathan = Rank >= 5;
		const ETDPartMaterial BandMat = bLeviathan ? ETDPartMaterial::Glow : ETDPartMaterial::Lit;
		TArray<FTDMergedPart> Parts;
		auto Add = [&Parts](ETDShape Shape, ETDPartMaterial Mat, const FVector& At, const FVector& Size, const FLinearColor& PartColor) -> FTDMergedPart&
		{
			FTDMergedPart& Part = Parts.AddDefaulted_GetRef();
			Part.Shape = Shape;
			Part.Mat = Mat;
			Part.Location = At;
			Part.Size = Size;
			Part.Color = PartColor;
			return Part;
		};
		auto Ring = [&Add](ETDPartMaterial Mat, float Z, float Diameter, float Height, const FLinearColor& PartColor) -> FTDMergedPart&
		{
			return Add(ETDShape::Cylinder, Mat, FVector(0, 0, Z), FVector(Diameter, Diameter, Height), PartColor);
		};

		// a dark seat behind the bands, so they read on pale sandstone as well as on basalt
		const float SeatTop = Rank >= 3 ? 32.0f : (Rank == 2 ? 25.5f : 16.5f);
		Ring(ETDPartMaterial::Lit, SeatTop * 0.5f + 0.25f, 99.0f, SeatTop - 0.5f, bLeviathan ? FLinearColor(0.16f, 0.005f, 0.02f) : FLinearColor(0.04f, 0.05f, 0.06f));
		auto Band = [&Ring, &Color, &Bright, BandMat](float Z, float Diameter, float Height)
		{
			FTDMergedPart& Metal = Ring(BandMat, Z, Diameter, Height, Color);
			if (BandMat == ETDPartMaterial::Lit)
			{
				Metal.Surface = ETDSurface::Brass;
			}
			Ring(ETDPartMaterial::Glow, Z, Diameter + 1.0f, Height * 0.4f, Bright);
		};
		if (Rank >= 3)
		{
			Band(6.0f, 101.0f, 10.0f);
			if (!bLeviathan)
			{
				Band(17.5f, 100.0f, 5.0f);
			}
			Band(27.5f, 100.0f, 7.0f);
		}
		else if (Rank == 2)
		{
			Band(7.0f, 101.0f, 12.0f);
			Band(20.5f, 100.0f, 8.0f);
		}
		else
		{
			Band(8.0f, 101.0f, 13.0f);
		}

		// a row of glowing beads round the top band
		for (int32 k = 0; k < 32; ++k)
		{
			Add(ETDShape::Sphere, ETDPartMaterial::Glow, FRotator(0, 11.25f * k, 0).RotateVector(FVector(49.6f, 0, SeatTop)), FVector(3.2f), Bright);
		}

		if (bLeviathan)
		{
			// crystal spikes, tall and short in turn, leaning out a little, each with a pale core on its outer face. They end at the
			// plinth's rim, clear of the model and of the form badge's gems.
			constexpr int32 Spikes = 32;
			for (int32 i = 0; i < Spikes; ++i)
			{
				const float Yaw = 360.0f * i / Spikes;
				const bool bTall = i % 2 == 0;
				const float Height = bTall ? 33.0f : 18.0f;
				const float Width = bTall ? 8.5f : 6.5f;
				const FQuat Lean = FRotator(0, Yaw, 0).Quaternion() * FRotator(-9.0f, 0, 0).Quaternion();
				const FVector Foot = FRotator(0, Yaw, 0).RotateVector(FVector(49.0f, 0, 1.0f));
				Add(ETDShape::Cone, ETDPartMaterial::Glow, Foot + Lean.RotateVector(FVector(0, 0, Height * 0.5f)), FVector(Width, Width, Height), Color).Rotation = Lean;
				Add(ETDShape::Cone, ETDPartMaterial::Glow, Foot + Lean.RotateVector(FVector(Width * 0.3f, 0, Height * 0.42f)), FVector(Width * 0.55f, Width * 0.55f, Height * 0.8f),
					FLinearColor(1.0f, 0.68f, 0.55f)).Rotation = Lean;
			}
		}
		if (Rank >= 4)
		{
			// light on the floor, fading outwards in steps (crimson stands out more on the teal floor, so it gets less)
			for (int32 i = 0; i < 4; ++i)
			{
				Ring(ETDPartMaterial::Glass, 0.8f + 0.2f * i, 134.0f - 8.0f * i, 0.2f, FLinearColor(Color.R, Color.G, Color.B, bLeviathan ? 0.07f : 0.09f));
			}
		}
		return Parts;
	}
}

void ATDTower::PrewarmBoardMeshes()
{
	TD::PrewarmShadowMesh(PlatformMesh(false));
	PlatformMesh(true);

	// the pips, badges and trims are made ready in the background (merging a trim on the spot stops the game for 25 to 45 ms)
	for (int32 Tiers = 1; Tiers <= PipCount; ++Tiers)
	{
		TD::RequestMergedMeshAsync(TD::MakeMergedKey(DetailedPipsKeyBase + Tiers), PipParts(Tiers));
	}
	for (int32 BadgeForm = 1; BadgeForm <= TD::FormsPerTower; ++BadgeForm)
	{
		for (int32 Advanced = 0; Advanced <= TD::FormsPerTower; ++Advanced)
		{
			TD::RequestMergedMeshAsync(FormBadgeKey(BadgeForm, Advanced), FormBadgeParts(BadgeForm, Advanced));
		}
	}
	for (int32 Rank = 1; Rank <= TD::MasteryRankCount; ++Rank)
	{
		TD::RequestDetailedMeshAsync(DetailedMasteryKeyBase + Rank, MasteryTrimParts(Rank));
	}
}

void ATDTower::UpdateLevelPips()
{
	// one pip per tier of LevelsPerPip levels along the front rim of the platform; the tower also grows a little with each level
	SetActorScale3D(FVector(1.0f + 0.005f * (Level - 1)));
	const int32 Tiers = FMath::Min(PipCount, 1 + (Level - 1) / LevelsPerPip);
	if (Type == ETDTowerType::Wall || bGhost || Tiers == ShownPips)
	{
		return;
	}
	ShownPips = Tiers;

	const FTDMergedMesh& Merged = TD::GetMergedMesh(TD::MakeMergedKey(DetailedPipsKeyBase + Tiers), PipParts(Tiers));
	if (LevelPips)
	{
		LevelPips->SetStaticMesh(Merged.Mesh);
	}
	else
	{
		LevelPips = TD::AddMergedMesh(this, GetRootComponent(), Merged, false);
	}
}

// ---------------------------------------------------------------------------------------------
// Stats
// ---------------------------------------------------------------------------------------------

void ATDTower::RecalculateStats()
{
	FTDItemBonus Bonus;
	for (const FTDItem& Item : Equipped)
	{
		if (Item.IsValid())
		{
			for (const FTDAffix& Affix : Item.Affixes)
			{
				if (TD::AffixApplies(Affix.Type, Type))
				{
					Bonus.Add(Affix);
				}
			}
		}
	}

	// continuous skills in old-rank units (rank 5 = 7 of the old ranks), whole-number skills through TD::SkillCount
	auto R = [this](int32 Index) { return TD::SkillPower(GetSkillRank(Index)); };
	const bool bArcherfish = Type == ETDTowerType::Archerfish;
	const bool bJelly = Type == ETDTowerType::Jelly;
	const bool bPuffer = Type == ETDTowerType::Puffer;
	const bool bEel = Type == ETDTowerType::Eel;
	const bool bMantis = Type == ETDTowerType::Mantis;
	const bool bOctopus = Type == ETDTowerType::Octopus;
	const bool bLionfish = Type == ETDTowerType::Lionfish;
	const bool bThresher = Type == ETDTowerType::Thresher;
	const bool bHumpback = Type == ETDTowerType::Humpback;
	const bool bVent = Type == ETDTowerType::AcidVent;

	Stats = FTDTowerStats();

	// unique legendaries equipped (Heart of Coral's count starts over once it's taken off)
	UniqueBits = 0;
	for (const FTDItem& Item : Equipped)
	{
		if (Item.IsValid() && TD::IsUnique(Item))
		{
			UniqueBits |= TD::UniqueBit(TD::ItemUnique(Item));
		}
	}
	if (!HasUnique(ETDUnique::HeartOfCoral))
	{
		HeartWaves = 0;
	}

	const float SkillDamage = (bMantis ? 0.15f * R(MantisClubs) : 0.0f) + (bOctopus ? 0.15f * R(OctopusRough) : 0.0f);
	Stats.Damage = (TD::TowerDamage(Type, Level) + Bonus.Get(ETDAffix::DamageFlat)) * (1.0f + Bonus.Get(ETDAffix::DamagePct) + SkillDamage);
	Stats.Rate = TD::TowerRate(Type, Level) * (1.0f + Bonus.Get(ETDAffix::RatePct) + (bArcherfish ? 0.15f * R(ArcherfishQuickSpit) : 0.0f));

	const float SkillRange = (bJelly ? 0.15f * R(JellyWideBloom) : 0.0f) + (bOctopus ? 0.1f * R(OctopusThrow) : 0.0f)
		+ (bThresher ? 0.15f * R(ThresherSnout) : 0.0f) + (bHumpback ? 0.15f * R(HumpbackChannel) : 0.0f);
	Stats.Range = (Type != ETDTowerType::Wall)
		? (TD::TowerRange(Type, Level) + Bonus.Get(ETDAffix::Range) + SkillRange) * (1.0f + Bonus.Get(ETDAffix::RangePct))
		: 0.0f;

	Stats.Crit = FMath::Clamp(Bonus.Get(ETDAffix::Crit), 0.0f, 0.75f);
	Stats.CritMultiplier = 2.0f + FMath::Max(0.0f, Bonus.Get(ETDAffix::CritDamage));
	Stats.SlowFactor = bJelly ? FMath::Max(TD::MinSlowFactor, TD::BaseSlowFactor - Bonus.Get(ETDAffix::SlowStrength) - 0.04f * R(JellyDeepSting)) : TD::BaseSlowFactor;
	Stats.Chain = TD::BaseChainCount + (bEel ? FMath::RoundToInt(Bonus.Get(ETDAffix::Chain)) + TD::SkillCount(GetSkillRank(EelOvercharge)) : 0);
	Stats.Splash = TD::BaseSplash + (bPuffer ? Bonus.Get(ETDAffix::Splash) + 0.25f * R(PufferBigSpines) : 0.0f);
	Stats.XpMult = 1.0f + Bonus.Get(ETDAffix::XpPct) + (bMantis ? 0.2f * R(MantisEyes) : 0.0f) + (bVent ? 0.25f * R(VentGrowth) : 0.0f);
	Stats.BountyPct = Bonus.Get(ETDAffix::BountyPct);
	Stats.ArmorPierce = Bonus.Get(ETDAffix::ArmorPierce);
	Stats.ProjectileSpeed = GetDef().ProjectileSpeed;
	Stats.ItemChance = Bonus.Get(ETDAffix::ItemChance) + (bLionfish ? 0.15f * R(LionfishForager) : 0.0f);
	Stats.GoldTrickle = Bonus.Get(ETDAffix::GoldTrickle);
	Stats.XpTrickle = Bonus.Get(ETDAffix::XpTrickle);
	Stats.SellBonus = bMantis ? 0.1f * R(MantisShell) : 0.0f;

	// poison: lionfish base, archerfish "Toxic Spit", item affix
	if (bLionfish)
	{
		Stats.PoisonPerTick = (4.0f + 0.4f * (Level - 1)) * (1.0f + 0.3f * R(LionfishVenom));
		Stats.PoisonDuration = 2.0f + R(LionfishLingering);
	}
	if (bArcherfish && R(ArcherfishToxicSpit) > 0.0f)
	{
		Stats.PoisonPerTick += 3.0f * R(ArcherfishToxicSpit);
		Stats.PoisonDuration = FMath::Max(Stats.PoisonDuration, 2.0f);
	}
	if (Bonus.Get(ETDAffix::Poison) > 0.0f)
	{
		Stats.PoisonPerTick += Bonus.Get(ETDAffix::Poison);
		Stats.PoisonDuration = FMath::Max(Stats.PoisonDuration, 2.0f);
	}

	// bleed: sawfish (percent of current health every 0.5s), item affix
	if (bThresher)
	{
		Stats.BleedPercent = 1.5f + 0.1f * (Level - 1) + 0.5f * R(ThresherSerrated);
		Stats.BleedDuration = 3.0f;
	}
	if (Bonus.Get(ETDAffix::Bleed) > 0.0f)
	{
		Stats.BleedPercent += Bonus.Get(ETDAffix::Bleed);
		Stats.BleedDuration = FMath::Max(Stats.BleedDuration, 3.0f);
	}

	Stats.OnHitSlow = FMath::Min(0.6f, Bonus.Get(ETDAffix::OnHitSlow));
	Stats.ExtraSplash = bPuffer ? 0.0f : Bonus.Get(ETDAffix::Splash);
	Stats.ExtraChain = (bEel ? 0 : FMath::RoundToInt(Bonus.Get(ETDAffix::Chain))) + (bThresher ? TD::SkillCount(GetSkillRank(ThresherTeeth)) : 0);
	Stats.StunChance = (bEel ? 0.06f * R(EelParalyze) : 0.0f) + (bPuffer ? 0.07f * R(PufferConcussion) : 0.0f) + (bMantis ? 1.0f : 0.0f)
		+ FMath::Max(0.0f, Bonus.Get(ETDAffix::Stun));
	Stats.ArmoredBonus = (bEel ? 0.2f * R(EelConductor) : 0.0f) + FMath::Max(0.0f, Bonus.Get(ETDAffix::ArmoredDamage));
	Stats.BossBonus = FMath::Max(0.0f, Bonus.Get(ETDAffix::BossDamage));
	Stats.ExecuteBonus = FMath::Max(0.0f, Bonus.Get(ETDAffix::Execute));
	Stats.AirBonus = FMath::Max(0.0f, Bonus.Get(ETDAffix::AirDamage));

	// specialisation (see TD::Form); behaviour changes live in MakeHit and the Fire functions
	if (Form != 0)
	{
		const bool bFirst = Form == 1;
		switch (Type)
		{
		case ETDTowerType::Archerfish:
			if (!bFirst)	// Deadeye Archer
			{
				Stats.ArmorPierce += 20.0f;
				Stats.Rate *= 0.85f;
			}
			break;
		case ETDTowerType::Jelly:
			if (bFirst)		// Box Jelly
			{
				Stats.PoisonPerTick += 0.5f * Stats.Damage;
				Stats.PoisonDuration = FMath::Max(Stats.PoisonDuration, 2.0f);
				Stats.SlowFactor = FMath::Min(0.95f, Stats.SlowFactor + 0.1f);
			}
			else			// Moon Jelly
			{
				Stats.Rate *= 0.85f;
			}
			break;
		case ETDTowerType::Puffer:
			if (!bFirst)	// Deep Lobber
			{
				Stats.Range += 2.0f;
				Stats.Rate *= 0.8f;
			}
			break;
		case ETDTowerType::Eel:
			if (bFirst)		// Storm Eel
			{
				Stats.Damage *= 0.8f;
			}
			else			// Overload Eel
			{
				Stats.Damage *= 1.8f;
				Stats.Chain = FMath::Max(2, Stats.Chain / 2);
				Stats.StunChance = 1.0f;
			}
			break;
		case ETDTowerType::Mantis:
			if (!bFirst)	// Spearer
			{
				Stats.Range += 1.5f;
				Stats.Damage *= 1.3f;
				Stats.StunChance = FMath::Max(0.0f, Stats.StunChance - 1.0f);
			}
			break;
		case ETDTowerType::Octopus:
			if (bFirst)		// Juggler
			{
				Stats.Damage *= 0.7f;
			}
			else			// Blue-ringed
			{
				Stats.PoisonPerTick += Stats.Damage;
				Stats.PoisonDuration = FMath::Max(Stats.PoisonDuration, 2.0f);
				Stats.Rate *= 0.75f;
			}
			break;
		case ETDTowerType::Lionfish:
			if (!bFirst)	// Paralytic Venom
			{
				Stats.PoisonPerTick *= 0.85f;
			}
			break;
		case ETDTowerType::Thresher:
			if (bFirst)		// Ripper
			{
				Stats.Rate *= 0.8f;
				Stats.BleedDuration = FMath::Max(Stats.BleedDuration, 5.0f);
			}
			break;
		default:
			break;
		}
	}

	// advanced forms build on their form (see TD::AdvancedForm); behaviour changes live in MakeHit, the Fire functions and ATDEnemy
	switch (Adv)
	{
	case ETDAdvForm::SniperSpout:		Stats.Range += 3.0f; Stats.Rate *= 0.7f; break;
	case ETDAdvForm::PressureLance:		Stats.Damage *= 0.75f; break;
	case ETDAdvForm::SeaWasp:
		// the Box Jelly's poison doubles from 50% to 100% of damage
		Stats.PoisonPerTick += 0.5f * Stats.Damage;
		Stats.SlowFactor = 1.0f - (1.0f - Stats.SlowFactor) * 0.8f;
		break;
	case ETDAdvForm::FingernailJelly:	Stats.Damage *= 0.75f; break;
	case ETDAdvForm::CrystalJelly:		Stats.Range *= 0.85f; break;
	case ETDAdvForm::LionsMane:			Stats.Range += 1.5f; break;
	case ETDAdvForm::ChainBurst:		Stats.Rate *= 0.85f; break;
	case ETDAdvForm::DepthCharge:		Stats.Range += 2.0f; Stats.Rate *= 0.6f; Stats.BossBonus += 2.0f; break;
	case ETDAdvForm::BarrageLobber:		Stats.Splash *= 0.7f; break;
	case ETDAdvForm::Thunderhead:		Stats.Damage *= 0.85f; break;
	case ETDAdvForm::StaticField:		Stats.Chain = FMath::Max(1, Stats.Chain - 1); break;
	case ETDAdvForm::ArcWelder:			Stats.Damage *= 2.5f; Stats.Chain = 1; break;
	case ETDAdvForm::CavitationSmasher:	Stats.Rate *= 0.8f; break;
	case ETDAdvForm::HarpoonSpearer:	Stats.Range += 1.5f; Stats.Rate *= 0.75f; break;
	case ETDAdvForm::TwinSpear:			Stats.Damage *= 0.8f; Stats.Crit = FMath::Min(0.95f, Stats.Crit + 0.2f); break;
	case ETDAdvForm::ManyArmed:			Stats.Damage *= 0.55f; break;
	case ETDAdvForm::InkJuggler:		Stats.Range *= 0.9f; break;
	case ETDAdvForm::Tetrodotoxin:		Stats.Rate *= 0.8f; break;
	case ETDAdvForm::MimicOctopus:		Stats.Damage *= 0.8f; break;
	case ETDAdvForm::Miasma:			Stats.PoisonPerTick *= 0.8f; break;
	case ETDAdvForm::Contagion:			Stats.Rate *= 0.85f; break;
	case ETDAdvForm::Stonefish:			Stats.PoisonPerTick *= 0.7f; break;
	case ETDAdvForm::Frenzy:			Stats.Range *= 0.85f; break;
	case ETDAdvForm::Hemorrhage:		Stats.BleedPercent *= 2.0f; Stats.BleedDuration = 3.0f; break;
	case ETDAdvForm::TailWhip:			Stats.Damage *= 0.8f; break;
	default:							break;
	}

	if (bHumpback)
	{
		Stats.AuraRate = 0.10f + 0.01f * (Level - 1);
		Stats.AuraDamage = 0.05f * R(HumpbackMelody);
		Stats.AuraXpTrickle = TD::SongsXpPerRank * R(HumpbackSongs);
	}
	if (bVent)
	{
		Stats.AuraArmor = -(10.0f + 1.0f * (Level - 1) + 5.0f * R(VentAcid));
		Stats.AuraSlow = 1.0f - 0.06f * R(VentSilt);
	}

	// aura tower forms
	if (bHumpback && Form == 1)		// Sonar Whale: range instead of attack speed
	{
		Stats.AuraRange = 0.5f;
		Stats.AuraRate = 0.0f;
	}
	if (bHumpback && Form == 2)		// Chorus Whale: a wider, weaker song
	{
		Stats.Range += 1.5f;
		Stats.AuraRate *= 0.65f;
		Stats.AuraDamage *= 0.65f;
		Stats.AuraXpTrickle *= 0.65f;
	}
	if (bVent && Form == 1)			// Cold Seep: slows instead of cutting armor
	{
		Stats.AuraArmor = 0.0f;
		Stats.AuraSlow *= 0.75f;
	}
	if (bVent && Form == 2)			// Black Smoker: stronger acid, smaller plume
	{
		Stats.AuraArmor *= 1.5f;
		Stats.Range = FMath::Max(0.5f, Stats.Range - 0.5f);
	}

	// advanced aura forms (the aura effects themselves live in ATDGameMode::UpdateAuras and ATDEnemy)
	switch (Adv)
	{
	case ETDAdvForm::Echolocator:		Stats.AuraRange = 0.8f; Stats.AuraCrit = 0.1f; break;
	case ETDAdvForm::SpotterWhale:		Stats.Range = FMath::Max(1.0f, Stats.Range - 1.0f); Stats.bAuraHitsFlying = true; break;
	case ETDAdvForm::GrandChoir:
	case ETDAdvForm::SongOfTides:
		Stats.AuraRate *= 0.5f;
		Stats.AuraDamage *= 0.5f;
		Stats.AuraXpTrickle *= 0.5f;
		Stats.bAuraStacks = Adv == ETDAdvForm::GrandChoir;
		if (Adv == ETDAdvForm::SongOfTides)
		{
			Stats.Range += 1.0f;
			Stats.AuraXpMult = 0.3f;
		}
		break;
	case ETDAdvForm::BrinePool:			Stats.AuraSlow = FMath::Min(Stats.AuraSlow, 0.65f); break;
	case ETDAdvForm::MethaneSeep:		Stats.AuraSlow = FMath::Max(Stats.AuraSlow, 0.85f); break;
	case ETDAdvForm::HydrothermalChimney:	Stats.Range = FMath::Max(0.5f, Stats.Range - 0.5f); break;
	case ETDAdvForm::SulfurPlume:		Stats.AuraArmor *= 0.75f; break;
	default:							break;
	}

	// unique legendaries with stat effects
	if (HasUnique(ETDUnique::CompassOfTides) && Type != ETDTowerType::Wall)
	{
		Stats.Range += TD::CompassRange;
	}
	Stats.Damage *= 1.0f + TD::HeartOfCoralBonus(HeartWaves);

	// run boons (see TDRun.h) apply on top of everything else
	const FTDRunRules& Run = TD::Run();
	Stats.Damage *= Run.DamageScale();
	Stats.Rate *= Run.RateScale();
	// Ember Vents: a warm tile speeds up the tower on it
	Stats.Rate *= IsOnWarmTile() ? 1.0f + TD::WarmRateBonus : 1.0f;
	Stats.Range *= Run.RangeScale();
	Stats.XpMult += Run.XpBonus();
	Stats.BossBonus += Run.BossDamageBonus();
	Stats.PoisonPerTick *= Run.DotScale();
	Stats.BleedPercent *= Run.DotScale();
	if (bEel)
	{
		Stats.Chain += Run.EelChainBonus();
	}
}

FString ATDTower::GetSpecialText() const
{
	// attack forms describe themselves; aura forms keep the live aura numbers after the form's name
	const FTDFormDef* FormDef = TD::AdvancedForm(Type, Form, AdvancedForm);
	FormDef = FormDef ? FormDef : TD::Form(Type, Form);
	if (FormDef && !IsSupportTower())
	{
		return FString::Printf(TEXT("%s: %s"), FormDef->Name, FormDef->Line1);
	}
	if (FormDef)
	{
		FString Aura;
		if (Type == ETDTowerType::Humpback)
		{
			Aura = Stats.AuraRange > 0.0f
				? FString::Printf(TEXT("+%.1f tiles range, +%d%% damage"), Stats.AuraRange, FMath::RoundToInt(Stats.AuraDamage * 100))
				: FString::Printf(TEXT("+%d%% attack speed, +%d%% damage"), FMath::RoundToInt(Stats.AuraRate * 100), FMath::RoundToInt(Stats.AuraDamage * 100));
		}
		else
		{
			Aura = FString::Printf(TEXT("strips %d armor, slows %d%%"), FMath::RoundToInt(-Stats.AuraArmor), FMath::RoundToInt((1.0f - Stats.AuraSlow) * 100));
		}
		return FString::Printf(TEXT("%s aura: %s"), FormDef->Name, *Aura);
	}
	switch (Type)
	{
	case ETDTowerType::Wall:		return TEXT("Blocks the path. No attack.");
	case ETDTowerType::Archerfish:
	{
		const int32 Pierce = TD::SkillCount(GetSkillRank(ArcherfishPiercingJet));
		return Pierce > 0 ? FString::Printf(TEXT("Jets pierce %d more %s"), Pierce, Pierce == 1 ? TEXT("enemy") : TEXT("enemies")) : FString(TEXT("Long range, one enemy at a time"));
	}
	case ETDTowerType::Jelly:		return FString::Printf(TEXT("Slows enemies %d%% for %.1fs"), FMath::RoundToInt((1.0f - Stats.SlowFactor) * 100), JellySlowDuration);
	case ETDTowerType::Puffer:		return FString::Printf(TEXT("%.2f tiles splash radius"), Stats.Splash);
	case ETDTowerType::Eel:			return FString::Printf(TEXT("Chains to %d enemies, ignores armor"), Stats.Chain);
	case ETDTowerType::Mantis:		return FString::Printf(TEXT("Punches stun for %.1fs, crawling only"), MantisStun);
	case ETDTowerType::Octopus:		return FString::Printf(TEXT("Throws at %d enemies per volley"), 1 + TD::SkillCount(GetSkillRank(OctopusArms)));
	case ETDTowerType::Lionfish:		return FString::Printf(TEXT("Poison: %.1f damage every 0.5s for %.1fs"), Stats.PoisonPerTick, Stats.PoisonDuration);
	case ETDTowerType::Thresher:		return FString::Printf(TEXT("Bleed: %.1f%% of current health every 0.5s for %.0fs"), Stats.BleedPercent, Stats.BleedDuration);
	case ETDTowerType::Humpback:	return FString::Printf(TEXT("Aura: +%d%% attack speed, +%d%% damage"), FMath::RoundToInt(Stats.AuraRate * 100), FMath::RoundToInt(Stats.AuraDamage * 100));
	case ETDTowerType::AcidVent:	return FString::Printf(TEXT("Aura: strips %d armor%s"), FMath::RoundToInt(-Stats.AuraArmor),
		Stats.AuraSlow < 1.0f ? *FString::Printf(TEXT(", slows %d%%"), FMath::RoundToInt((1.0f - Stats.AuraSlow) * 100)) : TEXT(""));
	default:						return FString();
	}
}

FString ATDTower::DescribeStats() const
{
	return FString::Printf(TEXT("%s Lv%d: dmg %.1f rate %.2f range %.2f crit %d%% proj %.1f poison %.1f bleed %.1f%% xp x%.2f bounty +%d%% pierce %.0f items %d dealt %.0f kills %d"),
		GetDef().Name, Level, GetDamage(), GetRate(), Stats.Range, FMath::RoundToInt(Stats.Crit * 100), Stats.ProjectileSpeed, Stats.PoisonPerTick,
		Stats.BleedPercent, Stats.XpMult, FMath::RoundToInt(Stats.BountyPct * 100), Stats.ArmorPierce, GetEquippedCount(), DamageDone, Kills);
}

// ---------------------------------------------------------------------------------------------
// Auras, XP and trickle
// ---------------------------------------------------------------------------------------------

void ATDTower::ApplyTowerAura(float Rate, float Damage, float XpTrickle, float Range)
{
	AuraRangeUp = FMath::Max(AuraRangeUp, Range);
	AuraRateUp = FMath::Max(AuraRateUp, Rate);
	AuraDamageUp = FMath::Max(AuraDamageUp, Damage);
	AuraXpTrickle = FMath::Max(AuraXpTrickle, XpTrickle);
}

void ATDTower::OnDamageDealt(float Amount, float XpScale)
{
	if (Amount <= 0.0f || bGhost)
	{
		return;
	}
	DamageDone += Amount;
	AddXp(Amount * TD::XpPerDamage * XpScale);
}

int32 ATDTower::TickTrickle(float DeltaTime)
{
	if (bGhost || !CanProgress())
	{
		return 0;
	}

	// support towers learn by being active during waves
	const float XpPerSecond = Stats.XpTrickle + AuraXpTrickle + TD::SupportXpRate(Type);
	if (XpPerSecond > 0.0f)
	{
		AddXp(XpPerSecond * DeltaTime);
	}

	GoldAccumulator += Stats.GoldTrickle * DeltaTime;
	const int32 Whole = FMath::FloorToInt(GoldAccumulator);
	GoldAccumulator -= Whole;
	return Whole;
}

void ATDTower::AddXp(float Amount)
{
	if (bGhost || !CanProgress() || IsMaxLevel() || Amount <= 0.0f)
	{
		return;
	}

	const int32 OldLevel = Level;
	Xp += Amount * (Stats.XpMult + AuraXpMultUp);
	bool bLeveled = false;
	while (!IsMaxLevel() && Xp >= GetXpToNext())
	{
		Xp -= GetXpToNext();
		++Level;
		SkillPoints += TD::LevelGivesSkillPoint(Level) ? 1 : 0;	// one point every 2 levels
		bLeveled = true;
	}
	if (IsMaxLevel())
	{
		Xp = 0.0f;
	}

	if (bLeveled)
	{
		RecalculateStats();
		UpdateLevelPips();

		const FVector Top = GetActorLocation() + FVector(0, 0, 130);
		ATDFx::SpawnRing(GetWorld(), GetActorLocation() + FVector(0, 0, 36), 70.0f, FLinearColor(1.0f, 0.82f, 0.25f));
		TDAudio::Play(this, ETDSound::LevelUp);
		if (const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>())
		{
			GameMode->FloatingText(Top + FVector(0, 0, 30), FString::Printf(TEXT("LEVEL %d"), Level), FLinearColor(1.0f, 0.85f, 0.3f));
			if (CanSpecialise() && Form == 0 && OldLevel < TD::FormLevel && Level >= TD::FormLevel)
			{
				GameMode->FloatingText(Top + FVector(0, 0, 70), TEXT("PICK A FORM"), FLinearColor(0.6f, 1.0f, 0.95f));
				GameMode->Toast(FString::Printf(TEXT("%s reached level %d: pick its form in the Skills tab"), GetDef().Name, TD::FormLevel), FLinearColor(0.6f, 1.0f, 0.95f), ETDToast::Important);
			}
			if (Form != 0 && AdvancedForm == 0 && OldLevel < TD::AdvancedFormLevel && Level >= TD::AdvancedFormLevel)
			{
				GameMode->FloatingText(Top + FVector(0, 0, 70), TEXT("PICK AN ADVANCED FORM"), FLinearColor(0.6f, 1.0f, 0.95f));
				GameMode->Toast(FString::Printf(TEXT("%s reached level %d: pick its advanced form in the Skills tab"), GetDef().Name, TD::AdvancedFormLevel), FLinearColor(0.6f, 1.0f, 0.95f), ETDToast::Important);
			}
		}
		UE_LOG(LogAquaticTowerDefense, Log, TEXT("Level up at (%d,%d): %s"), Cell.X, Cell.Y, *DescribeStats());
	}
}

// ---------------------------------------------------------------------------------------------
// Skills
// ---------------------------------------------------------------------------------------------

bool ATDTower::CanLearnSkill(int32 Index, FString* OutReason) const
{
	auto Fail = [OutReason](const FString& Reason)
	{
		if (OutReason)
		{
			*OutReason = Reason;
		}
		return false;
	};

	if (!CanProgress() || !TD::Skill(Type, Index))
	{
		return Fail(TEXT("No skills"));
	}
	const int32 NextRank = GetSkillRank(Index) + 1;
	if (NextRank > TD::MaxSkillRank)
	{
		return Fail(TEXT("Max rank"));
	}
	if (Level < TD::SkillLevelRequirement(NextRank))
	{
		return Fail(FString::Printf(TEXT("Requires level %d"), TD::SkillLevelRequirement(NextRank)));
	}
	if (SkillPoints < 1)
	{
		return Fail(TEXT("No skill points"));
	}
	return true;
}

bool ATDTower::CanChooseForm(FString* OutReason) const
{
	auto Fail = [OutReason](const FString& Reason)
	{
		if (OutReason)
		{
			*OutReason = Reason;
		}
		return false;
	};
	if (!CanSpecialise())
	{
		return Fail(TEXT("This tower has no forms"));
	}
	if (Form != 0)
	{
		return Fail(TEXT("Form already chosen"));
	}
	if (Level < TD::FormLevel)
	{
		return Fail(FString::Printf(TEXT("Needs level %d"), TD::FormLevel));
	}
	return true;
}

void ATDTower::ChooseForm(int32 InForm)
{
	if (!CanChooseForm() || !TD::Form(Type, InForm))
	{
		return;
	}
	Form = InForm;
	PulseCount = 0;
	RecalculateStats();
	RebuildTowerModel();
	UpdateFormBadge();
}

bool ATDTower::CanChooseAdvancedForm(FString* OutReason) const
{
	auto Fail = [OutReason](const FString& Reason)
	{
		if (OutReason)
		{
			*OutReason = Reason;
		}
		return false;
	};
	if (!CanSpecialise())
	{
		return Fail(TEXT("This tower has no forms"));
	}
	if (Form == 0)
	{
		return Fail(TEXT("Pick a form first"));
	}
	if (AdvancedForm != 0)
	{
		return Fail(TEXT("Advanced form already chosen"));
	}
	if (Level < TD::AdvancedFormLevel)
	{
		return Fail(FString::Printf(TEXT("Needs level %d"), TD::AdvancedFormLevel));
	}
	return true;
}

void ATDTower::ChooseAdvancedForm(int32 InAdvanced)
{
	if (!CanChooseAdvancedForm() || !TD::AdvancedForm(Type, Form, InAdvanced))
	{
		return;
	}
	AdvancedForm = InAdvanced;
	Adv = TD::AdvancedFormId(Type, Form, AdvancedForm);
	PulseCount = 0;
	RecalculateStats();
	RebuildTowerModel();
	UpdateFormBadge();
}

void ATDTower::UpdateFormBadge()
{
	if (bGhost || Form == 0)
	{
		if (FormBadge)
		{
			FormBadge->SetVisibility(false);
		}
		return;
	}

	const FTDMergedMesh& Merged = TD::GetMergedMesh(FormBadgeKey(Form, AdvancedForm), FormBadgeParts(Form, AdvancedForm));
	if (FormBadge)
	{
		FormBadge->SetStaticMesh(Merged.Mesh);
		FormBadge->SetVisibility(true);
	}
	else
	{
		FormBadge = TD::AddMergedMesh(this, GetRootComponent(), Merged, false);
	}
}

void ATDTower::UpdateMasteryTrim()
{
	const int32 Rank = (bGhost || !CanProgress()) ? 0 : TD::TowerMasteryRank(Type);
	if (Rank <= 0)
	{
		if (MasteryTrim)
		{
			MasteryTrim->SetVisibility(false);
		}
		return;
	}

	const FTDMergedMesh& Merged = TD::GetDetailedMergedMesh(DetailedMasteryKeyBase + Rank, MasteryTrimParts(Rank));
	if (MasteryTrim)
	{
		MasteryTrim->SetStaticMesh(Merged.Mesh);
		MasteryTrim->SetVisibility(true);
	}
	else
	{
		MasteryTrim = TD::AddMergedMesh(this, GetRootComponent(), Merged, false);
	}
}

bool ATDTower::HitsFlying() const
{
	// (Compass of Tides, a unique charm, lets any tower hit swimming creatures)
	// (and the Spotter Whale's aura lets the towers in it)
	return GetDef().bHitsFlying || (Type == ETDTowerType::Mantis && Form == 2) || HasUnique(ETDUnique::CompassOfTides) || bAuraHitsFlying;
}

void ATDTower::LearnSkill(int32 Index, int32 PaidCost)
{
	if (!CanLearnSkill(Index))
	{
		return;
	}
	++SkillRanks[Index];
	--SkillPoints;
	TotalSpent += PaidCost;
	SkillSpent += PaidCost;
	RecalculateStats();
}

// ---------------------------------------------------------------------------------------------
// Items
// ---------------------------------------------------------------------------------------------

int32 ATDTower::GetEquippedCount() const
{
	int32 Count = 0;
	for (const FTDItem& Item : Equipped)
	{
		Count += Item.IsValid() ? 1 : 0;
	}
	return Count;
}

FTDItem ATDTower::Equip(const FTDItem& Item)
{
	if (!CanProgress() || !Item.IsValid())
	{
		return FTDItem();
	}
	FTDItem Previous = Equipped[(int32)Item.Slot];
	Equipped[(int32)Item.Slot] = Item;
	RecalculateStats();
	return Previous;
}

FTDItem ATDTower::Unequip(ETDItemSlot Slot)
{
	FTDItem Previous = Equipped[(int32)Slot];
	Equipped[(int32)Slot] = FTDItem();
	RecalculateStats();
	return Previous;
}

// ---------------------------------------------------------------------------------------------
// Economy
// ---------------------------------------------------------------------------------------------

void ATDTower::SetPurchaseInfo(int32 Cost, int32 BuildPhaseId, bool bBoughtInBuildPhase)
{
	TotalSpent = Cost;
	PurchasePhase = BuildPhaseId;
	bPurchasedInBuildPhase = bBoughtInBuildPhase;
}

int32 ATDTower::GetSellValue(int32 CurrentBuildPhaseId, bool bInBuildPhase) const
{
	const bool bFullRefund = IsInRefundWindow(CurrentBuildPhaseId, bInBuildPhase);
	// the refund follows the price actually paid: a wall bought before Coral Masons or Brittle Coral keeps its old value
	// (capped at the listed price, for saves from before skill spending was tracked)
	const int32 Paid = TotalSpent - SkillSpent;
	// (Gilded Shackles raises the listed price, so the cap follows whichever price is higher)
	const int32 Price = Paid > 0 ? FMath::Min(Paid, FMath::Max(GetDef().Cost, TD::TowerCost(Type))) : TD::TowerCost(Type);
	// Abyss 5 cuts every refund except the full one in the build phase the tower was bought
	return TD::RunSellValue(Price, Level, Stats.SellBonus, SkillSpent, TotalSpent, bFullRefund);
}

void ATDTower::RestoreState(int32 InLevel, float InXp, int32 InSkillPoints, const TArray<int32>& InRanks, const TArray<FTDItem>& InItems,
	int32 InTotalSpent, int32 InSkillSpent, float InDamageDone, int32 InKills, int32 InForm, int32 InAdvancedForm)
{
	Level = FMath::Clamp(InLevel, 1, TD::MaxTowerLevel);
	Form = (CanSpecialise() && Level >= TD::FormLevel && TD::Form(Type, InForm)) ? InForm : 0;
	AdvancedForm = (Form != 0 && Level >= TD::AdvancedFormLevel && TD::AdvancedForm(Type, Form, InAdvancedForm)) ? InAdvancedForm : 0;
	Adv = TD::AdvancedFormId(Type, Form, AdvancedForm);
	Xp = InXp;
	SkillPoints = InSkillPoints;
	for (int32 i = 0; i < SkillRanks.Num() && i < InRanks.Num(); ++i)
	{
		// saves from when skills had 7 ranks: ranks above the top one come back as skill points to spend again
		const int32 Rank = FMath::Max(0, InRanks[i]);
		SkillRanks[i] = FMath::Min(Rank, TD::MaxSkillRank);
		SkillPoints += Rank - SkillRanks[i];
	}
	for (const FTDItem& Item : InItems)
	{
		if (Item.IsValid())
		{
			Equipped[(int32)Item.Slot] = Item;
		}
	}
	TotalSpent = InTotalSpent;
	SkillSpent = InSkillSpent;
	DamageDone = InDamageDone;
	Kills = InKills;
	bPurchasedInBuildPhase = false;
	RecalculateStats();
	UpdateLevelPips();
	RebuildTowerModel();
	UpdateFormBadge();
}

// ---------------------------------------------------------------------------------------------
// Combat
// ---------------------------------------------------------------------------------------------

FTDHit ATDTower::MakeHit(float DamageScale) const
{
	FTDHit Hit;
	Hit.Damage = TD::RollDamage(GetDamage(), TD::TowerDamageSpread(Type), FMath::FRand()) * DamageScale;	// average stays GetDamage()
	Hit.DamageType = GetDef().DamageType;
	Hit.ArmorPierce = Stats.ArmorPierce;
	Hit.Source = const_cast<ATDTower*>(this);
	Hit.bArcOnCrit = HasUnique(ETDUnique::TearOfMoon);
	Hit.bAnchor = HasUnique(ETDUnique::AbyssalAnchor);
	Hit.CritMultiplier = Stats.CritMultiplier;
	const float Crit = FMath::Min(0.95f, Stats.Crit + AuraCritUp);	// (the Echolocator's aura adds crit chance)
	if (Crit > 0.0f && FMath::FRand() < Crit)
	{
		Hit.Damage *= Stats.CritMultiplier;
		Hit.bCrit = true;
	}

	Hit.PoisonPerTick = Stats.PoisonPerTick;
	Hit.PoisonDuration = Stats.PoisonDuration;
	Hit.BleedPercent = Stats.BleedPercent;
	Hit.BleedDuration = Stats.BleedDuration;
	if (Stats.OnHitSlow > 0.0f)
	{
		Hit.SlowFactor = 1.0f - Stats.OnHitSlow;
		Hit.SlowDuration = 1.0f;
	}
	Hit.SplashRadius = Stats.ExtraSplash;
	Hit.ChainExtra = Stats.ExtraChain;
	Hit.StunChance = Stats.StunChance;
	Hit.ArmoredBonus = Stats.ArmoredBonus;
	Hit.BossBonus = Stats.BossBonus;
	Hit.ExecuteBonus = Stats.ExecuteBonus;
	Hit.AirBonus = Stats.AirBonus;
	Hit.StunDuration = (Type == ETDTowerType::Eel) ? 0.5f : (Type == ETDTowerType::Mantis ? MantisStun : 0.6f);

	if (Type == ETDTowerType::Eel)
	{
		Hit.bIgnoreArmor = true;
		if (Form == 2)	// Overload Eel
		{
			Hit.StunDuration = 0.4f;
		}
	}
	if (Type == ETDTowerType::Lionfish && Form == 1)
	{
		// Venom Cloud: the poison spreads around the target (the cloud itself does no damage unless an item adds splash)
		Hit.SplashFraction = Hit.SplashRadius > 0.0f ? Hit.SplashFraction : 0.0f;
		Hit.SplashRadius += 1.0f;
	}
	if (Type == ETDTowerType::Lionfish && Form == 2 && Hit.PoisonDuration > 0.0f)
	{
		// Paralytic Venom: slowed for as long as the poison lasts
		Hit.SlowFactor = FMath::Min(Hit.SlowFactor, 0.75f);
		Hit.SlowDuration = FMath::Max(Hit.SlowDuration, Hit.PoisonDuration);
	}
	if (Type == ETDTowerType::Thresher && Form == 1)
	{
		Hit.BleedingBonus = 1.0f;	// Ripper
	}

	// advanced forms (more in the Fire functions)
	switch (Adv)
	{
	case ETDAdvForm::CrossfirePair:		Hit.VulnerableStep = 0.06f; break;
	case ETDAdvForm::SniperSpout:		Hit.FirstHitMultiplier = 3.0f; break;
	case ETDAdvForm::PressureLance:		Hit.bIgnoreArmor = true; break;
	case ETDAdvForm::SeaWasp:			Hit.PoisonStacks = 3; break;
	case ETDAdvForm::StaticField:		Hit.StaticTime = 2.0f; Hit.SlowFactor = FMath::Min(Hit.SlowFactor, 0.8f); Hit.SlowDuration = FMath::Max(Hit.SlowDuration, 2.0f); break;
	case ETDAdvForm::ArcWelder:			Hit.StunChance = 1.0f; Hit.StunDuration = 0.6f; break;
	case ETDAdvForm::ShellBreaker:		Hit.ArmorShred = 10.0f; break;
	case ETDAdvForm::HarpoonSpearer:	Hit.PinSeconds = 1.0f; break;
	case ETDAdvForm::InkJuggler:		Hit.SlowFactor = FMath::Min(Hit.SlowFactor, 0.85f); Hit.SlowDuration = FMath::Max(Hit.SlowDuration, 1.5f); break;
	case ETDAdvForm::MimicOctopus:		AddMimicEffects(Hit); break;
	case ETDAdvForm::Miasma:			Hit.CloudSeconds = 3.0f; break;
	case ETDAdvForm::Stonefish:
		if (Hit.PoisonDuration > 0.0f)
		{
			Hit.SlowFactor = FMath::Min(Hit.SlowFactor, 0.6f);
		}
		break;
	case ETDAdvForm::DevilFirefish:
		Hit.PoisonStacks = 4;
		if (Hit.PoisonDuration > 0.0f)
		{
			// the Paralytic Venom slow drops from 25% to 15%, unless an item slows harder
			Hit.SlowFactor = Stats.OnHitSlow > 0.0f ? FMath::Min(1.0f - Stats.OnHitSlow, 0.85f) : 0.85f;
		}
		break;
	default:
		break;
	}
	return Hit;
}

void ATDTower::AddMimicEffects(FTDHit& Hit) const
{
	// Mimic Octopus: borrows the on-hit effects of the highest level attack tower on the 8 tiles around it
	const ATDGameMode* GameMode = GetWorld() ? GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr;
	const ATDGrid* Grid = GameMode ? GameMode->GetGrid() : nullptr;
	const ATDTower* Best = nullptr;
	for (int32 DX = -1; Grid && DX <= 1; ++DX)
	{
		for (int32 DY = -1; DY <= 1; ++DY)
		{
			const ATDTower* Other = (DX != 0 || DY != 0) ? Grid->GetTowerAt(Cell + FIntPoint(DX, DY)) : nullptr;
			if (Other && Other->IsAttackTower() && !Other->bGhost && (!Best || Other->GetLevel() > Best->GetLevel()))
			{
				Best = Other;
			}
		}
	}
	if (!Best)
	{
		return;
	}
	const FTDTowerStats& O = Best->GetStats();
	if (O.PoisonPerTick > 0.0f && O.PoisonDuration > 0.0f)
	{
		Hit.PoisonPerTick += O.PoisonPerTick;
		Hit.PoisonDuration = FMath::Max(Hit.PoisonDuration, O.PoisonDuration);
	}
	if (O.BleedPercent > 0.0f && O.BleedDuration > 0.0f)
	{
		Hit.BleedPercent = FMath::Max(Hit.BleedPercent, O.BleedPercent);
		Hit.BleedDuration = FMath::Max(Hit.BleedDuration, O.BleedDuration);
	}
	if (O.OnHitSlow > 0.0f || Best->GetTowerType() == ETDTowerType::Jelly)
	{
		const float Factor = Best->GetTowerType() == ETDTowerType::Jelly ? O.SlowFactor : 1.0f - O.OnHitSlow;
		Hit.SlowFactor = FMath::Min(Hit.SlowFactor, Factor);
		Hit.SlowDuration = FMath::Max(Hit.SlowDuration, 1.0f);
	}
	if (O.StunChance > Hit.StunChance)
	{
		Hit.StunChance = FMath::Min(1.0f, O.StunChance);
		Hit.StunDuration = FMath::Min(Hit.StunDuration, 0.6f);
	}
	Hit.ArmorPierce = FMath::Max(Hit.ArmorPierce, O.ArmorPierce);
}

ATDEnemy* ATDTower::FindTarget(bool bAllowFlying, const TArray<ATDEnemy*>* Exclude) const
{
	const ETDTargeting Mode = GetEffectiveTargeting();
	const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
	if (!GameMode)
	{
		return nullptr;
	}

	const float RangeUU = GetRange() * TD::TileSize;
	const FVector Here = GetActorLocation();

	ATDEnemy* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (ATDEnemy* Enemy : GameMode->GetEnemies())
	{
		if (!Enemy || !Enemy->IsTargetable() || (!bAllowFlying && Enemy->IsFlying()) || (Exclude && Exclude->Contains(Enemy)))
		{
			continue;
		}
		if (FVector::Dist2D(Here, Enemy->GetActorLocation()) > RangeUU)
		{
			continue;
		}
		// lower is better (TD::TargetScore); only what the priority looks at is worked out
		FTDTargetInfo Info;
		switch (Mode)
		{
		case ETDTargeting::Strongest:
		case ETDTargeting::Weakest:
			Info.Toughness = Enemy->GetHealth() + Enemy->GetShield();
			break;
		case ETDTargeting::Closest:
			Info.TowerDistance = FVector::Dist2D(Here, Enemy->GetActorLocation());
			break;
		case ETDTargeting::SwimmingFirst:
			Info.bSwimming = Enemy->IsFlying();
			Info.GoalDistance = Enemy->GetGoalDistance();
			break;
		default:
			Info.GoalDistance = Enemy->GetGoalDistance();
			break;
		}
		const float Score = TD::TargetScore(Mode, Info);
		if (Score < BestDistance)
		{
			BestDistance = Score;
			Best = Enemy;
		}
	}
	return Best;
}

void ATDTower::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	AnimTime += DeltaTime;
	FireKick = FMath::Max(0.0f, FireKick - DeltaTime * 3.0f);

	// the target first: the wind-up and the turret's aim below both follow it
	const bool bAttacks = !bGhost && IsAttackTower();
	LullTime = FMath::Max(0.0f, LullTime - DeltaTime);
	ATDEnemy* Target = bAttacks && !IsLulled() ? FindTarget(HitsFlying()) : nullptr;
	if (bAttacks)
	{
		bEngaged = Target != nullptr;
	}

	// idle life: eased down while the tower has a target, and still when the camera is
	// zoomed far out (where the models drop to their lowest detail). Only the aim turns the tower's facing, never the idle motion.
	IdleBlend = FMath::FInterpTo(IdleBlend, bEngaged ? 0.35f : 1.0f, DeltaTime, 4.0f);
	const bool bIdleLod = TD::ViewWidth() > TD::IdleLodViewWidth;
	// zoomed far out, the idle loops fade out (and back in) over a moment instead of every part jumping to rest in one frame
	IdleLodBlend = FMath::FInterpTo(IdleLodBlend, bIdleLod ? 0.0f : 1.0f, DeltaTime, 6.0f);
	const float IdleAmp = IdleLodBlend * IdleBlend;
	auto IdleSin = [IdleAmp](float X) { return IdleAmp * FMath::Sin(X); };
	auto IdleCos = [IdleAmp](float X) { return IdleAmp * FMath::Cos(X); };

	// the shot: a kick that lands at once and settles back through a small overshoot
	const float Kick = TD::RecoilCurve(1.0f - FireKick);
	// the wind-up just before a shot while a target is held (a fast tower barely winds up at all)
	// It eases towards where the cooldown says it should be, so it doesn't jump to full on the frame a target appears
	// (an idle tower's cooldown sits at 0) or drop to nothing when the target dies mid wind-up; the shot itself releases it at once.
	float WindupTarget = 0.0f;
	if (bEngaged && !bGhost)
	{
		const float WindupTime = FMath::Min(0.2f, 0.45f / FMath::Max(0.01f, GetRate()));
		WindupTarget = FMath::Square(FMath::Clamp(1.0f - Cooldown / WindupTime, 0.0f, 1.0f));
	}
	WindupShown = FMath::FInterpTo(WindupShown, WindupTarget, DeltaTime, WindupTarget > WindupShown ? 30.0f : 10.0f);
	const float Windup = WindupShown;
	// the mantis shrimp's eyes lock forward with the wind-up and wander off again slowly after the punch
	EyeLock = FMath::Max(Windup, FMath::FInterpTo(EyeLock, 0.0f, DeltaTime, 5.0f));
	// support towers swell for a moment with each aura pulse
	const float SincePulse = AuraPulseInterval - PulseCooldown;
	const float Swell = (bIdleLod || bGhost || !IsSupportTower() || SincePulse >= 0.6f) ? 0.0f : FMath::Sin(PI * FMath::Max(0.0f, SincePulse) / 0.6f);

	// idle animation. Every animated part's new relative transform is set without moving it (_Direct), and the moved subtrees are
	// updated once at the end: the pivot carries the tails, fins and arms under it, and each separate set would move every part
	// under it again
	TArray<USceneComponent*, TInlineAllocator<24>> Posed;
	auto PoseRotation = [&Posed](USceneComponent* Part, const FQuat& Rotation)
	{
		const FRotator Rotator = Rotation.Rotator();
		if (!Rotator.Equals(Part->GetRelativeRotation(), 0.0f))
		{
			Part->SetRelativeRotation_Direct(Rotator);
			Posed.Add(Part);
		}
	};
	auto PoseLocationScale = [&Posed](USceneComponent* Part, const FVector& Location, const FVector& Scale)
	{
		if (!Part->GetRelativeLocation().Equals(Location, 0.0f) || !Part->GetRelativeScale3D().Equals(Scale, 0.0f))
		{
			Part->SetRelativeLocation_Direct(Location);
			Part->SetRelativeScale3D_Direct(Scale);
			Posed.Add(Part);
		}
	};
	bool bPivotMoved = false;
	if (AnimPivot)
	{
		FVector PivotLocation = AnimPivot->GetRelativeLocation();
		FRotator PivotRotation = AnimPivot->GetRelativeRotation();
		FVector PivotScale = AnimPivot->GetRelativeScale3D();
		switch (Type)
		{
		case ETDTowerType::Jelly:
		{
			// the bell swims: it contracts and rises, relaxes and drifts down; it stretches tall before a pulse and splays on it
			const float Swim = IdleSin(AnimTime * 2.2f);
			PivotLocation = AnimBase + FVector(0, 0, Swim * 6.0f + Windup * 5.0f);
			const float Wide = 1.0f + Kick * 0.25f - FMath::Max(0.0f, Swim) * 0.06f - Windup * 0.08f;
			PivotScale = FVector(Wide, Wide, 1.0f / Wide);
			for (int32 i = 0; i < Tentacles.Num(); ++i)
			{
				// tentacles trail the bell's stroke and flare out on a pulse. They hang under the bell's pivot, so they undo its
				// squash: otherwise every pulse would shorten them all at once instead of letting them trail
				PoseRotation(Tentacles[i], FRotator(IdleSin(AnimTime * 2.2f - 0.9f + i) * 10.0f + Kick * 9.0f, 0, IdleCos(AnimTime * 2.2f + i * 1.3f) * 8.0f).Quaternion());
				PoseLocationScale(Tentacles[i], Tentacles[i]->GetRelativeLocation(), FVector(1.0f / Wide, 1.0f / Wide, Wide));
			}
			break;
		}
		case ETDTowerType::Puffer:
		case ETDTowerType::Lionfish:
		{
			// a breath in before the shot, then the puff
			const bool bPuffer = Type == ETDTowerType::Puffer;
			const float Puff = 1.0f + Kick * (bPuffer ? 0.4f : 0.15f) - Windup * (bPuffer ? 0.07f : 0.03f) + IdleSin(AnimTime * 1.6f) * 0.03f;
			PivotScale = FVector(Puff);
			break;
		}
		case ETDTowerType::Eel:
		{
			PivotRotation = FRotator(IdleSin(AnimTime * 1.7f) * 4.0f, PivotRotation.Yaw, IdleCos(AnimTime * 1.3f) * 4.0f);
			if (Light)
			{
				// the glow charges up before a zap and flares on it
				Light->SetIntensity(FMath::Max(0.0f, (Arcs.Num() > 0 ? 8000.0f : 5500.0f) + Kick * 12000.0f + Windup * 5000.0f + IdleSin(AnimTime * 9.0f) * 300.0f));
			}
			break;
		}
		case ETDTowerType::Humpback:
		{
			// bob, turn, and swell with each aura pulse
			PivotLocation = AnimBase + FVector(0, 0, IdleSin(AnimTime * 2.0f) * 4.0f + Swell * 3.0f);
			PivotRotation = FRotator(0, FRotator::NormalizeAxis(AnimTime * 25.0f), 0);
			PivotScale = FVector(1.0f + 0.05f * Swell);
			break;
		}
		default:
			break;
		}

		// turrets kick back along their aim when they fire, lean into a wind-up just before, and breathe gently while idle
		const bool bTurret = Type == ETDTowerType::Archerfish || Type == ETDTowerType::Mantis || Type == ETDTowerType::Octopus
			|| Type == ETDTowerType::Thresher || Type == ETDTowerType::Puffer || Type == ETDTowerType::Lionfish || Type == ETDTowerType::Eel;
		if (bTurret)
		{
			const FRotator Rot = PivotRotation;
			const FVector Back = -FRotator(0, Rot.Yaw, 0).Vector();
			// the mantis shrimp crouches back, then lunges into its punch instead of recoiling
			float KickBack = 9.0f;
			float WindBack = 0.0f;
			switch (Type)
			{
			case ETDTowerType::Mantis:	KickBack = -5.0f; WindBack = 3.0f; break;
			case ETDTowerType::Puffer:	KickBack = 4.0f; break;
			case ETDTowerType::Octopus:	KickBack = 1.5f; WindBack = 1.0f; break;
			case ETDTowerType::Thresher:	WindBack = 2.0f; break;
			case ETDTowerType::Eel:		WindBack = 2.0f; break;
			default:					break;
			}
			PivotLocation = AnimBase + Back * (KickBack * Kick + WindBack * Windup) + FVector(0, 0, IdleSin(AnimTime * 1.8f) * 1.5f);
			if (Type == ETDTowerType::Archerfish)
			{
				// a slow nod of the archerfish while it waits, a jolt up as it spits
				PivotRotation = FRotator(Kick * 10.0f + IdleSin(AnimTime * 0.9f) * 1.5f, Rot.Yaw, 0);
			}
			if (Type == ETDTowerType::Mantis)
			{
				// a slight side-to-side sway on its legs
				PivotRotation = FRotator(0, Rot.Yaw, IdleSin(AnimTime * 1.1f) * 3.0f);
			}
			if (Type == ETDTowerType::Eel)
			{
				// the eel coils before it zaps and lunges as it does
				PivotScale = FVector(1.0f, 1.0f, 1.0f + 0.18f * Kick - 0.08f * Windup);
			}
		}

		// turn the turret / head towards the target: eases into the aim instead of stopping dead, never faster than 540 degrees a second
		if (Target && Type != ETDTowerType::Jelly)
		{
			const FVector ToTarget = Target->GetActorLocation() - GetActorLocation();
			const float DesiredYaw = ToTarget.Rotation().Yaw - TowerFacingYaw;	// the turret turns within the model, which already faces TowerFacingYaw
			const float Delta = FMath::FindDeltaAngleDegrees(PivotRotation.Yaw, DesiredYaw);
			const float MaxStep = 540.0f * DeltaTime;
			PivotRotation.Yaw = FRotator::NormalizeAxis(PivotRotation.Yaw + FMath::Clamp(Delta * FMath::Min(1.0f, 16.0f * DeltaTime), -MaxStep, MaxStep));
		}

		// none when nothing moved (zoomed out, idle)
		if (!PivotLocation.Equals(AnimPivot->GetRelativeLocation(), 0.0f) || !PivotRotation.Equals(AnimPivot->GetRelativeRotation(), 0.0f)
			|| !PivotScale.Equals(AnimPivot->GetRelativeScale3D(), 0.0f))
		{
			AnimPivot->SetRelativeLocation_Direct(PivotLocation);
			AnimPivot->SetRelativeRotation_Direct(PivotRotation);
			AnimPivot->SetRelativeScale3D_Direct(PivotScale);
			bPivotMoved = true;
		}
	}
	if (Spinner)
	{
		// (a turn every frame, so it is always posed)
		Spinner->SetRelativeRotation_Direct(FRotator(0, FRotator::NormalizeAxis(Spinner->GetRelativeRotation().Yaw + (Type == ETDTowerType::AcidVent ? -40.0f : 40.0f) * DeltaTime), 0));
		Spinner->SetRelativeScale3D_Direct(FVector(1.0f + 0.05f * IdleSin(AnimTime * 3.0f)));
		Posed.Add(Spinner);
	}
	if (Tail)
	{
		if (Type == ETDTowerType::Humpback)
		{
			// a whale's fluke beats up and down, harder on a pulse
			PoseRotation(Tail, FQuat(FVector::YAxisVector, IdleSin(AnimTime * 1.4f) * 0.22f - Swell * 0.15f));
		}
		else if (Type == ETDTowerType::Mantis)
		{
			// a mantis shrimp's tail fan doesn't wag like a fish's: it tilts a little as it balances, tucks in the wind-up and
			// fans out wide on the punch
			PoseRotation(Tail, FQuat(FVector::YAxisVector, IdleSin(AnimTime * 1.2f) * 0.06f + Windup * 0.12f - Kick * 0.22f));
			PoseLocationScale(Tail, Tail->GetRelativeLocation(), FVector(1.0f, 1.0f + 0.25f * FMath::Max(0.0f, Kick) - 0.08f * Windup, 1.0f));
		}
		else if (Type == ETDTowerType::Thresher)
		{
			// the thresher shark attacks with its long tail: it cocks the tail down and to the side in the wind-up, then whips
			// it up over its back and across. The slashing forms (and the Cyclone) whip much harder.
			const bool bSlasher = ModelForm == 2 || Adv == ETDAdvForm::Cyclone;
			const float Whip = FMath::Max(0.0f, Kick);
			const float Yaw = IdleSin(AnimTime * 4.0f) * 20.0f * (1.0f - Windup) - Windup * 25.0f + Kick * (bSlasher ? 40.0f : 18.0f);
			const float Pitch = Windup * 10.0f - Whip * (bSlasher ? 55.0f : 22.0f);
			PoseRotation(Tail, FRotator(Pitch, Yaw, 0).Quaternion());
		}
		else
		{
			// fish tails wag, and flick on a shot
			PoseRotation(Tail, FRotator(0, IdleSin(AnimTime * 4.0f) * 20.0f + Kick * 14.0f, 0).Quaternion());
		}
	}
	if (Tail2)
	{
		PoseRotation(Tail2, FRotator(0, IdleSin(AnimTime * 4.3f + 1.7f) * 20.0f + Kick * 14.0f, 0).Quaternion());
	}
	if (Tail3)
	{
		PoseRotation(Tail3, FRotator(0, IdleSin(AnimTime * 3.8f + 3.1f) * 20.0f + Kick * 14.0f, 0).Quaternion());
	}
	for (int32 i = 0; i < Throwers.Num(); ++i)
	{
		// whipped forward on its throw and eased back; the next arm to throw cocks behind the head first
		ThrowKicks[i] = FMath::Max(0.0f, ThrowKicks[i] - DeltaTime * 4.0f);
		// the arm swings through its throw over about 60 ms, so the arc reads, then springs back (the usual kick lands in one frame)
		const float ThrowU = 1.0f - ThrowKicks[i];
		const float Throw = ThrowKicks[i] <= 0.0f ? 0.0f
			: (ThrowU < OctopusThrowRise ? FMath::InterpEaseOut(0.0f, 1.0f, ThrowU / OctopusThrowRise, 2.0f)
				: TD::RecoilCurve(0.08f + (ThrowU - OctopusThrowRise) / (1.0f - OctopusThrowRise) * 0.92f));
		const float Cock = i == NextThrower ? Windup * 0.4f : 0.0f;
		// arms curl a little between throws
		PoseRotation(Throwers[i], FQuat(FVector::YAxisVector, Throw * 1.25f - Cock + IdleSin(AnimTime * 1.7f + i * 1.9f) * 0.12f));
	}
	if (Type != ETDTowerType::Jelly)
	{
		for (int32 i = 0; i < Tentacles.Num(); ++i)
		{
			const float Side = i == 0 ? -1.0f : 1.0f;
			FQuat Sway = FQuat::Identity;
			switch (Type)
			{
			case ETDTowerType::Mantis:		// stalked eyes wander independently, and lock forward before a punch
				Sway = FQuat(FVector::XAxisVector, IdleSin(AnimTime * 1.9f + i * 2.4f) * 0.3f * (1.0f - EyeLock)) * FQuat(FVector::ZAxisVector, IdleSin(AnimTime * 1.3f + i * 4.0f) * 0.5f * (1.0f - EyeLock));
				break;
			case ETDTowerType::Lionfish:	// fans held out to the sides, folding in before a shot and flaring on it
				Sway = FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Side * IdleSin(AnimTime * 1.5f) * 5.0f))
					* FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(Side * (-Kick * 16.0f + Windup * 12.0f + IdleSin(AnimTime * 1.5f + 1.0f) * 5.0f)));
				break;
			case ETDTowerType::Thresher:
				Sway = FQuat(FVector::XAxisVector, Side * (IdleSin(AnimTime * 1.3f) * 0.12f + Kick * 0.1f));
				break;
			case ETDTowerType::Archerfish:	// pectoral fins paddle, in pairs (left, right) for each fish, and flare on a shot
			{
				const float FinSide = i % 2 == 0 ? -1.0f : 1.0f;
				Sway = FQuat(FVector::ZAxisVector, -FinSide * (IdleSin(AnimTime * 3.2f + (i / 2) * 1.3f) * 0.35f + Kick * 0.3f));
				break;
			}
			case ETDTowerType::Humpback:	// slow flipper strokes, a big one on each pulse
				Sway = FQuat(FVector::XAxisVector, Side * (IdleSin(AnimTime * 1.4f) * 0.26f + Swell * 0.2f));
				break;
			case ETDTowerType::Octopus:	// sprawled arms shift a little
				Sway = FQuat(FVector::XAxisVector, IdleSin(AnimTime * 1.6f + i * 1.1f) * 0.05f) * FQuat(FVector::YAxisVector, IdleCos(AnimTime * 1.3f + i) * 0.05f);
				break;
			case ETDTowerType::AcidVent:	// tube worm plumes in the current, ducking from each pulse
				Sway = FQuat(FVector::XAxisVector, IdleSin(AnimTime * 1.5f + i) * 0.22f) * FQuat(FVector::YAxisVector, IdleCos(AnimTime * 1.2f + i * 1.3f) * 0.22f + Swell * 0.25f);
				break;
			default:
				break;
			}
			PoseRotation(Tentacles[i], Sway);
		}
	}
	for (USceneComponent* Club : Clubs)
	{
		// held up in front of the head, cocked back before a punch, whipped down and out by it and eased back
		const float Whip = FMath::Clamp(Kick * 1.05f, -0.15f, 1.0f);
		PoseRotation(Club, FQuat(FVector::YAxisVector, FMath::DegreesToRadians(-20.0f - Windup * 25.0f + Whip * 55.0f)));
	}
	if (Arcs.Num() > 0 && AnimPivot)
	{
		// the lightning rods stand still while the eel sways, aims and lunges: each arc swings about its rod's ball and stretches, so
		// its other end stays on the eel's head
		const FVector Rest = AnimBase + EelArcAnchor;
		const FVector Now = AnimPivot->GetRelativeTransform().TransformPosition(EelArcAnchor);
		for (USceneComponent* Arc : Arcs)
		{
			const FVector Ball = Arc->GetRelativeLocation();
			const FVector From = Rest - Ball;
			const FVector To = Now - Ball;
			PoseRotation(Arc, FQuat::FindBetweenVectors(From, To));
			PoseLocationScale(Arc, Ball, FVector(To.Size() / From.Size()));
		}
	}
	// smoke rises faster and fuller for a moment on each aura pulse
	PuffClock += DeltaTime * (1.0f + 2.0f * Swell);
	for (int32 i = 0; i < Puffs.Num(); ++i)
	{
		// smoke rises and swells from the chimney mouth, then thins away
		const float U = FMath::Frac(PuffClock * 0.2f + (float)i / (i < VentMainPuffs ? VentMainPuffs : Puffs.Num() - VentMainPuffs));
		const float Rise = i < VentMainPuffs ? 74.0f : 30.0f;
		const float Wander = 2.0f + U * (i < VentMainPuffs ? 11.0f : 6.0f);
		PoseLocationScale(Puffs[i], PuffBases[i] + FVector(IdleSin(AnimTime * 1.2f + i * 2.1f) * Wander + U * 5.0f, IdleCos(AnimTime * 0.9f + i * 1.7f) * Wander, U * Rise),
			FVector((0.55f + U * 1.5f) * (1.0f + 0.15f * Swell) * FMath::Min(1.0f, U * 6.0f) * FMath::Min(1.0f, (1.0f - U) * 5.0f)));
	}

	// one transform update per moved subtree: the pivot's carries every posed part under it
	if (bPivotMoved)
	{
		AnimPivot->UpdateComponentToWorld();
	}
	for (USceneComponent* Part : Posed)
	{
		if (!bPivotMoved || !Part->IsAttachedTo(AnimPivot))
		{
			Part->UpdateComponentToWorld();
		}
	}
	if (!bGhost && IsSupportTower())
	{
		// a ring of bubbles shows the aura working during a wave
		PulseCooldown -= DeltaTime;
		if (PulseCooldown <= 0.0f)
		{
			PulseCooldown = AuraPulseInterval;
			const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
			if (GameMode && GameMode->IsWaveActive())
			{
				const FLinearColor Color = Type == ETDTowerType::Humpback ? FLinearColor(0.75f, 0.92f, 1.0f) : FLinearColor(0.8f, 1.0f, 0.2f);
				ATDFx::SpawnRing(GetWorld(), GetActorLocation() + FVector(0, 0, PlinthHeight + 6.0f), 70.0f, Color);
			}
		}
	}

	if (!bAttacks)
	{
		return;
	}

	if (Adv == ETDAdvForm::Frenzy)
	{
		// +10% attack speed for each bleeding creature in range, up to +60%
		int32 Bleeding = 0;
		if (const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>())
		{
			const float RangeUU = GetRange() * TD::TileSize;
			for (const ATDEnemy* Enemy : GameMode->GetEnemies())
			{
				Bleeding += (Enemy && Enemy->IsTargetable() && Enemy->IsBleeding() && FVector::Dist2D(Enemy->GetActorLocation(), GetActorLocation()) <= RangeUU) ? 1 : 0;
			}
		}
		FrenzyBonus = FMath::Min(0.6f, 0.1f * Bleeding);
	}

	Cooldown -= DeltaTime;

	if (!Target)
	{
		// nothing in range: hold the current facing
		Cooldown = FMath::Max(Cooldown, 0.0f);
		return;
	}
	if (Cooldown > 0.0f)
	{
		return;
	}

	// carry the overshoot so fast towers keep their rate at high game speed / low frame rate
	Cooldown = FMath::Max(Cooldown + 1.0f / FMath::Max(0.01f, GetRate()), 0.0f);
	FireKick = 1.0f;
	WindupShown = 0.0f;	// the shot releases the wind-up at once; the kick takes over from here
	TDAudio::PlayShot(this, Type);

	switch (Type)
	{
	case ETDTowerType::Archerfish:	FireArcherfish(Target); break;
	case ETDTowerType::Thresher:	FireThresher(Target); break;
	case ETDTowerType::Jelly:	FireJelly(); break;
	case ETDTowerType::Puffer:	FirePuffer(Target); break;
	case ETDTowerType::Eel:		FireEel(Target); break;
	case ETDTowerType::Octopus:	FireOctopus(Target); break;
	case ETDTowerType::Mantis:	FireMantis(Target); break;
	default:					FireProjectile(Target, 0); break;
	}

	// Trident of the Deep King: every 3rd attack also strikes two more
	++AttackCount;
	if (HasUnique(ETDUnique::Trident) && TD::TridentStrikes(AttackCount) && Type != ETDTowerType::Jelly)
	{
		TridentStrike(Target);
	}
}

void ATDTower::TridentStrike(ATDEnemy* Target)
{
	const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
	if (!GameMode)
	{
		return;
	}
	const FVector Here = GetActorLocation();
	const float RangeUU = GetRange() * TD::TileSize;
	TArray<TPair<float, ATDEnemy*>> Near;
	for (ATDEnemy* Enemy : GameMode->GetEnemies())
	{
		if (Enemy && Enemy != Target && Enemy->IsTargetable() && (HitsFlying() || !Enemy->IsFlying()))
		{
			const float Distance = FVector::Dist2D(Here, Enemy->GetActorLocation());
			if (Distance <= RangeUU)
			{
				Near.Add(TPair<float, ATDEnemy*>(Distance, Enemy));
			}
		}
	}
	Near.Sort([](const TPair<float, ATDEnemy*>& A, const TPair<float, ATDEnemy*>& B) { return A.Key < B.Key; });
	const FVector Start = Muzzle ? Muzzle->GetComponentLocation() : Here + FVector(0, 0, 90);
	for (int32 i = 0; i < FMath::Min(TD::TridentExtraTargets, Near.Num()); ++i)
	{
		ATDEnemy* Extra = Near[i].Value;
		ATDFx::SpawnBolt(GetWorld(), { Start, Extra->GetAimLocation() }, FLinearColor(1.0f, 0.82f, 0.35f));
		ATDEnemy::DeliverHit(Extra, MakeHit(1.0f));
	}
}

void ATDTower::FireProjectile(ATDEnemy* Target, int32 Pierce, float DamageScale, const USceneComponent* From)
{
	const USceneComponent* Spout = From ? From : Muzzle.Get();
	const FVector Start = Spout ? Spout->GetComponentLocation() : GetActorLocation() + FVector(0, 0, 90);
	ATDProjectile::LaunchBolt(GetWorld(), Start, Target, MakeHit(DamageScale), Pierce, Stats.ProjectileSpeed, Type);
}

void ATDTower::FireArcherfish(ATDEnemy* Target)
{
	const int32 Pierce = TD::SkillCount(GetSkillRank(ArcherfishPiercingJet));
	if (Adv == ETDAdvForm::ArcherSchool)
	{
		// three fish, three targets (doubling up when fewer are in range)
		TArray<ATDEnemy*> Taken;
		Taken.Add(Target);
		ATDEnemy* Second = FindTarget(true, &Taken);
		Taken.Add(Second ? Second : Target);
		ATDEnemy* Third = FindTarget(true, &Taken);
		FireProjectile(Target, Pierce, 0.55f);
		FireProjectile(Second ? Second : Target, Pierce, 0.55f, Muzzle2);
		FireProjectile(Third ? Third : (Second ? Second : Target), Pierce, 0.55f, Muzzle3 ? Muzzle3.Get() : Muzzle2.Get());
		return;
	}
	if (Adv == ETDAdvForm::CrossfirePair)
	{
		// both jets at the one target, each hit leaving it more exposed
		FireProjectile(Target, Pierce, 0.65f);
		FireProjectile(Target, Pierce, 0.65f, Muzzle2);
		return;
	}
	if (Adv == ETDAdvForm::PressureLance)
	{
		// the jet carries on through everything in its path
		FireProjectile(Target, 99);
		return;
	}
	if (Form == 1)
	{
		// Twin Archers: the second fish spits at another target (or the same one if it's alone)
		TArray<ATDEnemy*> Taken;
		Taken.Add(Target);
		ATDEnemy* Second = FindTarget(true, &Taken);
		FireProjectile(Target, Pierce, 0.65f);
		FireProjectile(Second ? Second : Target, Pierce, 0.65f, Muzzle2);
		return;
	}
	FireProjectile(Target, Pierce + (Form == 2 ? 2 : 0));
}

void ATDTower::FireThresher(ATDEnemy* Target)
{
	if (Adv == ETDAdvForm::Cyclone)
	{
		// no thrown tooth: every attack is a slash that hits and bleeds everything in range
		FireSlash(Target, GetRange(), 0.6f, 0.0f);
		return;
	}
	FireProjectile(Target, 0);
	if (Form != 2)
	{
		return;
	}

	// Sweeper: the snout slashes everything close to the sawfish, leaving it bleeding (Tail Whip: further, and it knocks them back)
	const bool bWhip = Adv == ETDAdvForm::TailWhip;
	FireSlash(nullptr, bWhip ? 2.0f : 1.2f, 0.0f, bWhip ? 0.5f : 0.0f);
}

void ATDTower::FireSlash(ATDEnemy* Target, float RadiusTiles, float DamageScale, float KnockbackTiles)
{
	const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
	if (!GameMode)
	{
		return;
	}
	const FVector Here = GetActorLocation();
	const float RadiusUU = RadiusTiles * TD::TileSize;
	TArray<ATDEnemy*> Slashed;
	for (ATDEnemy* Enemy : GameMode->GetEnemies())
	{
		if (Enemy && Enemy->IsTargetable() && (HitsFlying() || !Enemy->IsFlying() || DamageScale <= 0.0f) && FVector::Dist2D(Here, Enemy->GetActorLocation()) <= RadiusUU)
		{
			Slashed.Add(Enemy);
		}
	}
	for (ATDEnemy* Enemy : Slashed)
	{
		if (DamageScale > 0.0f)
		{
			// a hit carries the bleed (and the creature it was aimed at gets the full XP)
			FTDHit Hit = MakeHit(DamageScale);
			Hit.XpScale = Enemy == Target ? 1.0f : TD::XpScaleArea;
			ATDEnemy::DeliverHit(Enemy, Hit);
		}
		else if (Stats.BleedPercent > 0.0f)
		{
			Enemy->ApplyBleed(Stats.BleedPercent, Stats.BleedDuration, this);
		}
		if (KnockbackTiles > 0.0f && Enemy->IsTargetable())
		{
			Enemy->Knockback(KnockbackTiles);
		}
	}
	if (Slashed.Num() > 0)
	{
		ATDFx::SpawnRing(GetWorld(), Here + FVector(0, 0, 40), RadiusUU, FLinearColor(1.0f, 0.45f, 0.45f));
	}
}

void ATDTower::FireMantis(ATDEnemy* Target)
{
	// the club lands instantly, with a burst of cavitation bubbles (the hit may destroy the target)
	const FVector Impact = Target->GetAimLocation();
	const FVector Ground = Target->GetActorLocation();
	ATDEnemy* Second = nullptr;
	if (Adv == ETDAdvForm::TwinSpear)
	{
		// both spears strike: the second at the next creature in range
		TArray<ATDEnemy*> Taken;
		Taken.Add(Target);
		Second = FindTarget(HitsFlying(), &Taken);
	}
	ATDEnemy::DeliverHit(Target, MakeHit());
	ATDFx::SpawnBurst(GetWorld(), Impact, 34.0f, FLinearColor(0.75f, 0.95f, 1.0f));
	if (Second && Second->IsTargetable())
	{
		ATDFx::SpawnBurst(GetWorld(), Second->GetAimLocation(), 34.0f, FLinearColor(0.75f, 0.95f, 1.0f));
		ATDEnemy::DeliverHit(Second, MakeHit());
	}

	// Smasher: the shockwave hits ground creatures within a tile of the impact
	// (Cavitation Smasher: two tiles, harder, and it stuns; Shell Breaker: half a tile)
	if (Form == 1)
	{
		const float WaveTiles = Adv == ETDAdvForm::CavitationSmasher ? 2.0f : (Adv == ETDAdvForm::ShellBreaker ? 0.5f : 1.0f);
		const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
		if (!GameMode)
		{
			return;
		}
		TArray<ATDEnemy*> Around;
		for (ATDEnemy* Enemy : GameMode->GetEnemies())
		{
			if (Enemy && Enemy != Target && Enemy->IsTargetable() && !Enemy->IsFlying() && FVector::Dist2D(Ground, Enemy->GetActorLocation()) <= WaveTiles * TD::TileSize)
			{
				Around.Add(Enemy);
			}
		}
		const bool bCavitation = Adv == ETDAdvForm::CavitationSmasher;
		FTDHit Wave = MakeHit(bCavitation ? 0.75f : 0.5f);
		Wave.StunChance = bCavitation ? 1.0f : 0.0f;
		Wave.bSecondary = true;
		Wave.XpScale = TD::XpScaleArea;
		for (ATDEnemy* Enemy : Around)
		{
			Enemy->ApplyHit(Wave);
		}
		ATDFx::SpawnRing(GetWorld(), FVector(Ground.X, Ground.Y, 20.0f), WaveTiles * TD::TileSize, FLinearColor(0.75f, 0.95f, 1.0f));
	}
}

void ATDTower::FireOctopus(ATDEnemy* Target)
{
	if (ThrowKicks.Num() > 0)
	{
		ThrowKicks[NextThrower] = 1.0f;
		NextThrower = (NextThrower + 1) % ThrowKicks.Num();
	}

	// Eight Arms: each extra rank adds another target to the volley
	TArray<ATDEnemy*> Targets;
	Targets.Add(Target);
	const int32 ExtraTargets = TD::SkillCount(GetSkillRank(OctopusArms)) + (Form == 1 ? 2 : 0) + (Adv == ETDAdvForm::ManyArmed ? 4 : 0);	// Juggler throws at 2 more, Many-Armed 4 more again
	for (int32 i = 0; i < ExtraTargets; ++i)
	{
		if (ATDEnemy* Extra = FindTarget(true, &Targets))
		{
			Targets.Add(Extra);
		}
	}
	for (ATDEnemy* Enemy : Targets)
	{
		FireProjectile(Enemy, 0);
	}
}

void ATDTower::FireJelly()
{
	const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
	if (!GameMode)
	{
		return;
	}

	const float RangeUU = GetRange() * TD::TileSize;
	const FVector Here = GetActorLocation();
	const float NeurotoxinBonus = 0.5f * TD::SkillPower(GetSkillRank(JellyNeurotoxin));

	// Moon Jelly: every third pulse stuns (Lion's Mane every fourth; Crystal Jelly's stun lasts longer and marks for crits)
	const bool bStunPulse = Form == 2 && (++PulseCount % (Adv == ETDAdvForm::LionsMane ? 4 : 3)) == 0;

	// copy: hits may kill and remove enemies from the list
	TArray<ATDEnemy*> Hits;
	for (ATDEnemy* Enemy : GameMode->GetEnemies())
	{
		if (Enemy && Enemy->IsTargetable() && FVector::Dist2D(Here, Enemy->GetActorLocation()) <= RangeUU)
		{
			Hits.Add(Enemy);
		}
	}

	for (ATDEnemy* Enemy : Hits)
	{
		const bool bWasSlowed = Enemy->IsSlowed();
		Enemy->ApplySlow(Stats.SlowFactor, JellySlowDuration);
		AddXp(TD::JellySlowXp * (1.0f - Stats.SlowFactor));
		FTDHit Hit = MakeHit(bWasSlowed ? 1.0f + NeurotoxinBonus : 1.0f);
		Hit.XpScale = TD::XpScaleArea;
		if (bStunPulse)
		{
			Hit.StunChance = 1.0f;
			Hit.StunDuration = Adv == ETDAdvForm::CrystalJelly ? 0.8f : 0.5f;
			Hit.CritMarkTime = Adv == ETDAdvForm::CrystalJelly ? 2.0f : 0.0f;
		}
		Enemy->ApplyHit(Hit);
	}

	ATDFx::SpawnRing(GetWorld(), Here + FVector(0, 0, 36), RangeUU, bStunPulse ? FLinearColor(0.85f, 0.9f, 1.0f) : FLinearColor(1.0f, 0.6f, 0.9f));
}

void ATDTower::FirePuffer(ATDEnemy* Target)
{
	const FVector Start = Muzzle ? Muzzle->GetComponentLocation() : GetActorLocation() + FVector(0, 0, 110);
	FVector Land = Target->GetActorLocation();
	Land.Z = 0.0f;
	const float Shrapnel = 0.25f * TD::SkillPower(GetSkillRank(PufferShrapnel));
	const TCHAR* const Look = ATDProjectile::BombLook(Form, Adv);
	if (Form == 1)
	{
		// Cluster Puffer: three bomblets in a ring around the target, each with its own crit roll
		// (Urchin Swarm: five that each leave spikes; Chain Burst: each bursts once more into two)
		const int32 Count = Adv == ETDAdvForm::UrchinSwarm ? 5 : 3;
		const float Share = Adv == ETDAdvForm::UrchinSwarm ? 0.35f : 0.45f;
		const float Spikes = Adv == ETDAdvForm::UrchinSwarm ? Shrapnel + 0.5f : Shrapnel;
		const float Spread = (Count > 3 ? 0.7f : 0.55f) * TD::TileSize;
		const float Yaw0 = FMath::FRandRange(0.0f, 360.0f / Count);
		for (int32 i = 0; i < Count; ++i)
		{
			FTDHit Bomblet = MakeHit(Share);
			Bomblet.XpScale = TD::XpScaleArea;
			const FVector Offset = FRotator(0.0f, Yaw0 + 360.0f / Count * i, 0.0f).RotateVector(FVector(Spread, 0.0f, 0.0f));
			ATDProjectile::LaunchBomb(GetWorld(), Start, Land + Offset, Bomblet, Stats.Splash * 0.65f, Spikes, Stats.ProjectileSpeed, Adv == ETDAdvForm::ChainBurst ? 2 : 0, Look);
		}
		return;
	}
	if (Adv == ETDAdvForm::BarrageLobber)
	{
		// three shells: one on the toughest creature and two either side of it
		const FVector Across = FVector::CrossProduct((Land - GetActorLocation()).GetSafeNormal2D(), FVector::UpVector);
		for (int32 i = -1; i <= 1; ++i)
		{
			FTDHit Shell = MakeHit(0.5f);
			Shell.XpScale = TD::XpScaleArea;
			ATDProjectile::LaunchBomb(GetWorld(), Start, Land + Across * (i * 0.8f * TD::TileSize), Shell, Stats.Splash, Shrapnel, Stats.ProjectileSpeed, 0, Look);
		}
		return;
	}
	FTDHit Hit = MakeHit();
	Hit.XpScale = TD::XpScaleArea;
	ATDProjectile::LaunchBomb(GetWorld(), Start, Land, Hit, Stats.Splash, Shrapnel, Stats.ProjectileSpeed, 0, Look);
}

void ATDTower::FireEel(ATDEnemy* Target)
{
	const ATDGameMode* GameMode = GetWorld()->GetAuthGameMode<ATDGameMode>();
	if (!GameMode)
	{
		return;
	}

	// collect the chain first, then apply damage (kills remove enemies from the list)
	TArray<ATDEnemy*> Chain;
	Chain.Add(Target);
	while (Chain.Num() < Stats.Chain)
	{
		const FVector From = Chain.Last()->GetActorLocation();
		ATDEnemy* Next = nullptr;
		float NextDistance = EelJumpRange * TD::TileSize * (Form == 1 ? 2.0f : 1.0f);	// Storm Eel jumps twice as far
		for (ATDEnemy* Enemy : GameMode->GetEnemies())
		{
			// Thunderhead: the bolt may jump back to a creature it already hit, just not straight back to the last one
			const bool bTaken = Adv == ETDAdvForm::Thunderhead ? Enemy == Chain.Last() : Chain.Contains(Enemy);
			if (!Enemy || !Enemy->IsTargetable() || bTaken)
			{
				continue;
			}
			const float Distance = FVector::Dist2D(From, Enemy->GetActorLocation());
			if (Distance <= NextDistance)
			{
				NextDistance = Distance;
				Next = Enemy;
			}
		}
		if (!Next)
		{
			break;
		}
		Chain.Add(Next);
	}

	TArray<FVector> Points;
	Points.Add(Muzzle ? Muzzle->GetComponentLocation() : GetActorLocation() + FVector(0, 0, 140));
	for (ATDEnemy* Enemy : Chain)
	{
		Points.Add(Enemy->GetAimLocation());
	}

	// Capacitor Eel: every 4th bolt is a big one that stuns, the three between are weak
	const bool bCapacitor = Adv == ETDAdvForm::CapacitorEel;
	const bool bBigBolt = bCapacitor && (++PulseCount % 4) == 0;
	float Scale = bCapacitor ? (bBigBolt ? 5.0f : 0.5f) : 1.0f;
	for (int32 i = 0; i < Chain.Num(); ++i)
	{
		ATDEnemy* Enemy = Chain[i];
		if (!Enemy || !Enemy->IsTargetable())
		{
			continue;	// a Thunderhead bolt coming back to one it already killed
		}
		FTDHit Hit = MakeHit(Scale);
		Hit.ChainExtra = 0;		// the eel's own chain replaces the item chain
		Hit.XpScale = (i == 0) ? 1.0f : TD::XpScaleArea;
		if (bBigBolt)
		{
			Hit.StunChance = 1.0f;
			Hit.StunDuration = 1.2f;
		}
		ATDEnemy::DeliverHit(Enemy, Hit);
		Scale *= (Form == 1) ? 1.0f : EelJumpFalloff;
	}

	ATDFx::SpawnBolt(GetWorld(), Points, bBigBolt ? FLinearColor(1.0f, 1.0f, 0.85f) : FLinearColor(1.0f, 0.95f, 0.4f));
}
