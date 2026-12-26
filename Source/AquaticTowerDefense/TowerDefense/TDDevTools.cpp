// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#include "TDDevTools.h"
#include "TDPlayerController.h"
#include "TDGameMode.h"
#include "TDGrid.h"
#include "TDTower.h"
#include "TDEnemy.h"
#include "TDHUD.h"
#include "TDPickup.h"
#include "TDIcons.h"
#include "TDRun.h"
#include "TDSaveGame.h"
#include "TDCameraPawn.h"
#include "Engine/LocalPlayer.h"
#include "SceneView.h"
#include "Engine/GameViewportClient.h"
#include "AquaticTowerDefense.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/App.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "GameFramework/GameUserSettings.h"
#include "RHIStats.h"
#include "DynamicRHI.h"
#include "RenderTimer.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "ProfilingDebugging/MiscTrace.h"

// ---------------------------------------------------------------------------------------------
// Console commands (on the player controller)
// ---------------------------------------------------------------------------------------------

#if !UE_BUILD_SHIPPING
namespace
{
	void UseFirstMap(ATDGameMode* GameMode);
}
#endif

void ATDPlayerController::ATDUITest()
{
#if !UE_BUILD_SHIPPING
	UseFirstMap(GetTDGameMode());
	DevTask = MakeShared<FTDUITest>(this);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST started"));
#endif
}

void ATDPlayerController::ATDCreatureTest()
{
#if !UE_BUILD_SHIPPING
	UseFirstMap(GetTDGameMode());
	DevTask = MakeShared<FTDUITest>(this, true);
#endif
}

void ATDPlayerController::ATDHoldAlt(int32 bHold)
{
#if !UE_BUILD_SHIPPING
	bDevHoldAlt = bHold != 0;
#endif
}

void ATDPlayerController::ATDMap(int32 Map)
{
#if !UE_BUILD_SHIPPING
	if (ATDGameMode* GameMode = GetTDGameMode())
	{
		GameMode->ForceMap(Map);
		GameMode->StartNewGame();
	}
#endif
}

#if !UE_BUILD_SHIPPING
namespace
{
	/** Scripted tools expect the first map's layout */
	void UseFirstMap(ATDGameMode* GameMode)
	{
		if (!GameMode)
		{
			return;
		}
		GameMode->ForceMap(0);
		if (TD::GetMap() != 0 && GameMode->GetGrid())
		{
			TD::SetMap(0);
			GameMode->GetGrid()->ResetBoard();
		}
	}
}
#endif

void ATDPlayerController::ATDSelect(int32 X, int32 Y)
{
#if !UE_BUILD_SHIPPING
	const ATDGameMode* GameMode = GetTDGameMode();
	if (ATDTower* Tower = (GameMode && GameMode->GetGrid()) ? GameMode->GetGrid()->GetTowerAt(FIntPoint(X, Y)) : nullptr)
	{
		SelectPlacedTower(Tower);
	}
	else
	{
		// no tower there: clear the selection and close storage (a clean board for screenshots)
		ClearSelection();
		bStorageOpen = false;
	}
#endif
}

void ATDPlayerController::ATDTab(int32 Tab)
{
#if !UE_BUILD_SHIPPING
	SetPanelTab(Tab);
#endif
}

void ATDPlayerController::ATDCursor(float FractionX, float FractionY)
{
#if !UE_BUILD_SHIPPING
	int32 SizeX = 0, SizeY = 0;
	GetViewportSize(SizeX, SizeY);
	if (FractionX < 0.0f || FractionY < 0.0f)
	{
		SimSetCursor(FVector2D(5.0f, 300.0f));
		return;
	}
	SimSetCursor(FVector2D(FractionX * SizeX, FractionY * SizeY));
#endif
}

void ATDPlayerController::ATDSellCard(float Delay)
{
#if !UE_BUILD_SHIPPING
	// a delay lets a late ATDShot catch the button inside its short confirm window
	if (Delay > 0.0f)
	{
		FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(this, [this](float)
		{
			ATDSellCard(0.0f);
			return false;
		}), Delay);
		return;
	}
	// with nothing selected, picks the first tower that levels (walls sell at once, without arming the button)
	if (!SelectedTower.IsValid())
	{
		const ATDGameMode* GameMode = GetTDGameMode();
		if (const ATDGrid* Grid = GameMode ? GameMode->GetGrid() : nullptr)
		{
			for (ATDTower* Tower : Grid->GetTowers())
			{
				if (Tower && Tower->CanProgress())
				{
					SelectPlacedTower(Tower);
					break;
				}
			}
		}
	}
	if (SelectedTower.IsValid() && SelectedTower->CanProgress() && !IsSellConfirmOpen())
	{
		SellSelected();
	}
#endif
}

void ATDPlayerController::ATDExportIcons()
{
#if !UE_BUILD_SHIPPING
	const FString Directory = FPaths::ProjectSavedDir() / TEXT("Icons");
	const bool bOk = TDIcons::Export(Directory);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("ICONS exported to %s: %s"), *Directory, bOk ? TEXT("ok") : TEXT("failed"));
#endif
}

void ATDPlayerController::ATDIconSheet(int32 Kind, int32 Cell, int32 Columns)
{
#if !UE_BUILD_SHIPPING
	const FString Path = FPaths::ProjectSavedDir() / TEXT("Icons") / FString::Printf(TEXT("Family_%d.png"), Kind);
	const bool bOk = TDIcons::ExportFamily((ETDIcon)FMath::Clamp(Kind, 0, 255), Path, FMath::Clamp(Cell, 16, 1024), FMath::Max(1, Columns));
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("ICONSHEET %s: %s"), *Path, bOk ? TEXT("ok") : TEXT("failed"));
	if (FParse::Param(FCommandLine::Get(), TEXT("ATDIconQuit")))
	{
		FPlatformMisc::RequestExit(false);
	}
#endif
}

void ATDPlayerController::ATDSim(int32 Strategy, int32 Waves, float TimeScale)
{
#if !UE_BUILD_SHIPPING
	// -ATDMap=N on the command line picks the map (the game mode already forces it); otherwise map 0
	int32 CommandLineMap = -1;
	if (!FParse::Value(FCommandLine::Get(), TEXT("ATDMap="), CommandLineMap))
	{
		UseFirstMap(GetTDGameMode());
	}
	DevTask = MakeShared<FTDSim>(this, Strategy, Waves, TimeScale);
#endif
}

void ATDPlayerController::ATDPerf(int32 Count)
{
#if !UE_BUILD_SHIPPING
	UseFirstMap(GetTDGameMode());
	DevTask = MakeShared<FTDPerf>(this, Count);
#endif
}

void ATDPlayerController::ATDTour()
{
#if !UE_BUILD_SHIPPING
	DevTask = MakeShared<FTDTour>(this);
#endif
}

#if !UE_BUILD_SHIPPING

// ---------------------------------------------------------------------------------------------
// Screenshot tour
// ---------------------------------------------------------------------------------------------

bool FTDTour::Tick(float RealDeltaTime)
{
	// each entry runs, then the next one follows a second and a half later
	static const TCHAR* const Commands[] = {
		TEXT("ATDDemo 8 0"), TEXT("Shot showui"),						// tower stats with storage
		TEXT("ATDTab 1"), TEXT("Shot showui"),							// items
		TEXT("ATDTab 2"), TEXT("Shot showui"),							// skills
		TEXT("ATDPreview 3 10 10"), TEXT("Shot showui"),				// tower about to be built
		TEXT("ATDMenu 1"), TEXT("Shot showui"),
		TEXT("ATDMenu 2"), TEXT("Shot showui"),
		TEXT("ATDMenu 3"), TEXT("Shot showui"),
		TEXT("ATDMenu 4"), TEXT("Shot showui"),
		// with -ATDTourFull: the victory menu, a dock tooltip and the armed Sell button too
		TEXT("ATDMenu 5"), TEXT("Shot showui"),
		TEXT("ATDMenu 0"), TEXT("ATDCursor 0.17 0.93"), TEXT("Shot showui"),	// tooltip on a dock card
		TEXT("ATDCursor 0.475 0.04"), TEXT("Shot showui"), TEXT("ATDCursor 0.455 0.082"), TEXT("Shot showui"),				// next-wave tooltip: odds, armor, your best towers, counter tip
		TEXT("ATDCursor -1 -1"), TEXT("ATDSellCard"), TEXT("Shot showui"),
		TEXT("ATDMenu 6"), TEXT("Shot showui"),							// new game setup
		TEXT("ATDBoons 1"), TEXT("Shot showui"),						// boon offer with a cursed card (left open: it waits for a pick)
	};
	// -ATDTourRun: only the run screens (setup, run strip with boons and mutators, mastery, boon offer)
	static const TCHAR* const RunCommands[] = {
		TEXT("ATDMenu 6"), TEXT("Shot showui"),
		TEXT("ATDAbyss 4"), TEXT("ATDBoons 0"), TEXT("ATDPickBoon"), TEXT("ATDBoons 1"), TEXT("ATDPickBoon"), TEXT("ATDBoons 0"), TEXT("ATDPickBoon"),
		TEXT("ATDMenu 0"), TEXT("Shot showui"),
		TEXT("ATDMastery 1 1000000"), TEXT("ATDMastery 2 250000"), TEXT("ATDMastery 3 60000"), TEXT("ATDMastery 4 15000"), TEXT("ATDMastery 5 4500"), TEXT("ATDMenu 8"), TEXT("Shot showui"),
		TEXT("ATDMenu 0"), TEXT("ATDBoons 1"), TEXT("Shot showui"),
	};
	const bool bRunOnly = FParse::Param(FCommandLine::Get(), TEXT("ATDTourRun"));
	const TCHAR* const* List = bRunOnly ? RunCommands : Commands;
	int32 CommandCount = bRunOnly ? UE_ARRAY_COUNT(RunCommands) : (FParse::Param(FCommandLine::Get(), TEXT("ATDTourFull")) ? UE_ARRAY_COUNT(Commands) : 16);
	// -ATDTourFile=<path>: a custom list, one command per line (blank lines and lines starting with # are skipped)
	if (!bFileRead)
	{
		bFileRead = true;
		FString TourFile;
		if (FParse::Value(FCommandLine::Get(), TEXT("ATDTourFile="), TourFile))
		{
			TArray<FString> Lines;
			FFileHelper::LoadFileToStringArray(Lines, *TourFile);
			for (FString& Line : Lines)
			{
				Line.TrimStartAndEndInline();
				if (!Line.IsEmpty() && !Line.StartsWith(TEXT("#")))
				{
					FileCommands.Add(Line);
				}
			}
		}
	}
	if (FileCommands.Num() > 0)
	{
		CommandCount = FileCommands.Num();
	}

	ATDPlayerController* P = PC.Get();
	if (!P)
	{
		return false;
	}
	Timer -= RealDeltaTime;
	if (Timer > 0.0f)
	{
		return true;
	}
	Timer = 1.5f;
	if (Index == 0)
	{
		P->SimSetCursor(FVector2D(5.0f, 300.0f));	// away from the buttons, so no tooltip covers the shots
		// -ATDTourScale=130: shoot at another interface size (not saved: the settings only save from the menu)
		float Scale = 0.0f;
		if (FParse::Value(FCommandLine::Get(), TEXT("ATDTourScale="), Scale) && Scale > 0.0f)
		{
			if (ATDGameMode* GameMode = P->GetWorld() ? P->GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr)
			{
				GameMode->SetUIScalePercent(Scale);
			}
		}
	}
	if (Index >= CommandCount)
	{
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("TOUR DONE"));
		P->ConsoleCommand(TEXT("Quit"));
		return false;
	}
	if (FileCommands.Num() > 0)
	{
		P->ConsoleCommand(FileCommands[Index++]);
	}
	else
	{
		P->ConsoleCommand(List[Index++]);
	}
	return true;
}

namespace
{
	ATDGameMode* GM(ATDPlayerController* PC)
	{
		return PC ? PC->GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr;
	}

	ATDHUD* HUDOf(ATDPlayerController* PC)
	{
		return PC ? Cast<ATDHUD>(PC->GetHUD()) : nullptr;
	}

	FVector2D CellToScreen(ATDPlayerController* PC, const FIntPoint& Cell)
	{
		FVector2D Screen(-1, -1);
		PC->ProjectWorldLocationToScreen(TD::CellToWorld(Cell), Screen);
		return Screen;
	}
}

// ---------------------------------------------------------------------------------------------
// UI test
// ---------------------------------------------------------------------------------------------

FTDUITest::FTDUITest(ATDPlayerController* InPC, bool bCreatures)
	: PC(InPC)
{
	if (bCreatures)
	{
		BuildCreatureScript();
	}
	else
	{
		BuildScript();
	}
}

void FTDUITest::BuildCreatureScript()
{
	TWeakObjectPtr<ATDPlayerController> WeakPC = PC;
	auto G = [WeakPC]() { return GM(WeakPC.Get()); };
	// the first living creature of a type
	auto Find = [G](ETDEnemyType Type) -> ATDEnemy*
	{
		for (ATDEnemy* Enemy : G()->GetEnemies())
		{
			if (Enemy && Enemy->IsAlive() && Enemy->GetEnemyType() == Type)
			{
				return Enemy;
			}
		}
		return nullptr;
	};
	auto Shot = [this, WeakPC, G, Find](const FString& Name, ETDEnemyType Type, float Width)
	{
		Do(Name + TEXT(": camera"), [WeakPC, Find, Type, Width]()
		{
			ATDCameraPawn* Camera = Cast<ATDCameraPawn>(WeakPC->GetPawn());
			if (const ATDEnemy* Enemy = Find(Type); Camera && Enemy)
			{
				Camera->DevLookAt(Enemy->GetActorLocation(), Width);
			}
		});
		Do(Name + TEXT(": shot"), [WeakPC, Name]()
		{
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST SHOT: %s"), *Name);
			WeakPC->ConsoleCommand(TEXT("Shot showui"));
		});
	};
	auto Clear = [this, G]()
	{
		Do(TEXT("clear the board"), [G]()
		{
			for (ATDEnemy* Enemy : TArray<TObjectPtr<ATDEnemy>>(G()->GetEnemies()))
			{
				for (int32 i = 0; i < 8 && Enemy && Enemy->IsAlive(); ++i)
				{
					Enemy->DealDamage(1e9f, nullptr);
				}
			}
		});
		Wait(1.5f);
	};
	auto Spawn = [this, G](ETDEnemyType Type, float Health = 1000.0f, float Speed = 1.0f)
	{
		Do(TEXT("spawn"), [G, Type, Health, Speed]() { G()->DebugSpawnEnemy(Type, Health, Speed); });
	};
	TSharedRef<float> Mark = MakeShared<float>(0.0f);
	TSharedRef<int32> Walls = MakeShared<int32>(0);

	Do(TEXT("new game"), [G]() { G()->StartNewGame(); G()->DebugAddPearls(1000000); G()->DebugSetLives(1000); });
	Wait(2.0f);

	Spawn(ETDEnemyType::HorseshoeCrab);
	Wait(0.7f);	// (its first burrow comes after a second at the earliest)
	Shot(TEXT("horseshoe crab"), ETDEnemyType::HorseshoeCrab, 620.0f);
	Check(TEXT("Horseshoe Crab: starts above the sand"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::HorseshoeCrab); return E && E->IsTargetable(); });
	WaitFor(TEXT("Horseshoe Crab: burrows"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::HorseshoeCrab); return E && E->IsBuried(); }, 6.0f);
	Check(TEXT("Horseshoe Crab: a hit does nothing while buried"), [Find]()
	{
		ATDEnemy* E = Find(ETDEnemyType::HorseshoeCrab);
		const float Before = E->GetHealth();
		FTDHit Hit;
		Hit.Damage = 500.0f;
		E->ApplyHit(Hit);
		return E->GetHealth() == Before && !E->IsTargetable();
	});
	Wait(0.6f);
	Shot(TEXT("horseshoe crab buried"), ETDEnemyType::HorseshoeCrab, 620.0f);
	WaitFor(TEXT("Horseshoe Crab: comes up again"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::HorseshoeCrab); return E && E->IsTargetable(); }, 4.0f);
	Check(TEXT("Horseshoe Crab: hits land again"), [Find]()
	{
		ATDEnemy* E = Find(ETDEnemyType::HorseshoeCrab);
		const float Before = E->GetHealth();
		FTDHit Hit;
		Hit.Damage = 500.0f;
		E->ApplyHit(Hit);
		return E->GetHealth() < Before;
	});
	Clear();

	Spawn(ETDEnemyType::Turtle);
	Spawn(ETDEnemyType::CleanerShrimp);
	Do(TEXT("hurt both"), [Find, Mark]()
	{
		for (const ETDEnemyType Type : { ETDEnemyType::Turtle, ETDEnemyType::CleanerShrimp })
		{
			ATDEnemy* E = Find(Type);
			E->DealDamage(E->GetMaxHealth() * 0.5f, nullptr);
		}
		*Mark = Find(ETDEnemyType::Turtle)->GetHealth();
	});
	Wait(2.0f);
	Shot(TEXT("cleaner shrimp healing"), ETDEnemyType::CleanerShrimp, 620.0f);
	Check(TEXT("Cleaner Shrimp: heals its neighbour"), [Find, Mark]() { ATDEnemy* E = Find(ETDEnemyType::Turtle); return E && E->GetHealth() > *Mark + E->GetMaxHealth() * 0.02f; });
	Check(TEXT("Cleaner Shrimp: doesn't heal itself"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::CleanerShrimp); return E && E->GetHealth() < E->GetMaxHealth() * 0.505f; });
	Clear();

	// walls all over: no creature may take one down
	Do(TEXT("walls"), [G, Walls]()
	{
		for (int32 X = 1; X < TD::Cols; ++X)
		{
			for (int32 Y = 0; Y < TD::Rows; ++Y)
			{
				if ((X + 2 * Y) % 5 == 0)
				{
					G()->TryPlaceTower(FIntPoint(X, Y), ETDTowerType::Wall, true);
				}
			}
		}
		*Walls = G()->GetGrid()->GetTowers().Num();
	});
	Check(TEXT("Walls stand"), [Walls]() { return *Walls > 20; });
	Spawn(ETDEnemyType::SeaStar);
	Do(TEXT("split the sea star"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::SeaStar); E->DealDamage(E->GetMaxHealth() * 0.6f, nullptr); });
	Check(TEXT("Sea Star: splits"), [G]() { return G()->GetEnemies().Num() >= 2; });
	Wait(8.0f);
	Check(TEXT("Sea Star: its copies leave the walls alone"), [G, Walls]() { return G()->GetGrid()->GetTowers().Num() == *Walls; });
	Clear();
	Clear();
	Spawn(ETDEnemyType::Parrotfish);
	Wait(6.0f);
	Shot(TEXT("parrotfish among walls"), ETDEnemyType::Parrotfish, 620.0f);
	WaitFor(TEXT("Parrotfish: swims all the way to the reef"), [Find]() { return Find(ETDEnemyType::Parrotfish) == nullptr; }, 60.0f);
	Check(TEXT("Parrotfish: leaves every wall standing"), [G, Walls]() { return G()->GetGrid()->GetTowers().Num() == *Walls; });

	// slippery scales: everything slides off at first, then it holds like on any other creature
	auto Hinder = [this, Find]()
	{
		Do(TEXT("slow, stun and poison it"), [Find]() { if (ATDEnemy* E = Find(ETDEnemyType::Parrotfish)) { E->ApplySlow(0.5f, 3.0f); E->ApplyStun(3.0f); E->ApplyPoison(1.0f, 3.0f, nullptr); } });
	};
	auto Count = [Find]() { TArray<ETDStatus> On; if (ATDEnemy* E = Find(ETDEnemyType::Parrotfish)) { E->GetStatuses(On); } return (On.Contains(ETDStatus::Slow) ? 1 : 0) + (On.Contains(ETDStatus::Stun) ? 1 : 0) + (On.Contains(ETDStatus::Poison) ? 1 : 0); };
	Spawn(ETDEnemyType::Parrotfish);
	Wait(1.5f);
	Hinder();
	Check(TEXT("Parrotfish: shakes off the first slow, stun and poison"), [Find, Count]() { return Find(ETDEnemyType::Parrotfish) && Count() == 0; });
	Shot(TEXT("parrotfish slips free"), ETDEnemyType::Parrotfish, 620.0f);
	Wait(2.0f);
	Hinder();
	Check(TEXT("Parrotfish: the next ones hold"), [Count]() { return Count() == 3; });
	Clear();

	Do(TEXT("new game"), [G]() { G()->StartNewGame(); G()->DebugAddPearls(1000000); G()->DebugSetLives(1000); });
	Wait(1.0f);
	Spawn(ETDEnemyType::Nautilus);
	Wait(4.0f);
	Shot(TEXT("elder nautilus"), ETDEnemyType::Nautilus, 800.0f);
	WaitFor(TEXT("Elder Nautilus: withdraws"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::Nautilus); return E && E->IsWithdrawn(); }, 9.0f);
	Check(TEXT("Elder Nautilus: takes a quarter of the damage"), [Find]()
	{
		ATDEnemy* E = Find(ETDEnemyType::Nautilus);
		const float Before = E->GetHealth(), Amount = E->GetMaxHealth() * 0.1f;
		E->DealDamage(Amount, nullptr);
		return FMath::IsNearlyEqual(Before - E->GetHealth(), Amount * ATDEnemy::WithdrawDamage, Amount * 0.01f);
	});
	Wait(1.0f);
	Shot(TEXT("elder nautilus withdrawn"), ETDEnemyType::Nautilus, 800.0f);
	WaitFor(TEXT("Elder Nautilus: comes out"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::Nautilus); return E && !E->IsWithdrawn(); }, 4.0f);
	Clear();

	Spawn(ETDEnemyType::Anglerfish, 1000.0f, 0.6f);
	Wait(3.0f);
	Do(TEXT("towers near the angler"), [G, Find]()
	{
		const FIntPoint At = Find(ETDEnemyType::Anglerfish)->GetCurrentCell();
		G()->TryPlaceTower(At + FIntPoint(1, 1), ETDTowerType::Archerfish, true);
		G()->TryPlaceTower(At + FIntPoint(1, -1), ETDTowerType::Archerfish, true);
		G()->TryPlaceTower(At + FIntPoint(6, 3), ETDTowerType::Archerfish, true);
	});
	auto Asleep = [G]()
	{
		int32 Count = 0;
		for (const ATDTower* Tower : G()->GetGrid()->GetTowers())
		{
			Count += Tower && Tower->IsLulled();
		}
		return Count;
	};
	Shot(TEXT("gloom angler"), ETDEnemyType::Anglerfish, 800.0f);
	WaitFor(TEXT("Gloom Angler: lulls the towers near it"), [Asleep]() { return Asleep() == 2; }, 9.0f);
	Wait(0.3f);
	Shot(TEXT("gloom angler lull"), ETDEnemyType::Anglerfish, 800.0f);
	WaitFor(TEXT("Gloom Angler: the towers wake up"), [Asleep]() { return Asleep() == 0; }, 4.0f);
	Clear();

	Spawn(ETDEnemyType::Megalodon);
	Wait(2.0f);
	Do(TEXT("cruising speed"), [Find, Mark]() { *Mark = Find(ETDEnemyType::Megalodon)->GetCurrentSpeed(); });
	Shot(TEXT("megalodon"), ETDEnemyType::Megalodon, 800.0f);
	WaitFor(TEXT("Megalodon: charges"), [Find]() { ATDEnemy* E = Find(ETDEnemyType::Megalodon); return E && E->IsCharging(); }, 9.0f);
	Wait(0.7f);
	Check(TEXT("Megalodon: much faster while charging"), [Find, Mark]() { ATDEnemy* E = Find(ETDEnemyType::Megalodon); return E && E->GetCurrentSpeed() > *Mark * 2.0f; });
	Shot(TEXT("megalodon charging"), ETDEnemyType::Megalodon, 800.0f);
	Clear();

	// the boss waves as they are released
	for (const int32 Number : { 25, 50, 75 })
	{
		Do(TEXT("boss wave"), [G, Number]() { G()->DebugSetWave(Number - 1); G()->ReleaseNextWave(); });
		Wait(2.0f);
		Do(TEXT("boss wave shot"), [WeakPC, Number]()
		{
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST SHOT: wave %d"), Number);
			WeakPC->ConsoleCommand(TEXT("Shot showui"));
		});
		Wait(1.0f);
	}
	Do(TEXT("quit"), [this]()
	{
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST SUMMARY: %d passed, %d failed%s%s"), Passed, Failed, Failures.Num() > 0 ? TEXT(" -> ") : TEXT(""), *FString::Join(Failures, TEXT(", ")));
		FPlatformMisc::RequestExit(false);
	});
}

void FTDUITest::Do(const FString& Name, TFunction<void()> Action)
{
	Steps.Add({ EKind::Do, Name, [Action]() { Action(); return true; }, 0.0f });
}

void FTDUITest::Check(const FString& Name, TFunction<bool()> Condition)
{
	Steps.Add({ EKind::Check, Name, MoveTemp(Condition), 0.0f });
}

void FTDUITest::WaitFor(const FString& Name, TFunction<bool()> Condition, float Timeout)
{
	Steps.Add({ EKind::WaitFor, Name, MoveTemp(Condition), Timeout });
}

void FTDUITest::Wait(float Seconds)
{
	Steps.Add({ EKind::Wait, TEXT("wait"), nullptr, Seconds });
}

void FTDUITest::Report(const FString& Name, bool bPassed, const FString& Extra)
{
	if (bPassed)
	{
		++Passed;
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST PASS: %s"), *Name);
	}
	else
	{
		++Failed;
		Failures.Add(Name);
		UE_LOG(LogAquaticTowerDefense, Error, TEXT("UITEST FAIL: %s %s"), *Name, *Extra);
	}
}

bool FTDUITest::Tick(float RealDeltaTime)
{
	ATDPlayerController* P = PC.Get();
	if (!P)
	{
		return false;
	}

	if (FramesToSkip > 0)
	{
		--FramesToSkip;
		return true;
	}

	if (!Steps.IsValidIndex(Index))
	{
		P->SimClearCursor();
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("UITEST SUMMARY: %d passed, %d failed%s%s"), Passed, Failed,
			Failures.Num() > 0 ? TEXT(" -> ") : TEXT(""), *FString::Join(Failures, TEXT(", ")));
		return false;
	}

	FStep& Step = Steps[Index];
	StepTime += RealDeltaTime;

	switch (Step.Kind)
	{
	case EKind::Do:
		Step.Fn();
		FramesToSkip = 2;	// let the HUD redraw with the new state
		break;
	case EKind::Check:
		Report(Step.Name, Step.Fn());
		break;
	case EKind::WaitFor:
		if (!Step.Fn())
		{
			if (StepTime < Step.Timeout)
			{
				return true;
			}
			Report(Step.Name, false, FString::Printf(TEXT("(timed out after %.0fs)"), Step.Timeout));
		}
		else
		{
			Report(Step.Name, true);
		}
		break;
	case EKind::Wait:
		if (StepTime < Step.Timeout)
		{
			return true;
		}
		break;
	}

	++Index;
	StepTime = 0.0f;
	return true;
}

void FTDUITest::BuildScript()
{
	using EB = ATDHUD::EButton;
	TWeakObjectPtr<ATDPlayerController> WeakPC = PC;
	auto P = [WeakPC]() { return WeakPC.Get(); };
	auto G = [WeakPC]() { return GM(WeakPC.Get()); };
	auto Grid = [WeakPC]() { ATDGameMode* M = GM(WeakPC.Get()); return M ? M->GetGrid() : nullptr; };

	// moves the cursor to a HUD button and clicks it (fails the next check if the button isn't drawn)
	auto Click = [WeakPC](EB Id, int32 Param)
	{
		ATDPlayerController* C = WeakPC.Get();
		FVector2D Center;
		if (C && HUDOf(C) && HUDOf(C)->FindButton(Id, Param, Center))
		{
			C->SimSetCursor(Center);
			C->SimLeftPress();
			C->SimLeftRelease();
		}
		else
		{
			UE_LOG(LogAquaticTowerDefense, Warning, TEXT("UITEST: button %d/%d not on screen"), (int32)Id, Param);
		}
	};
	auto RightClick = [WeakPC](EB Id, int32 Param)
	{
		ATDPlayerController* C = WeakPC.Get();
		FVector2D Center;
		if (C && HUDOf(C) && HUDOf(C)->FindButton(Id, Param, Center))
		{
			C->SimSetCursor(Center);
			C->SimRightClick();
		}
	};
	auto Hover = [WeakPC](EB Id, int32 Param)
	{
		ATDPlayerController* C = WeakPC.Get();
		FVector2D Center;
		if (C && HUDOf(C) && HUDOf(C)->FindButton(Id, Param, Center))
		{
			C->SimSetCursor(Center);
		}
	};
	auto ClickCell = [WeakPC](const FIntPoint& Cell)
	{
		ATDPlayerController* C = WeakPC.Get();
		C->SimSetCursor(CellToScreen(C, Cell));
		C->SimLeftPress();
		C->SimLeftRelease();
	};
	auto TowerAt = [Grid](const FIntPoint& Cell) { return Grid() ? Grid()->GetTowerAt(Cell) : nullptr; };
	auto TowerCount = [Grid]() { return Grid() ? Grid()->GetTowers().Num() : -1; };
	auto ButtonCenter = [WeakPC](EB Id, int32 Param, FVector2D& Out) { return HUDOf(WeakPC.Get()) && HUDOf(WeakPC.Get())->FindButton(Id, Param, Out); };

	// the player's way into a game: setup screen, Start, then the boon offer before wave 1
	auto PassSetup = [this, Click, G](const FString& What)
	{
		Check(What + TEXT(": setup screen opens"), [G]() { return G()->GetMenu() == ETDMenu::Setup; });
		// the script's runs always use save slot 2 (slot 1 may hold the player's run)
		Do(What + TEXT(": pick save slot 2"), [Click]() { Click(EB::SetupSlot, 1); });
		Do(What + TEXT(": click Start"), [Click]() { Click(EB::SetupStart, 0); });
		Do(What + TEXT(": replace the slot's run if asked"), [Click, G]() { if (G()->GetPendingConfirm() == ETDConfirm::OverwriteForNewGame) { Click(EB::ConfirmYes, 0); } });
		Check(What + TEXT(": boon offer before wave 1"), [G]() { return G()->GetMenu() == ETDMenu::Boon && G()->GetBoonOffer().Num() == TD::BoonOfferSize && G()->GetWave() == 0; });
		// (Kraken's Pact would open a second offer, so the script takes another card)
		Do(What + TEXT(": take the first boon"), [Click, G]()
		{
			for (const int32 Boon : G()->GetBoonOffer())
			{
				if (Boon != (int32)ETDBoon::KrakensPact)
				{
					Click(EB::PickBoon, Boon);	// first click selects
					Click(EB::PickBoon, Boon);	// second confirms
					return;
				}
			}
		});
		Check(What + TEXT(": boon taken, game on"), [G]() { return G()->GetMenu() == ETDMenu::None && !G()->HasBoonOffer() && G()->GetRunRules().Boons != 0; });
		Do(What + TEXT(": plain rules again for the scripted checks"), [G]() { TD::SetRun(FTDRunRules()); G()->DebugSetLives(TD::StartLives); });
	};

	// ---------------- main menu and settings ----------------
	Do(TEXT("open main menu"), [G]() { G()->OpenMenu(ETDMenu::Main); });
	Check(TEXT("main menu is open"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click Settings"), [Click]() { Click(EB::MenuSettings, 0); });
	Check(TEXT("settings menu opens"), [G]() { return G()->GetMenu() == ETDMenu::Settings; });

	// drag the effects volume slider from the middle to the end
	Do(TEXT("press effects volume slider"), [WeakPC, ButtonCenter]()
	{
		FVector2D Center;
		if (ButtonCenter(EB::SettingSlider, 3, Center))
		{
			WeakPC->SimSetCursor(Center);	// pressed in the middle (starts the drag)
			WeakPC->SimLeftPress();
		}
	});
	for (int32 i = 1; i <= 6; ++i)
	{
		Do(FString::Printf(TEXT("drag slider %d"), i), [WeakPC, i]()
		{
			FVector2D Cursor;
			if (WeakPC->GetCursorPosition(Cursor))
			{
				WeakPC->SimSetCursor(Cursor + FVector2D(18.0f * i, 0.0f));
			}
		});
	}
	Do(TEXT("release slider"), [WeakPC]() { WeakPC->SimLeftRelease(); });
	Check(TEXT("slider drag raised effects volume"), [G]() { return G()->GetSfxVolume() > 80.0f; });
	Do(TEXT("click effects volume -"), [Click]() { Click(EB::SettingAdjust, 6); });
	Check(TEXT("effects volume - lowers it"), [G]() { return G()->GetSfxVolume() < 100.0f; });
	Do(TEXT("restore effects volume"), [G]() { G()->SetSfxVolume(100.0f); });
	Check(TEXT("no enemy health or reduce motion settings"), [G]() { return G()->GetEnemyHealthPercent() == 100.0f; });
	Do(TEXT("click interface +"), [Click]() { Click(EB::SettingAdjust, 3); });
	Check(TEXT("interface + raises size"), [G]() { return G()->GetUIScalePercent() > 100.0f; });
	Do(TEXT("click interface -"), [Click]() { Click(EB::SettingAdjust, 2); });
	Check(TEXT("interface - restores size"), [G]() { return FMath::IsNearlyEqual(G()->GetUIScalePercent(), 100.0f); });
	// frame rate cap slider and the FPS / VSync toggles
	Do(TEXT("press frame rate slider"), [WeakPC, ButtonCenter]()
	{
		FVector2D Center;
		if (ButtonCenter(EB::SettingSlider, 2, Center))
		{
			WeakPC->SimSetCursor(Center);
			WeakPC->SimLeftPress();
		}
	});
	for (int32 i = 1; i <= 6; ++i)
	{
		Do(FString::Printf(TEXT("drag frame rate slider %d"), i), [WeakPC, i]()
		{
			FVector2D Cursor;
			if (WeakPC->GetCursorPosition(Cursor))
			{
				WeakPC->SimSetCursor(Cursor + FVector2D(20.0f * i, 0.0f));
			}
		});
	}
	Do(TEXT("release frame rate slider"), [WeakPC]() { WeakPC->SimLeftRelease(); });
	Check(TEXT("dragging to the end means unlimited"), [G]() { return G()->GetFrameRateLimit() == 0 && GEngine->GetGameUserSettings()->GetFrameRateLimit() == 0.0f; });
	Do(TEXT("click frame rate -"), [Click]() { Click(EB::SettingAdjust, 4); });
	Check(TEXT("frame rate limit 240 applied to the engine"), [G]() { return G()->GetFrameRateLimit() == 240 && FMath::IsNearlyEqual(GEngine->GetGameUserSettings()->GetFrameRateLimit(), 240.0f); });
	Do(TEXT("click Show FPS"), [Click]() { Click(EB::ToggleShowFps, 0); });
	Check(TEXT("FPS counter on"), [G]() { return G()->IsShowingFps(); });
	Do(TEXT("click Show FPS again"), [Click]() { Click(EB::ToggleShowFps, 0); });
	Check(TEXT("FPS counter off"), [G]() { return !G()->IsShowingFps(); });
	Do(TEXT("click VSync"), [Click]() { Click(EB::ToggleVSync, 0); });
	Check(TEXT("VSync on"), [G]() { return G()->IsVSyncEnabled() && GEngine->GetGameUserSettings()->IsVSyncEnabled(); });
	Check(TEXT("the 240 limit still applies with VSync on"), []() { return FMath::IsNearlyEqual(GEngine->GetMaxFPS(), 240.0f); });
	Do(TEXT("click frame rate - with VSync on"), [Click]() { Click(EB::SettingAdjust, 4); });
	Check(TEXT("the limit can be changed with VSync on"), [G]() { return G()->IsVSyncEnabled() && G()->GetFrameRateLimit() == 165 && FMath::IsNearlyEqual(GEngine->GetMaxFPS(), 165.0f); });
	Do(TEXT("click VSync again"), [Click]() { Click(EB::ToggleVSync, 0); });
	Check(TEXT("VSync off"), [G]() { return !G()->IsVSyncEnabled(); });
	Check(TEXT("VSync off keeps the limit"), []() { return FMath::IsNearlyEqual(GEngine->GetMaxFPS(), 165.0f); });
	Do(TEXT("restore 60 FPS"), [G]() { G()->SetFrameRateStep(TD::DefaultFrameRateStep); });
	Do(TEXT("click Anti-aliasing"), [Click]() { Click(EB::ToggleAA, 0); });
	Check(TEXT("sharp anti-aliasing on"), [G]() { return G()->IsSharpAA(); });
	Do(TEXT("click Anti-aliasing again"), [Click]() { Click(EB::ToggleAA, 0); });
	Check(TEXT("smooth anti-aliasing back"), [G]() { return !G()->IsSharpAA(); });
	Do(TEXT("clear a wave"), [G]() { G()->ShowWaveClearCard(3, 7, 0, 4, 0); });
	Check(TEXT("the wave-clear card shows"), [WeakPC]() { return HUDOf(WeakPC.Get())->IsWaveClearCardVisible(); });

	Do(TEXT("click Controls"), [Click]() { Click(EB::MenuControls, 0); });
	Check(TEXT("controls menu open"), [G]() { return G()->GetMenu() == ETDMenu::Controls; });
	Do(TEXT("click the wave key"), [Click]() { Click(EB::BindKey, 0); });
	Check(TEXT("waiting for a key"), [G]() { return G()->GetRebinding() == 0; });
	Do(TEXT("bind the wave to the storage key"), [G]() { G()->SetKey(ETDBind::Wave, EKeys::I); G()->StopRebinding(); });
	Check(TEXT("keys swapped"), [G]() { return G()->GetKey(ETDBind::Wave) == EKeys::I && G()->GetKey(ETDBind::Storage) == EKeys::SpaceBar; });
	Do(TEXT("click Reset to defaults"), [Click]() { Click(EB::ResetKeys, 0); });
	Check(TEXT("default keys back"), [G]() { return G()->GetKey(ETDBind::Wave) == EKeys::SpaceBar && G()->GetKey(ETDBind::Storage) == EKeys::I; });
	Do(TEXT("bind the Archerfish to the Alt key"), [G]() { G()->SetKey(TDBind::TowerBind(ETDTowerType::Archerfish), EKeys::LeftAlt); });
	Check(TEXT("Archerfish and info keys swapped"), [G]() { return G()->GetKey(TDBind::TowerBind(ETDTowerType::Archerfish)) == EKeys::LeftAlt && G()->GetKey(ETDBind::Info) == EKeys::Two; });
	Do(TEXT("reset keys again"), [Click]() { Click(EB::ResetKeys, 0); });
	Check(TEXT("tower and info keys back"), [G]() { return G()->GetKey(TDBind::TowerBind(ETDTowerType::Archerfish)) == EKeys::Two && G()->GetKey(ETDBind::Info) == EKeys::LeftAlt; });
	Do(TEXT("click Back in controls"), [Click]() { Click(EB::ControlsBack, 0); });
	Check(TEXT("back to settings"), [G]() { return G()->GetMenu() == ETDMenu::Settings; });

	Do(TEXT("click Back"), [Click]() { Click(EB::SettingsBack, 0); });
	Check(TEXT("back returns to the main menu"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click Tower mastery"), [Click]() { Click(EB::MenuMastery, 0); });
	Check(TEXT("mastery page opens"), [G]() { return G()->GetMenu() == ETDMenu::Mastery; });
	Do(TEXT("mastery: click Back"), [Click]() { Click(EB::MasteryBack, 0); });
	Check(TEXT("mastery Back returns to the main menu"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click Continue"), [Click]() { Click(EB::MenuLoad, 0); });
	Check(TEXT("Continue opens the slot picker (when there is a save)"), [G]() { return !G()->HasAnySave() || G()->GetMenu() == ETDMenu::Slots; });
	Do(TEXT("slot picker: click Back"), [Click, G]() { if (G()->GetMenu() == ETDMenu::Slots) { Click(EB::SlotBack, 0); } });
	Check(TEXT("slot picker Back returns to the main menu"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click New game"), [Click]() { Click(EB::MenuNewGame, 0); });
	Check(TEXT("new game opens the setup screen"), [G]() { return G()->GetMenu() == ETDMenu::Setup; });
	Do(TEXT("setup: hover the dock slot under the menu"), [Hover]() { Hover(EB::Slot, 5); });
	Check(TEXT("setup: the covered dock shows no tooltip"), [WeakPC]() { return !HUDOf(WeakPC.Get())->GetLastTipTitle().Contains(TEXT("Mantis")); });
	Check(TEXT("setup: the covered dock slot doesn't light up"), [WeakPC]() { return !HUDOf(WeakPC.Get())->IsButtonHovered(EB::Slot, 5); });
	Do(TEXT("setup: hover Back"), [Hover]() { Hover(EB::SetupBack, 0); });
	Check(TEXT("setup: Back lights up"), [WeakPC]() { return HUDOf(WeakPC.Get())->IsButtonHovered(EB::SetupBack, 0); });
	Check(TEXT("setup: Back shows no tooltip"), [WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle().IsEmpty(); });
	Do(TEXT("setup: hover Start"), [Hover]() { Hover(EB::SetupStart, 0); });
	Check(TEXT("setup: Start shows no tooltip"), [WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle().IsEmpty(); });
	Do(TEXT("setup: click Back"), [Click]() { Click(EB::SetupBack, 0); });
	Check(TEXT("setup Back returns to the main menu"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click New game again"), [Click]() { Click(EB::MenuNewGame, 0); });
	Do(TEXT("setup: pick the third map"), [Click]() { Click(EB::SetupMap, 2); });
	Check(TEXT("setup: map picked"), [G]() { return G()->GetSetup().Map == 2; });
	Do(TEXT("setup: Glass Reef on"), [Click]() { Click(EB::SetupMutator, (int32)ETDMutator::GlassReef); });
	Check(TEXT("setup: Glass Reef adds 100% score"), [G]() { return FMath::IsNearlyEqual(G()->GetSetupMultiplier(), TD::ScoreMultiplier(G()->GetSetup().Tier, 0) + 1.0f); });
	Do(TEXT("setup: Glass Reef off"), [Click]() { Click(EB::SetupMutator, (int32)ETDMutator::GlassReef); });
	Do(TEXT("setup: Murky Water and Lean Reef on"), [Click]() { Click(EB::SetupMutator, (int32)ETDMutator::MurkyWater); Click(EB::SetupMutator, (int32)ETDMutator::LeanReef); });
	Check(TEXT("setup: the new toggles add 25% and 30%"), [G]() { return FMath::IsNearlyEqual(G()->GetSetupMultiplier(), TD::ScoreMultiplier(G()->GetSetup().Tier, 0) + 0.55f); });
	Do(TEXT("setup: Murky Water and Lean Reef off"), [Click]() { Click(EB::SetupMutator, (int32)ETDMutator::MurkyWater); Click(EB::SetupMutator, (int32)ETDMutator::LeanReef); });
	Do(TEXT("setup: pick Random (the test's forced map)"), [Click]() { Click(EB::SetupMap, -1); });
	Check(TEXT("setup: Random plays at normal rules"), [G]() { return G()->GetSetup().Map == -1 && G()->GetSetup().Tier == 0 && G()->GetSetup().Mutators == 0; });
	PassSetup(TEXT("new game"));
	Check(TEXT("new game plays the forced map"), []() { return TD::GetMap() == 0; });

	// ---------------- dock, click placing and placement rules ----------------
	Do(TEXT("add test pearls"), [G]() { G()->DebugAddPearls(2000); });
	Do(TEXT("hover dock slot 5"), [Hover]() { Hover(EB::Slot, 5); });
	Check(TEXT("dock slot lights up with no menu open"), [WeakPC]() { return HUDOf(WeakPC.Get())->IsButtonHovered(EB::Slot, 5); });
	Check(TEXT("dock tooltip shows Mantis Shrimp"), [WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle().Contains(TEXT("Mantis")); });
	Do(TEXT("hover the first next-wave group"), [Hover]() { Hover(EB::PreviewEntry, 0); });
	Check(TEXT("next-wave tooltip names the creature and count"), [WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle().Contains(TEXT("  x")); });
	Do(TEXT("click dock slot 1 (Coral Wall)"), [Click]() { Click(EB::Slot, 0); });
	Check(TEXT("wall selected"), [P]() { return P()->GetSelectedType() == ETDTowerType::Wall; });

	// dragging no longer builds a line: holding the button and moving places only the first wall
	Do(TEXT("press on (6,2)"), [WeakPC]() { WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(6, 2))); WeakPC->SimLeftPress(); });
	Do(TEXT("move to (6,3) with the button held"), [WeakPC]() { WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(6, 3))); });
	Do(TEXT("release"), [WeakPC]() { WeakPC->SimLeftRelease(); });
	Check(TEXT("a drag places one wall only"), [TowerAt]() { return TowerAt(FIntPoint(6, 2)) && !TowerAt(FIntPoint(6, 3)); });
	for (int32 Row = 3; Row <= 7; ++Row)
	{
		Do(FString::Printf(TEXT("click (6,%d)"), Row), [WeakPC, Row]()
		{
			WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(6, Row)));
			WeakPC->SimLeftPress();
			WeakPC->SimLeftRelease();
		});
	}
	Check(TEXT("clicks placed a line of 6 walls"), [TowerAt]()
	{
		for (int32 Row = 2; Row <= 7; ++Row)
		{
			if (!TowerAt(FIntPoint(6, Row)))
			{
				return false;
			}
		}
		return true;
	});

	Do(TEXT("place a wall diagonal to the line"), [G]() { G()->TryPlaceTower(FIntPoint(7, 8), ETDTowerType::Wall, true); });
	Check(TEXT("diagonal walls link to each other"), [TowerAt]()
	{
		return TowerAt(FIntPoint(7, 8)) && TowerAt(FIntPoint(6, 7))->GetWallLinks() == (8 | 16) && TowerAt(FIntPoint(7, 8))->GetWallLinks() == 128;
	});
	Do(TEXT("remove the diagonal wall"), [Grid, TowerAt]() { Grid()->RemoveTower(TowerAt(FIntPoint(7, 8))); });
	Check(TEXT("removing a wall unlinks its diagonal neighbor"), [TowerAt]() { return !TowerAt(FIntPoint(7, 8)) && TowerAt(FIntPoint(6, 7))->GetWallLinks() == 8; });

	Do(TEXT("wall off column 9 except row 6"), [G]()
	{
		for (int32 Row = 0; Row < TD::Rows; ++Row)
		{
			if (Row != 6)
			{
				G()->TryPlaceTower(FIntPoint(9, Row), ETDTowerType::Wall, true);
			}
		}
	});
	Do(TEXT("click the last gap"), [ClickCell]() { ClickCell(FIntPoint(9, 6)); });
	Check(TEXT("blocking placement is rejected"), [TowerAt, Grid]() { return !TowerAt(FIntPoint(9, 6)) && Grid()->GetRouteLength() > 0; });
	Check(TEXT("hover preview reports the block"), [Grid]() { return Grid()->GetPreviewResult() == ETDPlaceResult::BlocksPath; });
	Do(TEXT("right click cancels"), [WeakPC]() { WeakPC->SimRightClick(); });
	Check(TEXT("selection cleared"), [P]() { return !P()->HasSelectedType(); });
	Check(TEXT("range indicator hidden with nothing selected"), [Grid]() { return Grid()->GetVisibleRangeCount() == 0 && Grid()->GetTintedTileCount() == 0; });

	// ---------------- tower panel: tabs, skills ----------------
	Do(TEXT("click dock slot 2 (Archerfish)"), [Click]() { Click(EB::Slot, 1); });
	Do(TEXT("hover (11,4) with the archerfish"), [WeakPC]() { WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(11, 4))); });
	Check(TEXT("placement ghost shows its range"), [Grid]()
	{
		return Grid()->GetVisibleRangeCount() == 1 && FMath::IsNearlyEqual(Grid()->GetFirstRangeTiles(), TD::TowerRange(ETDTowerType::Archerfish, 1), 0.05f)
			&& Grid()->GetTintedTileCount() > 0;
	});
	auto FacesEntrance = [](const ATDTower* T, const FIntPoint& Cell)
	{
		const float Yaw = (TD::CellToWorld(TD::NearestSpawnCell(Cell)) - TD::CellToWorld(Cell)).Rotation().Yaw;
		return T && FMath::Abs(FMath::FindDeltaAngleDegrees(T->GetFacingYaw(), Yaw)) < 1.0f;
	};
	Check(TEXT("placement ghost faces the entrance"), [Grid, FacesEntrance]() { return FacesEntrance(Grid()->GetGhost(), FIntPoint(11, 4)); });
	Do(TEXT("place archerfish at (11,4)"), [ClickCell]() { ClickCell(FIntPoint(11, 4)); });
	Check(TEXT("archerfish placed"), [TowerAt]() { return TowerAt(FIntPoint(11, 4)) && TowerAt(FIntPoint(11, 4))->GetTowerType() == ETDTowerType::Archerfish; });

	Check(TEXT("placed archerfish faces the entrance"), [TowerAt, FacesEntrance]() { return FacesEntrance(TowerAt(FIntPoint(11, 4)), FIntPoint(11, 4)); });

	// ---------------- building a tower straight onto a wall ----------------
	static int32 RouteBeforeWallBuild = 0;
	static int32 PearlsBeforeWallBuild = 0;
	static int32 WallBuildCost = 0;
	Do(TEXT("hover the wall at (6,5) with the archerfish"), [WeakPC]() { WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(6, 5))); });
	Check(TEXT("preview offers building onto the wall"), [Grid]()
	{
		return Grid()->IsPreviewOnWall() && Grid()->GetPreviewResult() == ETDPlaceResult::Ok && Grid()->GetPreviewDelta() == 0;
	});
	Do(TEXT("click the wall at (6,5)"), [G, Grid, ClickCell]()
	{
		RouteBeforeWallBuild = Grid()->GetRouteLength();
		PearlsBeforeWallBuild = G()->GetPearls();
		WallBuildCost = G()->GetBuildOnWallCost(FIntPoint(6, 5), ETDTowerType::Archerfish);
		ClickCell(FIntPoint(6, 5));
	});
	Check(TEXT("archerfish replaced the wall, path unchanged"), [G, Grid, TowerAt]()
	{
		const ATDTower* T = TowerAt(FIntPoint(6, 5));
		return T && T->GetTowerType() == ETDTowerType::Archerfish && Grid()->GetRouteLength() == RouteBeforeWallBuild
			&& WallBuildCost >= 0 && G()->GetPearls() == PearlsBeforeWallBuild - WallBuildCost;
	});
	Check(TEXT("walls next to it unlink from the new tower"), [TowerAt]()
	{
		return TowerAt(FIntPoint(6, 4)) && !(TowerAt(FIntPoint(6, 4))->GetWallLinks() & 4) && TowerAt(FIntPoint(6, 6)) && !(TowerAt(FIntPoint(6, 6))->GetWallLinks() & 8);
	});
	Do(TEXT("hover a plain wall with the Coral Wall picked"), [Click, WeakPC]() { Click(EB::Slot, 0); WeakPC->SimSetCursor(CellToScreen(WeakPC.Get(), FIntPoint(6, 3))); });
	Check(TEXT("a wall can't be built onto a wall"), [Grid]() { return !Grid()->IsPreviewOnWall() && Grid()->GetPreviewResult() == ETDPlaceResult::Occupied; });
	Do(TEXT("pick the archerfish again"), [Click]() { Click(EB::Slot, 1); });
	Do(TEXT("click the archerfish"), [ClickCell]() { ClickCell(FIntPoint(11, 4)); });
	Check(TEXT("archerfish selected"), [P, TowerAt]() { return P()->GetSelectedTower() == TowerAt(FIntPoint(11, 4)); });
	Do(TEXT("move the cursor off the board"), [WeakPC]() { WeakPC->SimSetCursor(FVector2D(5.0f, 400.0f)); });
	Check(TEXT("selected tower shows its live range"), [Grid, TowerAt]()
	{
		return Grid()->GetVisibleRangeCount() == 1 && FMath::IsNearlyEqual(Grid()->GetFirstRangeTiles(), TowerAt(FIntPoint(11, 4))->GetRange(), 0.05f)
			&& Grid()->GetTintedTileCount() > 0;
	});
	Do(TEXT("click Items tab"), [Click]() { Click(EB::Tab, 1); });
	Check(TEXT("items tab shown"), [P]() { return P()->GetPanelTab() == 1; });
	Do(TEXT("click Skills tab"), [Click]() { Click(EB::Tab, 2); });
	Check(TEXT("skills tab shown"), [P]() { return P()->GetPanelTab() == 2; });
	Do(TEXT("click Learn on skill 1"), [Click]() { Click(EB::LearnSkill, 0); });
	Check(TEXT("skill rank 1 learned"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetSkillRank(0) == 1; });
	Check(TEXT("learn spent the skill point"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetSkillPoints() == 0; });

	// ---------------- specialisation: locked before level 15, two clicks to pick ----------------
	Check(TEXT("form buttons shown but locked at level 1"), [ButtonCenter, TowerAt]()
	{
		FVector2D C;
		return ButtonCenter(EB::ChooseForm, 1, C) && ButtonCenter(EB::ChooseForm, 2, C) && !TowerAt(FIntPoint(11, 4))->CanChooseForm();
	});
	Do(TEXT("level the archerfish to 15"), [TowerAt]()
	{
		ATDTower* T = TowerAt(FIntPoint(11, 4));
		for (int32 Guard = 0; Guard < 200 && T->GetLevel() < TD::FormLevel; ++Guard)
		{
			T->AddXp(1.0e6f);
		}
	});
	Check(TEXT("archerfish can pick a form"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetLevel() >= TD::FormLevel && TowerAt(FIntPoint(11, 4))->CanChooseForm(); });
	Do(TEXT("click Twin Archers once"), [Click]() { Click(EB::ChooseForm, 1); });
	Check(TEXT("first click only arms the form"), [P, TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetForm() == 0 && P()->GetArmedForm() == 1; });
	Do(TEXT("click Twin Archers again"), [Click]() { Click(EB::ChooseForm, 1); });
	Check(TEXT("archerfish became the Twin Archers"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetForm() == 1 && !TowerAt(FIntPoint(11, 4))->CanChooseForm(); });
	Check(TEXT("the new form still faces the entrance"), [TowerAt, FacesEntrance]() { return FacesEntrance(TowerAt(FIntPoint(11, 4)), FIntPoint(11, 4)); });
	Do(TEXT("click Stats tab"), [Click]() { Click(EB::Tab, 0); });
	Check(TEXT("stats tab shown"), [P]() { return P()->GetPanelTab() == 0; });
	Do(TEXT("add a jellyfish, deselect, hold Alt"), [G, WeakPC]()
	{
		G()->TryPlaceTower(FIntPoint(13, 9), ETDTowerType::Jelly, true);
		WeakPC->ClearSelection();
		WeakPC->ATDHoldAlt(1);
	});
	Check(TEXT("holding Alt draws every tower's range"), [Grid]()
	{
		int32 Ranged = 0;
		for (const ATDTower* T : Grid()->GetTowers())
		{
			Ranged += (T && T->GetRange() > 0.0f) ? 1 : 0;
		}
		return Ranged >= 2 && Grid()->GetVisibleRangeCount() == Ranged;
	});
	Do(TEXT("let go of Alt, reselect the archerfish"), [P, ClickCell]() { P()->ATDHoldAlt(0); ClickCell(FIntPoint(11, 4)); });

	// ---------------- advanced form: at the top level, two clicks to pick ----------------
	Do(TEXT("level the archerfish to 30"), [TowerAt]()
	{
		ATDTower* T = TowerAt(FIntPoint(11, 4));
		for (int32 Guard = 0; Guard < 200 && T->GetLevel() < TD::AdvancedFormLevel; ++Guard)
		{
			T->AddXp(1.0e6f);
		}
	});
	Check(TEXT("archerfish can pick an advanced form"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->CanChooseAdvancedForm(); });
	Do(TEXT("click Skills tab for the advanced form"), [Click]() { Click(EB::Tab, 2); });
	Do(TEXT("click Archer School once"), [Click]() { Click(EB::ChooseForm, TD::AdvancedFormParam + 1); });
	Check(TEXT("first click only arms the advanced form"), [P, TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetAdvancedForm() == 0 && P()->GetArmedForm() == TD::AdvancedFormParam + 1; });
	Do(TEXT("click Archer School again"), [Click]() { Click(EB::ChooseForm, TD::AdvancedFormParam + 1); });
	Check(TEXT("archerfish became the Archer School"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetAdvancedForm() == 1 && !TowerAt(FIntPoint(11, 4))->CanChooseAdvancedForm(); });
	Do(TEXT("back to the Stats tab"), [Click]() { Click(EB::Tab, 0); });

	// ---------------- hotkeys on aura towers (they have skills and items like the attackers) ----------------
	Do(TEXT("place a Humpback and an Acid Vent"), [G]()
	{
		G()->TryPlaceTower(FIntPoint(14, 12), ETDTowerType::Humpback, true);
		G()->TryPlaceTower(FIntPoint(15, 12), ETDTowerType::AcidVent, true);
	});
	for (const ETDTowerType AuraType : { ETDTowerType::Humpback, ETDTowerType::AcidVent })
	{
		const FIntPoint AuraCell(AuraType == ETDTowerType::Humpback ? 14 : 15, 12);
		const FString AuraName = TD::Tower(AuraType).Name;
		Do(FString::Printf(TEXT("click the %s"), *AuraName), [ClickCell, AuraCell]() { ClickCell(AuraCell); });
		Check(FString::Printf(TEXT("%s selected"), *AuraName), [P, TowerAt, AuraCell, AuraType]()
		{
			return TowerAt(AuraCell) && TowerAt(AuraCell)->GetTowerType() == AuraType && P()->GetSelectedTower() == TowerAt(AuraCell);
		});
		Do(FString::Printf(TEXT("press the Skills key on the %s"), *AuraName), [P]() { P()->SetPanelTab(0); P()->ToggleSkillsTab(); });
		Check(FString::Printf(TEXT("Skills key opens the %s skills tab"), *AuraName), [P]() { return P()->GetPanelTab() == 2; });
		Do(FString::Printf(TEXT("click Learn on %s skill 1"), *AuraName), [Click]() { Click(EB::LearnSkill, 0); });
		Check(FString::Printf(TEXT("%s skill learned"), *AuraName), [TowerAt, AuraCell]() { return TowerAt(AuraCell)->GetSkillRank(0) == 1; });
		Do(FString::Printf(TEXT("press the Storage key on the %s"), *AuraName), [P]() { if (P()->IsStorageOpen()) { P()->ToggleStorage(); } P()->ToggleStorage(); });
		Check(FString::Printf(TEXT("Storage key opens storage with the %s selected"), *AuraName), [P]() { return P()->IsStorageOpen(); });
		Do(TEXT("close storage, press the Skills key again"), [P]() { P()->ToggleStorage(); P()->ToggleSkillsTab(); });
		Check(FString::Printf(TEXT("Skills key toggles the %s back to stats"), *AuraName), [P]() { return P()->GetPanelTab() == 0; });
		Do(FString::Printf(TEXT("press the Sell key on the %s"), *AuraName), [P]() { P()->SellSelected(); });
		Check(FString::Printf(TEXT("Sell key asks to confirm selling the %s"), *AuraName), [P, TowerAt, AuraCell]()
		{
			return TowerAt(AuraCell) && P()->IsSellConfirmOpen() && P()->GetPendingSell() == TowerAt(AuraCell);
		});
		Check(TEXT("the Sell button itself asks to confirm (no popup)"), [P, ButtonCenter]() { FVector2D C; return ButtonCenter(EB::Sell, 0, C) && P()->IsSellConfirmOpen(); });
		Do(TEXT("press Esc"), [WeakPC]() { WeakPC->SimMenuKey(); });
		Check(FString::Printf(TEXT("Esc cancels: the %s is kept"), *AuraName), [P, TowerAt, AuraCell]() { return TowerAt(AuraCell) && !P()->IsSellConfirmOpen() && P()->GetSelectedTower() == TowerAt(AuraCell); });
		Do(FString::Printf(TEXT("press the Sell key twice on the %s"), *AuraName), [P]() { P()->SellSelected(); P()->SellSelected(); });
		Check(FString::Printf(TEXT("Sell key sold the %s"), *AuraName), [P, TowerAt, AuraCell]() { return !TowerAt(AuraCell) && !P()->GetSelectedTower() && !P()->IsSellConfirmOpen(); });
	}
	Do(TEXT("click a Coral Wall, press the Skills key"), [ClickCell, P]() { ClickCell(FIntPoint(6, 3)); P()->ToggleSkillsTab(); });
	Check(TEXT("Skills key does nothing on a Coral Wall"), [P, TowerAt]() { return P()->GetSelectedTower() == TowerAt(FIntPoint(6, 3)) && P()->GetPanelTab() == 0; });
	Do(TEXT("reselect the archerfish"), [ClickCell]() { ClickCell(FIntPoint(11, 4)); });

	// ---------------- storage: toggle, equip, unequip, tooltip, salvage, sort ----------------
	Do(TEXT("click Storage button"), [Click]() { Click(EB::StorageToggle, 0); });
	Check(TEXT("storage open"), [P]() { return P()->IsStorageOpen(); });
	Do(TEXT("add items"), [G]()
	{
		G()->AddToStorage(G()->CreateItem(ETDRarity::Common));
		G()->AddToStorage(G()->CreateItem(ETDRarity::Legendary));
		G()->AddToStorage(G()->CreateItem(ETDRarity::Rare));
	});
	Do(TEXT("click storage item 1"), [Click]() { Click(EB::StorageItem, 0); });
	Check(TEXT("item picked"), [P]() { return P()->GetWorkbenchIndex() == 0; });
	Do(TEXT("equip the picked item"), [P]() { P()->EquipWorkbenchItem(); });
	Check(TEXT("item equipped from storage"), [G, TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetEquippedCount() == 1 && G()->GetStorage().Num() == 2; });
	Do(TEXT("click the equipped item"), [Click, TowerAt]()
	{
		for (int32 Slot = 0; Slot < (int32)ETDItemSlot::Count; ++Slot)
		{
			if (TowerAt(FIntPoint(11, 4))->GetEquipped((ETDItemSlot)Slot).IsValid())
			{
				Click(EB::EquippedItem, Slot);
			}
		}
	});
	Check(TEXT("item unequipped to storage"), [G, TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetEquippedCount() == 0 && G()->GetStorage().Num() == 3; });
	Do(TEXT("hover storage item 1"), [Hover]() { Hover(EB::StorageItem, 0); });
	Check(TEXT("item tooltip shows its name"), [G, WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle() == G()->GetStorage()[0].Name; });
	Do(TEXT("click Sort"), [Click]() { Click(EB::Sort, 0); });
	Check(TEXT("sorted by rarity"), [G]()
	{
		const TArray<FTDItem>& S = G()->GetStorage();
		for (int32 i = 1; i < S.Num(); ++i)
		{
			if (S[i].Rarity > S[i - 1].Rarity)
			{
				return false;
			}
		}
		return S.Num() == 3 && S[0].Rarity == ETDRarity::Legendary;
	});
	Do(TEXT("right click storage item 3"), [RightClick]() { RightClick(EB::StorageItem, 2); });
	Check(TEXT("salvaged"), [G]() { return G()->GetStorage().Num() == 2; });

	// ---------------- item workbench ----------------
	Do(TEXT("deselect and pick an item"), [P, G]() { P()->ClearSelection(); G()->DebugAddPearls(500); });
	Do(TEXT("wait out the double-click window"), []() {});
	Wait(0.5f);
	Do(TEXT("click storage item 1 to pick it"), [Click]() { Click(EB::StorageItem, 0); });
	Check(TEXT("item picked for the workbench"), [P]() { return P()->GetWorkbenchIndex() == 0; });
	TSharedRef<int32> LevelBefore = MakeShared<int32>(0);
	Do(TEXT("click Upgrade"), [Click, G, LevelBefore]() { *LevelBefore = G()->GetStorage()[0].Level; Click(EB::ItemUpgrade, 0); });
	Check(TEXT("item upgraded"), [G, LevelBefore]() { return G()->GetStorage()[0].Level == FMath::Min(TD::MaxItemLevel, *LevelBefore + TD::ItemUpgradeLevels); });
	Do(TEXT("click Reroll"), [Click]() { Click(EB::ItemReroll, 0); });
	Check(TEXT("item rerolled and still stored"), [G, P]() { return G()->GetStorage().Num() == 2 && P()->GetWorkbenchIndex() == 0; });

	// ---------------- item lock: Salvage refuses it, Sort leaves it in place ----------------
	static int32 LockedId = 0;
	Do(TEXT("click Lock"), [Click, G]() { LockedId = G()->GetStorage()[0].Id; Click(EB::ItemLock, 0); });
	Check(TEXT("item locked"), [G]() { return G()->GetStorage()[0].bLocked; });
	Do(TEXT("salvage the locked item"), [G]() { G()->SalvageItem(0); });
	Check(TEXT("locked item can't be salvaged"), [G]() { return G()->GetStorage().Num() == 2 && G()->GetStorage()[0].Id == LockedId; });
	Do(TEXT("add a Legendary and sort"), [G]() { G()->AddToStorage(G()->CreateItem(ETDRarity::Legendary)); G()->SortStorage(); });
	Check(TEXT("sort keeps the locked item in its place"), [G]() { return G()->GetStorage()[0].Id == LockedId && G()->GetStorage()[1].Rarity == ETDRarity::Legendary; });
	Do(TEXT("salvage the Legendary, click Unlock"), [G, Click]() { G()->SalvageItem(1); Click(EB::ItemLock, 0); });
	Check(TEXT("item unlocked"), [G]() { return G()->GetStorage().Num() == 2 && G()->GetStorage()[0].Id == LockedId && !G()->GetStorage()[0].bLocked; });
	Do(TEXT("reselect the tower"), [P, TowerAt]() { P()->SelectPlacedTower(TowerAt(FIntPoint(11, 4))); });
	Check(TEXT("archerfish targets First"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetTargeting() == ETDTargeting::First; });
	Do(TEXT("click the targeting arrow"), [Click]() { Click(EB::TargetCycle, 1); });
	Check(TEXT("targeting Last"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetTargeting() == ETDTargeting::Last; });
	Do(TEXT("click the other arrow twice"), [Click]() { Click(EB::TargetCycle, -1); Click(EB::TargetCycle, -1); });
	Check(TEXT("targeting wraps round to Closest"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetTargeting() == ETDTargeting::Closest; });
	Do(TEXT("targeting key"), [P]() { P()->CycleTargeting(1); });
	Check(TEXT("the key steps on to First"), [TowerAt]() { return TowerAt(FIntPoint(11, 4))->GetTargeting() == ETDTargeting::First; });

	// ---------------- sell refused with full storage ----------------
	Do(TEXT("pick an item"), [Click]() { Click(EB::StorageItem, 0); });
	Do(TEXT("equip it"), [P]() { P()->EquipWorkbenchItem(); });
	Do(TEXT("fill storage"), [G]() { while (G()->GetStorageFree() > 0) { G()->AddToStorage(G()->CreateItem(ETDRarity::Common)); } });
	Do(TEXT("click Sell"), [Click]() { Click(EB::Sell, 0); });
	Check(TEXT("sell refused while storage is full"), [TowerAt]() { return TowerAt(FIntPoint(11, 4)) != nullptr; });

	// ---------------- floor drop with full storage ----------------
	static TWeakObjectPtr<ATDPickup> Drop;
	Do(TEXT("drop an item on the floor"), [G, WeakPC]() { Drop = ATDPickup::Spawn(WeakPC->GetWorld(), TD::CellToWorld(FIntPoint(13, 7)), G()->CreateItem(ETDRarity::Epic)); });
	Wait(1.5f);
	Check(TEXT("drop waits while storage is full"), []() { return Drop.IsValid(); });
	Do(TEXT("click the drop"), [ClickCell]() { ClickCell(FIntPoint(13, 7)); });
	Check(TEXT("clicking a drop with full storage keeps it"), []() { return Drop.IsValid(); });
	Do(TEXT("right click to salvage one"), [RightClick]() { RightClick(EB::StorageItem, 39); });
	WaitFor(TEXT("drop collected once there is room"), []() { return !Drop.IsValid(); }, 3.0f);
	Do(TEXT("salvage another"), [RightClick]() { RightClick(EB::StorageItem, 39); });
	Do(TEXT("click Sell again"), [Click]() { Click(EB::Sell, 0); });
	Check(TEXT("sell asks to confirm"), [P, TowerAt]() { return TowerAt(FIntPoint(11, 4)) != nullptr && P()->IsSellConfirmOpen(); });
	Do(TEXT("click the armed Sell button"), [Click]() { Click(EB::Sell, 0); });
	Check(TEXT("sell works with room for the item"), [TowerAt]() { return TowerAt(FIntPoint(11, 4)) == nullptr; });
	Do(TEXT("close storage"), [WeakPC]() { WeakPC->SimStorageKey(); });
	Check(TEXT("storage closed with I"), [P]() { return !P()->IsStorageOpen(); });

	// ---------------- pause menu ----------------
	static int32 SavedTowers = 0;
	Do(TEXT("press Esc"), [WeakPC]() { WeakPC->ClearSelection(); WeakPC->SimMenuKey(); });
	Check(TEXT("pause menu opens"), [G]() { return G()->GetMenu() == ETDMenu::Pause; });
	Do(TEXT("click Save game"), [Click, TowerCount]() { SavedTowers = TowerCount(); Click(EB::MenuSave, 0); });
	Check(TEXT("save exists"), [G]() { return G()->HasSaveGame(); });
	Do(TEXT("click Settings"), [Click]() { Click(EB::MenuSettings, 0); });
	Check(TEXT("settings from pause"), [G]() { return G()->GetMenu() == ETDMenu::Settings; });
	Do(TEXT("click Back"), [Click]() { Click(EB::SettingsBack, 0); });
	Check(TEXT("back to pause"), [G]() { return G()->GetMenu() == ETDMenu::Pause; });
	Do(TEXT("click Resume"), [Click]() { Click(EB::MenuResume, 0); });
	Check(TEXT("resumed"), [G, WeakPC]() { return G()->GetMenu() == ETDMenu::None && !WeakPC->IsPaused(); });
	Do(TEXT("change the board"), [G]() { G()->TryPlaceTower(FIntPoint(12, 10), ETDTowerType::Wall, true); });
	Do(TEXT("press Esc"), [WeakPC]() { WeakPC->SimMenuKey(); });
	Do(TEXT("click Load"), [Click]() { Click(EB::MenuLoad, 0); });
	Check(TEXT("Load opens the slot picker"), [G]() { return G()->GetMenu() == ETDMenu::Slots; });
	Do(TEXT("click Load on the run's slot"), [Click, G]() { Click(EB::SlotLoad, G()->GetCurrentSlot()); });
	Check(TEXT("load restored the saved board"), [G, TowerCount]() { return G()->GetMenu() == ETDMenu::None && TowerCount() == SavedTowers; });
	Do(TEXT("press Esc"), [WeakPC]() { WeakPC->SimMenuKey(); });
	Do(TEXT("click Restart"), [Click]() { Click(EB::Restart, 0); });
	PassSetup(TEXT("restart"));
	Check(TEXT("restart clears the board"), [G, TowerCount]() { return TowerCount() == 0 && G()->GetPearls() == TD::StartPearls && G()->GetMenu() == ETDMenu::None; });
	Do(TEXT("press Esc"), [WeakPC]() { WeakPC->SimMenuKey(); });
	Do(TEXT("click Main menu"), [Click]() { Click(EB::MenuMainMenu, 0); });
	Check(TEXT("main menu from pause"), [G]() { return G()->GetMenu() == ETDMenu::Main; });
	Do(TEXT("click New game"), [Click]() { Click(EB::MenuNewGame, 0); });
	PassSetup(TEXT("new game from the main menu"));

	// ---------------- waves, creatures, preview ----------------
	Do(TEXT("hover wave preview"), [Hover]() { Hover(EB::PreviewEntry, 0); });
	Check(TEXT("wave preview tooltip"), [WeakPC]() { return HUDOf(WeakPC.Get())->GetLastTipTitle().Contains(TEXT("Crab")); });
	Do(TEXT("click Speed twice"), [Click]() { Click(EB::Speed, 0); });
	Do(TEXT("click Speed"), [Click]() { Click(EB::Speed, 0); });
	Check(TEXT("speed 3x"), [G]() { return G()->GetGameSpeed() == 3; });
	Do(TEXT("click Release wave"), [Click]() { Click(EB::Wave, 0); });
	Check(TEXT("wave started"), [G]() { return G()->IsWaveActive(); });
	// a killed creature leaves the game at once and only its remnant plays the death animation
	static TWeakObjectPtr<ATDEnemy> Dying;
	static bool bLeftAtOnce;
	WaitFor(TEXT("a creature to kill"), [G]() { return G()->GetEnemies().Num() > 0; }, 10.0f);
	Do(TEXT("kill a creature"), [G]()
	{
		ATDEnemy* Victim = G()->GetEnemies()[0];
		Dying = Victim;
		Victim->DealDamage(Victim->GetMaxHealth() * 10.0f + Victim->GetMaxShield() * 10.0f, nullptr);
		// looked at right here: at 3x speed one slow frame can already outlast the death animation
		bLeftAtOnce = Victim->IsDying() && !Victim->IsAlive() && !G()->GetEnemies().Contains(Victim);
	});
	Check(TEXT("the dying creature is out of the creature list (no targeting, no blocking the wave) and plays its death"), []() { return bLeftAtOnce; });
	WaitFor(TEXT("the remnant goes after its animation"), []() { return !Dying.IsValid(); }, 3.0f);
	WaitFor(TEXT("hover a creature"), [WeakPC, G]()
	{
		for (ATDEnemy* Enemy : G()->GetEnemies())
		{
			FVector2D Screen;
			if (Enemy && Enemy->IsAlive() && WeakPC->ProjectWorldLocationToScreen(Enemy->GetAimLocation(), Screen))
			{
				WeakPC->SimSetCursor(Screen);
				return WeakPC->GetHoveredEnemy() == Enemy;
			}
		}
		return false;
	}, 15.0f);
	Do(TEXT("click the creature"), [WeakPC]() { WeakPC->SimLeftPress(); WeakPC->SimLeftRelease(); });
	Check(TEXT("creature selected for details"), [P]() { return P()->GetSelectedEnemy() != nullptr; });

	// ---------------- game over buttons ----------------
	Do(TEXT("one life left"), [G]() { G()->DebugSetLives(1); });
	WaitFor(TEXT("game over when a creature leaks"), [G]() { return G()->IsGameOver(); }, 60.0f);
	Do(TEXT("click Load last save"), [Click]() { Click(EB::MenuLoad, 1); });
	Check(TEXT("load from game over"), [G, TowerCount]() { return !G()->IsGameOver() && TowerCount() == SavedTowers; });
	Do(TEXT("one life, release a wave"), [G]() { G()->DebugSetLives(1); G()->ReleaseNextWave(); });
	WaitFor(TEXT("game over again"), [G]() { return G()->IsGameOver(); }, 90.0f);
	Do(TEXT("click Restart"), [Click]() { Click(EB::Restart, 0); });
	PassSetup(TEXT("restart from game over"));
	Check(TEXT("restart from game over"), [G]() { return !G()->IsGameOver() && G()->GetWave() == 0; });
	Do(TEXT("no towers, one life, release"), [G]() { G()->DebugSetLives(1); G()->ReleaseNextWave(); });
	WaitFor(TEXT("game over a third time"), [G]() { return G()->IsGameOver(); }, 60.0f);
	static int32 RetryMap = -1;
	Do(TEXT("click Retry"), [Click]() { RetryMap = TD::GetMap(); Click(EB::Retry, 0); });
	Do(TEXT("replace the slot's other run if asked"), [Click, G]() { if (G()->GetPendingConfirm() == ETDConfirm::OverwriteForRetry) { Click(EB::ConfirmYes, 0); } });
	Check(TEXT("retry starts over on the same map with a boon offer"), [G]() { return !G()->IsGameOver() && G()->GetWave() == 0 && TD::GetMap() == RetryMap && G()->GetMenu() == ETDMenu::Boon; });
	Do(TEXT("retry: take a boon"), [Click, G]()
	{
		for (const int32 Boon : G()->GetBoonOffer())
		{
			if (Boon != (int32)ETDBoon::KrakensPact)
			{
				Click(EB::PickBoon, Boon);	// first click selects
				Click(EB::PickBoon, Boon);	// second confirms
				return;
			}
		}
	});
	Check(TEXT("retry: game on"), [G]() { return G()->GetMenu() == ETDMenu::None; });
	Do(TEXT("dev: all nine uniques into storage"), [G]() { G()->DebugAddUniques(); });
	Check(TEXT("nine uniques found and stored"), [G]()
	{
		int32 Stored = 0;
		for (const FTDItem& Item : G()->GetStorage())
		{
			Stored += TD::IsUnique(Item) ? 1 : 0;
		}
		return TD::CountUniques(G()->GetUniquesFound()) == TD::UniqueCount && Stored == TD::UniqueCount;
	});
	Check(TEXT("a unique can't be rerolled at the workbench"), [G]()
	{
		const int32 Index = G()->GetStorage().IndexOfByPredicate([](const FTDItem& Item) { return TD::IsUnique(Item); });
		G()->DebugAddPearls(100000);
		const FString Before = Index >= 0 ? G()->GetStorage()[Index].Name : FString();
		return Index >= 0 && !G()->RerollStorageItem(Index) && G()->GetStorage()[Index].Name == Before;
	});
	Do(TEXT("retry: plain rules, one life, release"), [G]() { TD::SetRun(FTDRunRules()); G()->DebugSetLives(1); G()->ReleaseNextWave(); });
	WaitFor(TEXT("game over a fourth time"), [G]() { return G()->IsGameOver(); }, 60.0f);
	Do(TEXT("click Main menu"), [Click]() { Click(EB::MenuMainMenu, 0); });
	Check(TEXT("main menu from game over"), [G]() { return !G()->IsGameOver() && G()->GetMenu() == ETDMenu::Main; });
	// delete the script's slot through the picker: No keeps it, Yes deletes it
	Do(TEXT("open the slot picker"), [G]() { G()->OpenSlotPicker(); });
	Do(TEXT("click Delete on slot 2"), [Click]() { Click(EB::SlotDelete, 1); });
	Check(TEXT("delete asks first"), [G]() { return G()->GetPendingConfirm() == ETDConfirm::DeleteSlot; });
	Do(TEXT("hover the picker's Back under the question"), [Hover]() { Hover(EB::SlotBack, 0); });
	Check(TEXT("a menu button under a question doesn't light up"), [WeakPC]() { return !HUDOf(WeakPC.Get())->IsButtonHovered(EB::SlotBack, 0); });
	Do(TEXT("hover Cancel"), [Hover]() { Hover(EB::ConfirmNo, 0); });
	Check(TEXT("the question's own button lights up"), [WeakPC]() { return HUDOf(WeakPC.Get())->IsButtonHovered(EB::ConfirmNo, 0); });
	Do(TEXT("click Cancel"), [Click]() { Click(EB::ConfirmNo, 0); });
	Check(TEXT("Cancel keeps the slot"), [G]() { return G()->GetPendingConfirm() == ETDConfirm::None && G()->GetSlotInfo(1).bUsed; });
	Do(TEXT("click Delete again"), [Click]() { Click(EB::SlotDelete, 1); });
	Do(TEXT("click Delete in the question"), [Click]() { Click(EB::ConfirmYes, 0); });
	Check(TEXT("slot 2 deleted"), [G]() { return !G()->GetSlotInfo(1).bUsed && !UGameplayStatics::DoesSaveGameExist(ATDGameMode::SlotName(1), 0); });
	Do(TEXT("leave the slot picker"), [Click]() { Click(EB::SlotBack, 0); });
	Do(TEXT("leave the main menu"), [G]() { G()->StartNewGame(); });
}

// ---------------------------------------------------------------------------------------------
// Balance and performance simulation
// ---------------------------------------------------------------------------------------------

namespace
{
	struct FPlanStep
	{
		FIntPoint Cell;
		ETDTowerType Type;
	};

	/** A reasonable player's build: early towers, then a serpentine maze filled with a mix of towers */
	TArray<FPlanStep> MakeMazePlan()
	{
		TArray<FPlanStep> Plan;
		auto Add = [&Plan](int32 X, int32 Y, ETDTowerType T) { Plan.Add({ FIntPoint(X, Y), T }); };
		auto Column = [&Plan](int32 X, int32 From, int32 To)
		{
			for (int32 Y = From; Y <= To; ++Y)
			{
				Plan.Add({ FIntPoint(X, Y), ETDTowerType::Wall });
			}
		};

		// opening: towers in what become the corridors of the final maze (columns 5, 9, 13),
		// then a serpentine of walls on columns 7, 3, 11 and 15, then more towers along the corridors
		Add(5, 5, ETDTowerType::Mantis);
		Add(9, 7, ETDTowerType::Mantis);
		Add(5, 7, ETDTowerType::Lionfish);
		Add(9, 5, ETDTowerType::Octopus);
		Column(7, 2, 12);
		Add(9, 3, ETDTowerType::Jelly);
		Column(3, 0, 10);
		Add(5, 2, ETDTowerType::Mantis);
		Column(11, 0, 10);
		Add(13, 6, ETDTowerType::Puffer);
		Add(6, 6, ETDTowerType::Humpback);
		Column(15, 2, 12);
		Add(10, 6, ETDTowerType::AcidVent);
		Add(13, 8, ETDTowerType::Archerfish);
		Add(13, 4, ETDTowerType::Thresher);
		Add(9, 10, ETDTowerType::Eel);
		Add(1, 8, ETDTowerType::Lionfish);
		Add(16, 8, ETDTowerType::Archerfish);
		Add(5, 9, ETDTowerType::Puffer);
		Add(12, 6, ETDTowerType::Humpback);
		Add(13, 11, ETDTowerType::Eel);
		Add(1, 4, ETDTowerType::Octopus);
		Add(16, 4, ETDTowerType::Thresher);
		Add(4, 6, ETDTowerType::AcidVent);
		Add(8, 6, ETDTowerType::Jelly);
		Add(14, 6, ETDTowerType::Lionfish);
		Add(10, 2, ETDTowerType::Mantis);
		Add(6, 11, ETDTowerType::Archerfish);
		Add(12, 9, ETDTowerType::Puffer);
		Add(2, 6, ETDTowerType::Eel);
		return Plan;
	}

	TArray<FPlanStep> MakeUnpreparedPlan()
	{
		return { { FIntPoint(15, 5), ETDTowerType::Mantis }, { FIntPoint(15, 7), ETDTowerType::Mantis } };
	}

	// ---- adaptive builder (strategy 1) ----

	/** Order the adaptive builder buys towers in; it repeats after the last one */
	const ETDTowerType BuildRotation[] = {
		ETDTowerType::Mantis, ETDTowerType::Lionfish, ETDTowerType::Octopus, ETDTowerType::Mantis, ETDTowerType::Jelly,
		ETDTowerType::Archerfish, ETDTowerType::Puffer, ETDTowerType::Thresher, ETDTowerType::Eel, ETDTowerType::Lionfish,
		ETDTowerType::Archerfish, ETDTowerType::Humpback, ETDTowerType::Puffer, ETDTowerType::Thresher, ETDTowerType::AcidVent,
		ETDTowerType::Eel, ETDTowerType::Mantis, ETDTowerType::Archerfish, ETDTowerType::Octopus, ETDTowerType::Thresher,
		ETDTowerType::Eel, ETDTowerType::Humpback, ETDTowerType::Puffer, ETDTowerType::Archerfish, ETDTowerType::AcidVent,
		ETDTowerType::Eel, ETDTowerType::Thresher, ETDTowerType::Lionfish, ETDTowerType::Puffer, ETDTowerType::Eel,
	};
	constexpr int32 BuildRotationCount = UE_ARRAY_COUNT(BuildRotation);

	/** The builder stops adding walls once this share of the board is walls, or the route is this many times its natural length */
	constexpr float MaxWallShare = 0.35f;
	constexpr float MazeTarget = 2.5f;

	/** Share of the tower and wall spending the builder puts into walls while they still lengthen the route */
	constexpr float WallSpendShare = 0.35f;

	/** Towers (attack and support) the builder places at most, like a player would; after that pearls go to skills and items.
	 *  -ATDSimTowers=N overrides it. */
	constexpr int32 DefaultPlannerTowers = 30;
	int32 PlannerTowerCap()
	{
		int32 Cap = DefaultPlannerTowers;
		FParse::Value(FCommandLine::Get(), TEXT("ATDSimTowers="), Cap);
		return FMath::Max(1, Cap);
	}

	/** One letter per tower type for the board log (Wall first, same order as ETDTowerType) */
	const TCHAR BoardLetters[] = TEXT("#HJPEMOLSWA");

	/** True when a wall here would touch another wall, a rock or the board edge */
	bool ExtendsLine(const ATDGrid* Grid, const FIntPoint& Cell)
	{
		static const FIntPoint Dirs[] = { FIntPoint(1, 0), FIntPoint(-1, 0), FIntPoint(0, 1), FIntPoint(0, -1) };
		for (const FIntPoint& D : Dirs)
		{
			const FIntPoint N = Cell + D;
			if (!TD::InBounds(N))
			{
				return true;
			}
			const ATDTower* Tower = Grid->GetTowerAt(N);
			if ((Grid->IsBlocked(N) && !Tower) || (Tower && Tower->GetTowerType() == ETDTowerType::Wall))
			{
				return true;
			}
		}
		return false;
	}

	/** An attack tower as the coverage score sees it */
	struct FCoverTower
	{
		FIntPoint Cell;
		float Range;
	};

	inline float CellDistance(const FIntPoint& A, const FIntPoint& B)
	{
		return FMath::Sqrt((float)FMath::Square(A.X - B.X) + (float)FMath::Square(A.Y - B.Y));
	}

	int32 CountInRange(const TArray<FIntPoint>& Route, const FIntPoint& Cell, float Range)
	{
		int32 Count = 0;
		for (const FIntPoint& R : Route)
		{
			Count += CellDistance(R, Cell) <= Range ? 1 : 0;
		}
		return Count;
	}

	/** Sum over attack towers of the route cells each one reaches */
	int32 RouteCoverage(const TArray<FIntPoint>& Route, const TArray<FCoverTower>& Towers)
	{
		int32 Total = 0;
		for (const FCoverTower& T : Towers)
		{
			Total += CountInRange(Route, T.Cell, T.Range);
		}
		return Total;
	}

	/** Every lane's route, one after the other (a tile two lanes share counts for both) */
	void CurrentRoute(const ATDGrid* Grid, TArray<FIntPoint>& OutRoute)
	{
		OutRoute.Reset();
		for (int32 Lane = 0; Lane < TD::LaneCount(); ++Lane)
		{
			OutRoute.Append(Grid->GetRoute(Lane));
		}
	}

	void TraceRoutes(const FTDLaneFields& Fields, TArray<FIntPoint>& OutRoute)
	{
		OutRoute.Reset();
		TArray<FIntPoint> LaneRoute;
		for (int32 Lane = 0; Lane < Fields.Num(); ++Lane)
		{
			TD::TraceRoute(Fields[Lane], LaneRoute, Lane);
			OutRoute.Append(LaneRoute);
		}
	}
}

FTDSim::FTDSim(ATDPlayerController* InPC, int32 InStrategy, int32 InWaves, float InTimeScale)
	: PC(InPC), Strategy(InStrategy), Waves(FMath::Max(1, InWaves)), TimeScale(FMath::Clamp(InTimeScale, 1.0f, 12.0f))
{
}

void FTDSim::Start()
{
	ATDGameMode* M = GM(PC.Get());
	M->StartNewGame();
	WaveLivesStart = M->GetLives();
	if (Strategy == 2)
	{
		// stress test: everything built, late waves
		M->DebugAddPearls(200000);
		M->DebugSetWave(24);
	}
	UGameplayStatics::SetGlobalTimeDilation(PC.Get(), TimeScale);
	StartTime = FPlatformTime::Seconds();
	bStarted = true;
	// -ATDSimHealth=N plays with enemy health at N% (past the settings range) to measure how much headroom a board has
	float HealthPercent = 0.0f;
	if (FParse::Value(FCommandLine::Get(), TEXT("ATDSimHealth="), HealthPercent))
	{
		M->DebugSetEnemyHealthPercent(HealthPercent);
	}
	// boon offers like a set-up game (before wave 1, then after waves 25, 50 and 75); -ATDSimNoBoons plays without them
	if (!FParse::Param(FCommandLine::Get(), TEXT("ATDSimNoBoons")))
	{
		M->DebugEnableBoons();
	}
	bTakeForms = !FParse::Param(FCommandLine::Get(), TEXT("ATDSimNoForms"));
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM start: strategy %d, %d waves, time scale %.1f, enemy health %.0f%%"), Strategy, Waves, TimeScale, M->GetEnemyHealthPercent());
}

void FTDSim::PickBoon()
{
	// a typical player's order of preference: raw tower power first, then economy and safety; cursed boons are skipped
	static const ETDBoon Preference[] = {
		ETDBoon::SharpenedReef, ETDBoon::TidalFury, ETDBoon::GiantSlayer, ETDBoon::VenomBloom, ETDBoon::ScholarsTide,
		ETDBoon::BountyHunters, ETDBoon::LongSight, ETDBoon::CheapUpgrades, ETDBoon::ThickReef, ETDBoon::StormCoil,
		ETDBoon::DeepPockets, ETDBoon::TreasureCurrents, ETDBoon::LuckyFind, ETDBoon::CoralMasons,
	};
	ATDGameMode* M = GM(PC.Get());
	int32 Pick = INDEX_NONE;
	// -ATDSimBoon=N (an ETDBoon number) puts that boon in the first offer and takes it, to test boons that rarely come up
	int32 Forced = INDEX_NONE;
	if (FParse::Value(FCommandLine::Get(), TEXT("ATDSimBoon="), Forced) && Forced >= 0 && Forced < TD::BoonCount && !TD::Run().Has((ETDBoon)Forced))
	{
		M->DebugSetLastOffer(Forced);
		Pick = Forced;
	}
	const TArray<int32> Offer = M->GetBoonOffer();
	// -ATDSimCursed takes a cursed boon whenever one is on offer, to test what the curses do to a run
	if (FParse::Param(FCommandLine::Get(), TEXT("ATDSimCursed")))
	{
		for (const int32 Boon : Offer)
		{
			if (TD::IsCursed((ETDBoon)Boon))
			{
				Pick = Boon;
				break;
			}
		}
	}
	for (const ETDBoon Boon : Preference)
	{
		if (Pick == INDEX_NONE && Offer.Contains((int32)Boon))
		{
			Pick = (int32)Boon;
			break;
		}
	}
	if (Pick == INDEX_NONE)
	{
		for (const int32 Boon : Offer)
		{
			if (!TD::IsCursed((ETDBoon)Boon))
			{
				Pick = Boon;
				break;
			}
		}
	}
	if (Pick != INDEX_NONE && M->PickBoon(Pick))
	{
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM boon: %s (wave %d)"), TD::BoonName((ETDBoon)Pick), M->GetWave());
	}
}

void FTDSim::SampleDanger()
{
	ATDGameMode* M = GM(PC.Get());
	const ATDGrid* Grid = M->GetGrid();
	for (const ATDEnemy* Enemy : M->GetEnemies())
	{
		if (Enemy && !Enemy->IsDying())
		{
			const int32 Lane = Enemy->GetLane();
			const float RouteLength = FMath::Max(1.0f, (float)Grid->GetLaneLength(Lane));
			const float FlightLength = FMath::Max(1.0f, FVector::Dist2D(TD::CellToWorld(TD::SpawnCell(Lane)), TD::CellToWorld(TD::GoalCell(Lane))) / TD::TileSize);
			const float Share = 1.0f - Enemy->GetGoalDistance() / (Enemy->IsFlying() ? FlightLength : RouteLength);
			WaveDanger = FMath::Max(WaveDanger, FMath::Clamp(Share, 0.0f, 1.0f));
		}
	}
}

void FTDSim::BuildAdaptive()
{
	ATDGameMode* M = GM(PC.Get());
	ATDGrid* Grid = M->GetGrid();
	const float HumpbackRange = TD::TowerRange(ETDTowerType::Humpback, 1);
	const float VentRange = TD::TowerRange(ETDTowerType::AcidVent, 1);

	if (NaturalPath == 0)
	{
		NaturalPath = Grid->GetRouteLength();
	}

	// the tiles under the swimmers' straight lines from trench to reef
	TArray<FIntPoint> Flight;
	for (int32 Lane = 0; Lane < TD::LaneCount(); ++Lane)
	{
		const FVector2D From(TD::SpawnCell(Lane)), To(TD::GoalCell(Lane));
		const int32 Steps = FMath::CeilToInt(FVector2D::Distance(From, To) * 2.0f);
		for (int32 i = 0; i <= Steps; ++i)
		{
			const FVector2D P = FMath::Lerp(From, To, Steps > 0 ? (float)i / Steps : 0.0f);
			Flight.AddUnique(FIntPoint(FMath::RoundToInt(P.X), FMath::RoundToInt(P.Y)));
		}
	}
	constexpr float FlightWeight = 1.0f;

	// a few purchases per tick at most; anything left waits for the next tick
	for (int32 Purchase = 0; Purchase < 8; ++Purchase)
	{
		TArray<FIntPoint> Route;
		CurrentRoute(Grid, Route);
		TArray<FCoverTower> Attackers;
		int32 Walls = 0;
		int32 PlannerTowers = 0;
		for (const ATDTower* Tower : Grid->GetTowers())
		{
			if (Tower && Tower->IsAttackTower())
			{
				Attackers.Add({ Tower->GetCell(), Tower->GetRange() });
			}
			const bool bWallTile = Tower && Tower->GetTowerType() == ETDTowerType::Wall;
			Walls += bWallTile ? 1 : 0;
			PlannerTowers += (Tower && !bWallTile) ? 1 : 0;
		}
		const int32 BaseCoverage = RouteCoverage(Route, Attackers);
		TSet<FIntPoint> OnRoute(Route);

		ETDTowerType NextType = BuildRotation[RotationIndex % BuildRotationCount];
		// -ATDSimNoThresher builds Archerfish instead, to measure how much of the board's power is percentage bleed
		if (NextType == ETDTowerType::Thresher && FParse::Param(FCommandLine::Get(), TEXT("ATDSimNoThresher")))
		{
			NextType = ETDTowerType::Archerfish;
		}
		const FTDTowerDef& Def = TD::Tower(NextType);

		// best tile for the next tower; ties go to tiles off the route so the maze isn't cut short
		FIntPoint TowerCell(-1, -1);
		float TowerScore = -1.0f;
		FTDLaneFields NewField;
		TArray<FIntPoint> NewRoute;
		for (int32 Y = 0; Y < TD::Rows; ++Y)
		{
			for (int32 X = 0; X < TD::Cols; ++X)
			{
				const FIntPoint Cell(X, Y);
				const bool bOnRoute = OnRoute.Contains(Cell);
				if (Grid->EvaluatePlacement(Cell, bOnRoute ? &NewField : nullptr) != ETDPlaceResult::Ok)
				{
					continue;
				}
				// a tile off the route doesn't change it
				const TArray<FIntPoint>* After = &Route;
				if (bOnRoute)
				{
					TraceRoutes(NewField, NewRoute);
					After = &NewRoute;
				}

				float Score = 0.0f;
				if (Def.bAttacks)
				{
					TArray<FCoverTower> With = Attackers;
					With.Add({ Cell, TD::TowerRange(NextType, 1) });
					Score = (float)(RouteCoverage(*After, With) - BaseCoverage);
					// once the opening towers stand, a player also covers the swimmers' straight line with towers that hit them
					if (Def.bHitsFlying && Attackers.Num() >= 3)
					{
						Score += FlightWeight * CountInRange(Flight, Cell, TD::TowerRange(NextType, 1));
					}
				}
				else
				{
					int32 NearTowers = 0;
					for (const FCoverTower& T : Attackers)
					{
						NearTowers += CellDistance(T.Cell, Cell) <= (NextType == ETDTowerType::Humpback ? HumpbackRange : VentRange) ? 1 : 0;
					}
					const int32 RouteNear = CountInRange(*After, Cell, NextType == ETDTowerType::Humpback ? HumpbackRange : VentRange);
					Score = (NextType == ETDTowerType::Humpback) ? NearTowers + 0.01f * RouteNear : RouteNear + 0.25f * NearTowers;
					// keep auras from walling the route unless it pays off
					Score += (float)(RouteCoverage(*After, Attackers) - BaseCoverage);
				}
				Score -= bOnRoute ? 0.1f : 0.0f;
				if (Score > TowerScore)
				{
					TowerScore = Score;
					TowerCell = Cell;
				}
			}
		}

		// best wall: score = coverage gain + 3 x route tiles added, +1 when it extends a wall line, rock or the
		// board edge (so walls form serpentines instead of scattered blocks). Only walls that lengthen the
		// route count; a tile off the route can't change it, so only route tiles are tried.
		const int32 PathBefore = FMath::Max(0, Route.Num() - TD::LaneCount());
		FIntPoint WallCell(-1, -1);
		float WallScore = 0.0f;
		if (Attackers.Num() >= 3 && Walls < MaxWallShare * TD::Cols * TD::Rows && PathBefore < MazeTarget * NaturalPath)
		{
			for (const FIntPoint& Cell : Route)
			{
				if (Grid->EvaluatePlacement(Cell, &NewField) != ETDPlaceResult::Ok)
				{
					continue;
				}
				TraceRoutes(NewField, NewRoute);
				const int32 PathGain = FMath::Max(0, NewRoute.Num() - TD::LaneCount()) - PathBefore;
				const int32 CoverGain = RouteCoverage(NewRoute, Attackers) - BaseCoverage;
				const float Score = CoverGain + 3.0f * PathGain + (ExtendsLine(Grid, Cell) ? 1.0f : 0.0f);
				if (PathGain > 0 && Score > WallScore)
				{
					WallScore = Score;
					WallCell = Cell;
				}
			}
		}

		// walls first while they are under their share of the spending, otherwise the better coverage per pearl;
		// a tower may be worth saving for
		const bool bTowerOpen = PlannerTowers < PlannerTowerCap() && TowerCell.X >= 0;
		const int32 WallCost = TD::Tower(ETDTowerType::Wall).Cost;
		const float TowerValue = bTowerOpen ? FMath::Max(TowerScore, 0.0f) / Def.Cost : 0.0f;
		const float WallValue = WallScore / WallCost;
		const bool bUnderShare = WallSpent < WallSpendShare * (WallSpent + TowerSpent);
		const bool bWall = WallCell.X >= 0 && (bUnderShare || WallValue >= TowerValue || !bTowerOpen);
		if (!bWall && !bTowerOpen)
		{
			if (!bMazeLogged && PlannerTowers >= PlannerTowerCap())
			{
				bMazeLogged = true;
				LogBoard(TEXT("tower cap reached"));
			}
			return;
		}
		const FIntPoint Cell = bWall ? WallCell : TowerCell;
		const ETDTowerType Type = bWall ? ETDTowerType::Wall : NextType;
		const int32 Cost = TD::Tower(Type).Cost;
		if (M->GetPearls() < Cost)
		{
			return;
		}
		if (!M->TryPlaceTower(Cell, Type, true))
		{
			return;	// a creature stepped in the way: try again next tick
		}
		if (bWall)
		{
			WallSpent += Cost;
		}
		else
		{
			TowerSpent += Cost;
			++RotationIndex;
		}
		CurrentRoute(Grid, Route);
		Attackers.Reset();
		for (const ATDTower* Tower : Grid->GetTowers())
		{
			if (Tower && Tower->IsAttackTower())
			{
				Attackers.Add({ Tower->GetCell(), Tower->GetRange() });
			}
		}
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM build: %s at (%d,%d)  path %d  coverage %d  pearls %d"),
			TD::Tower(Type).Name, Cell.X, Cell.Y, Grid->GetRouteLength(), RouteCoverage(Route, Attackers), M->GetPearls());
	}
}

void FTDSim::Build()
{
	ATDGameMode* M = GM(PC.Get());
	if (Strategy == 1)
	{
		BuildAdaptive();
		return;
	}
	const TArray<FPlanStep> Plan = (Strategy == 0) ? MakeUnpreparedPlan() : MakeMazePlan();
	while (Plan.IsValidIndex(PlanIndex))
	{
		const FPlanStep& Step = Plan[PlanIndex];
		if (M->GetGrid()->IsBlocked(Step.Cell))
		{
			++PlanIndex;	// rock, or already built
			continue;
		}
		if (M->GetPearls() < TD::Tower(Step.Type).Cost)
		{
			return;
		}
		if (!M->TryPlaceTower(Step.Cell, Step.Type, true) && M->GetGrid()->EvaluatePlacement(Step.Cell) != ETDPlaceResult::EnemyInWay)
		{
			++PlanIndex;	// blocked for good: skip
			continue;
		}
		if (M->GetGrid()->GetTowerAt(Step.Cell))
		{
			++PlanIndex;
		}
		else
		{
			return;	// a creature is in the way: try again later
		}
	}

	// stress test: fill every free tile that keeps a route with towers
	if (Strategy == 2)
	{
		for (int32 Y = 0; Y < TD::Rows; ++Y)
		{
			for (int32 X = 0; X < TD::Cols; ++X)
			{
				const ETDTowerType Type = (ETDTowerType)(1 + (X * 7 + Y * 3) % (TD::TowerTypeCount - 1));
				M->TryPlaceTower(FIntPoint(X, Y), Type, true);
			}
		}
	}
}

void FTDSim::ManageTowers()
{
	ATDGameMode* M = GM(PC.Get());
	int32 PlannerTowers = 0;
	for (const ATDTower* Tower : M->GetGrid()->GetTowers())
	{
		PlannerTowers += (Tower && Tower->GetTowerType() != ETDTowerType::Wall) ? 1 : 0;
	}
	const bool bPlanDone = (Strategy == 1) ? PlannerTowers >= PlannerTowerCap()
		: (Strategy != 3) || PlanIndex >= MakeMazePlan().Num();

	for (ATDTower* Tower : M->GetGrid()->GetTowers())
	{
		if (!Tower || !Tower->CanProgress())
		{
			continue;
		}

		// take the free specialisation at TD::FormLevel and the advanced form at TD::AdvancedFormLevel, each picked at random,
		// as a player would (-ATDSimNoForms plays without them)
		if (bTakeForms)
		{
			if (Tower->CanChooseForm() && M->TryChooseForm(Tower, FMath::RandRange(1, 2)))
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM form: %s Lv%d at wave %d takes form %d"), TD::Tower(Tower->GetTowerType()).Name, Tower->GetLevel(), M->GetWave(), Tower->GetForm());
			}
			if (Tower->CanChooseAdvancedForm() && M->TryChooseAdvancedForm(Tower, FMath::RandRange(1, 2)))
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM form: %s Lv%d at wave %d takes advanced form %d of form %d"), TD::Tower(Tower->GetTowerType()).Name, Tower->GetLevel(), M->GetWave(), Tower->GetAdvancedForm(), Tower->GetForm());
			}
		}

		// learn the cheapest available skill when there is spare money
		while (Tower->GetSkillPoints() > 0)
		{
			int32 Best = -1, BestCost = MAX_int32;
			for (int32 i = 0; i < TD::SkillsPerTower; ++i)
			{
				const int32 Cost = TD::SkillCost(Tower->GetTowerType(), i, Tower->GetSkillRank(i) + 1);
				if (Tower->CanLearnSkill(i) && Cost < BestCost)
				{
					Best = i;
					BestCost = Cost;
				}
			}
			const int32 Reserve = bPlanDone ? 0 : 40;
			if (Best < 0 || M->GetPearls() < BestCost + Reserve || !M->TryLearnSkill(Tower, Best))
			{
				break;
			}
			SkillSpent += BestCost;
		}

		// equip the best stored item for each empty slot
		for (int32 Slot = 0; Slot < (int32)ETDItemSlot::Count; ++Slot)
		{
			if (Tower->GetEquipped((ETDItemSlot)Slot).IsValid())
			{
				continue;
			}
			int32 Best = -1;
			for (int32 i = 0; i < M->GetStorage().Num(); ++i)
			{
				const FTDItem& Item = M->GetStorage()[i];
				if ((int32)Item.Slot == Slot && (Best < 0 || Item.Rarity > M->GetStorage()[Best].Rarity))
				{
					Best = i;
				}
			}
			if (Best >= 0)
			{
				M->EquipFromStorage(Tower, Best);
			}
		}
	}

	while (M->GetStorage().Num() > 30)
	{
		M->SalvageItem(M->GetStorage().Num() - 1);
	}

	if (Strategy == 1 && bPlanDone)
	{
		UpgradeItems();
	}
}

void FTDSim::UpgradeItems()
{
	// one upgrade per tick: the cheapest equipped item on the five towers that dealt the most damage,
	// through the workbench (unequip to storage, upgrade, equip again)
	ATDGameMode* M = GM(PC.Get());
	if (M->GetStorageFree() <= 0)
	{
		return;
	}
	TArray<ATDTower*> Top;
	for (ATDTower* Tower : M->GetGrid()->GetTowers())
	{
		if (Tower && Tower->IsAttackTower())
		{
			Top.Add(Tower);
		}
	}
	Top.Sort([](const ATDTower& A, const ATDTower& B) { return A.GetDamageDone() > B.GetDamageDone(); });
	Top.SetNum(FMath::Min(Top.Num(), 5));

	ATDTower* BestTower = nullptr;
	ETDItemSlot BestSlot = ETDItemSlot::Shell;
	int32 BestCost = MAX_int32;
	for (ATDTower* Tower : Top)
	{
		for (int32 Slot = 0; Slot < (int32)ETDItemSlot::Count; ++Slot)
		{
			const FTDItem& Item = Tower->GetEquipped((ETDItemSlot)Slot);
			if (Item.IsValid() && Item.Level < TD::MaxItemLevel && TD::UpgradeCost(Item) < BestCost)
			{
				BestTower = Tower;
				BestSlot = (ETDItemSlot)Slot;
				BestCost = TD::UpgradeCost(Item);
			}
		}
	}
	if (!BestTower || M->GetPearls() < BestCost)
	{
		return;
	}
	const int32 Id = BestTower->GetEquipped(BestSlot).Id;
	if (!M->UnequipToStorage(BestTower, BestSlot))
	{
		return;
	}
	const int32 Index = M->GetStorage().IndexOfByPredicate([Id](const FTDItem& Item) { return Item.Id == Id; });
	if (Index == INDEX_NONE)
	{
		return;
	}
	if (M->UpgradeStorageItem(Index))
	{
		ItemSpent += BestCost;
	}
	const int32 After = M->GetStorage().IndexOfByPredicate([Id](const FTDItem& Item) { return Item.Id == Id; });
	if (After != INDEX_NONE)
	{
		M->EquipFromStorage(BestTower, After);
	}
}

void FTDSim::LogBoard(const TCHAR* Label)
{
	ATDGameMode* M = GM(PC.Get());
	const ATDGrid* Grid = M->GetGrid();
	TArray<FIntPoint> Route;
	CurrentRoute(Grid, Route);
	const TSet<FIntPoint> OnRoute(Route);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM board (%s, wave %d): path %d (natural %d). # wall, R rock, X spawn, G goal, . route, letters H J P E M O L S W A = Archerfish Jelly Puffer Eel Mantis Octopus Lionfish Thresher Humpback AcidVent"),
		Label, M->GetWave(), Grid->GetRouteLength(), NaturalPath);
	for (int32 Y = 0; Y < TD::Rows; ++Y)
	{
		FString Row;
		for (int32 X = 0; X < TD::Cols; ++X)
		{
			const FIntPoint Cell(X, Y);
			const ATDTower* Tower = Grid->GetTowerAt(Cell);
			TCHAR C = TEXT(' ');
			if (TD::IsSpawnCell(Cell))
			{
				C = TEXT('X');
			}
			else if (TD::IsGoalCell(Cell))
			{
				C = TEXT('G');
			}
			else if (Tower)
			{
				C = BoardLetters[(int32)Tower->GetTowerType()];
			}
			else if (Grid->IsBlocked(Cell))
			{
				C = TEXT('R');
			}
			else if (OnRoute.Contains(Cell))
			{
				C = TEXT('.');
			}
			Row.AppendChar(C);
		}
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM board |%s|"), *Row);
	}
}

void FTDSim::LogTopTowers()
{
	ATDGameMode* M = GM(PC.Get());
	TArray<ATDTower*> Top;
	for (ATDTower* Tower : M->GetGrid()->GetTowers())
	{
		if (Tower && Tower->IsAttackTower())
		{
			Top.Add(Tower);
		}
	}
	Top.Sort([](const ATDTower& A, const ATDTower& B) { return A.GetDamageDone() > B.GetDamageDone(); });
	for (int32 i = 0; i < FMath::Min(Top.Num(), 8); ++i)
	{
		FString Items;
		for (int32 Slot = 0; Slot < (int32)ETDItemSlot::Count; ++Slot)
		{
			const FTDItem& Item = Top[i]->GetEquipped((ETDItemSlot)Slot);
			if (Item.IsValid())
			{
				Items += FString::Printf(TEXT(" [%s %s L%d]"), TD::RarityName(Item.Rarity), *Item.Name, Item.Level);
			}
		}
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM top %d at (%d,%d): %s  items:%s"),
			i + 1, Top[i]->GetCell().X, Top[i]->GetCell().Y, *Top[i]->DescribeStats(), Items.IsEmpty() ? TEXT(" none") : *Items);
	}
}

void FTDSim::LogWave(int32 WaveNumber)
{
	if (Strategy == 1 && WaveNumber == 30 && !bMazeLogged)
	{
		bMazeLogged = true;
		LogBoard(TEXT("wave 30"));
	}
	if (Strategy == 1 && WaveNumber % 10 == 0)
	{
		const FTDIncome& In = GM(PC.Get())->GetIncome();
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM income to wave %d: kills %d  bounty %d  trickle %d  wave clear %d  early send %d  sell %d  salvage %d | spent: towers %d  walls %d  skills %d  item upgrades %d"),
			WaveNumber, In.Kills, In.Bounty, In.Trickle, In.WaveClear, In.EarlySend, In.Sell, In.Salvage, TowerSpent, WallSpent, SkillSpent, ItemSpent);
	}

	ATDGameMode* M = GM(PC.Get());
	int32 Attack = 0, MaxLevel = 0, Kills = 0;
	float LevelSum = 0.0f, Damage = 0.0f;
	for (const ATDTower* Tower : M->GetGrid()->GetTowers())
	{
		if (Tower && Tower->CanProgress())
		{
			++Attack;
			LevelSum += Tower->GetLevel();
			MaxLevel = FMath::Max(MaxLevel, Tower->GetLevel());
			Kills += Tower->GetKills();
			Damage += Tower->GetDamageDone();
			if (Strategy != 2 && WaveNumber <= 4)
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM   tower %s"), *Tower->DescribeStats());
			}
		}
	}
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM   totals: kills %d  damage %.0f"), Kills, Damage);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM wave %2d: lives %2d  pearls %5d  towers %2d (+%d walls)  avg level %.1f  max level %d  path %d  danger %.0f%%  lost %d"),
		WaveNumber, M->GetLives(), M->GetPearls(), Attack, M->GetGrid()->GetTowers().Num() - Attack, Attack > 0 ? LevelSum / Attack : 0.0f, MaxLevel,
		M->GetGrid()->GetRouteLength(), 100.0f * WaveDanger, WaveLivesStart >= 0 ? FMath::Max(0, WaveLivesStart - M->GetLives()) : 0);
	// which creatures got through so far, so a lost wave can be traced to one kind
	FString Leaks;
	for (int32 i = 0; i < M->GetLeaksByType().Num(); ++i)
	{
		if (M->GetLeaksByType()[i] > 0)
		{
			Leaks += FString::Printf(TEXT("  %s %d"), TD::Enemy((ETDEnemyType)i).Name, M->GetLeaksByType()[i]);
		}
	}
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM   leaks so far:%s"), Leaks.IsEmpty() ? TEXT("  none") : *Leaks);
	WaveDanger = 0.0f;
	WaveLivesStart = M->GetLives();
}

void FTDSim::CheckStall()
{
	const ATDGameMode* M = GM(PC.Get());
	const float Now = M->GetWorld()->GetTimeSeconds();
	if (StallWave != LastLoggedWave)
	{
		StallWave = LastLoggedWave;
		StallFrom = Now;
	}
	if (Now - StallFrom < 400.0f)
	{
		return;
	}
	StallFrom = Now;
	int32 Shown = 0;
	for (const ATDEnemy* Enemy : M->GetEnemies())
	{
		if (Enemy && Enemy->IsAlive() && Shown++ < 8)
		{
			UE_LOG(LogAquaticTowerDefense, Warning, TEXT("SIM STALL after wave %d: %s at (%d,%d), health %.0f of %.0f, speed %.2f, %.1f tiles to go"), LastLoggedWave, *Enemy->GetDisplayName(),
				Enemy->GetCurrentCell().X, Enemy->GetCurrentCell().Y, Enemy->GetHealth(), Enemy->GetMaxHealth(), Enemy->GetCurrentSpeed(), Enemy->GetGoalDistance());
		}
	}
}

void FTDSim::SamplePerformance(float RealDeltaTime)
{
	CheckStall();
	const float FrameMs = RealDeltaTime * 1000.0f;
	FrameMsSum += FrameMs;
	GameMsSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
	RenderMsSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	GpuMsSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	DrawCallsSum += GNumDrawCallsRHI[0];
	PrimitivesSum += GNumPrimitivesDrawnRHI[0];
	WorstFrameMs = FMath::Max(WorstFrameMs, FrameMs);
	++SampleFrames;

	ATDGameMode* M = GM(PC.Get());
	PeakEnemies = FMath::Max(PeakEnemies, M->GetEnemies().Num());

	SampleTimer += RealDeltaTime;
	if (SampleTimer >= 5.0f && SampleFrames > 0)
	{
		const double N = SampleFrames;
		int32 Actors = 0;
		for (TActorIterator<AActor> It(PC->GetWorld()); It; ++It)
		{
			++Actors;
		}
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM perf: frame %.2f ms  game %.2f ms  render %.2f ms  gpu %.2f ms  draw calls %.0f  primitives %.0f  enemies %d  actors %d"),
			FrameMsSum / N, GameMsSum / N, RenderMsSum / N, GpuMsSum / N, DrawCallsSum / N, PrimitivesSum / N, M->GetEnemies().Num(), Actors);
		TotalFrameMs += FrameMsSum / N;
		TotalGameMs += GameMsSum / N;
		TotalRenderMs += RenderMsSum / N;
		TotalGpuMs += GpuMsSum / N;
		TotalDrawCalls += DrawCallsSum / N;
		++TotalSamples;
		SampleTimer = 0.0f;
		SampleFrames = 0;
		FrameMsSum = GameMsSum = RenderMsSum = GpuMsSum = DrawCallsSum = PrimitivesSum = 0.0;
	}
}

void FTDSim::Finish(const TCHAR* Outcome)
{
	ATDGameMode* M = GM(PC.Get());
	const double N = FMath::Max(1, TotalSamples);
	if (Strategy == 1)
	{
		LogBoard(TEXT("end"));
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM spent: towers %d  walls %d  skills %d  item upgrades %d  total %d"),
			TowerSpent, WallSpent, SkillSpent, ItemSpent, TowerSpent + WallSpent + SkillSpent + ItemSpent);
		LogTopTowers();
	}
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM RESULT strategy %d: %s at wave %d, lives %d, %.0f s real time"), Strategy, Outcome, M->GetWave(), M->GetLives(), FPlatformTime::Seconds() - StartTime);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM PERF AVERAGE: frame %.2f ms  game %.2f ms  render %.2f ms  gpu %.2f ms  draw calls %.0f  worst frame %.1f ms  peak enemies %d"),
		TotalFrameMs / N, TotalGameMs / N, TotalRenderMs / N, TotalGpuMs / N, TotalDrawCalls / N, WorstFrameMs, PeakEnemies);
	UGameplayStatics::SetGlobalTimeDilation(PC.Get(), 1.0f);
}

bool FTDSim::Tick(float RealDeltaTime)
{
	ATDGameMode* M = GM(PC.Get());
	if (!M || !M->GetGrid())
	{
		return false;
	}
	if (!bStarted)
	{
		Start();
		return true;
	}

	SamplePerformance(RealDeltaTime);
	SampleDanger();
	if (M->HasBoonOffer())
	{
		PickBoon();
	}

	if (M->IsGameOver())
	{
		LogWave(M->GetWave());
		Finish(TEXT("LOST"));
		return false;
	}

	// the sim sends waves one at a time, so a quiet board means the last wave was cleared
	if (!M->IsWaveActive() && M->GetWave() > LastLoggedWave)
	{
		LastLoggedWave = M->GetWave();
		LogWave(LastLoggedWave);
	}

	BuildTimer -= RealDeltaTime;
	if (BuildTimer <= 0.0f)
	{
		BuildTimer = 0.5f;
		Build();
		ManageTowers();
	}

	if (!M->IsWaveActive())
	{
		if (M->GetWave() >= Waves + (Strategy == 2 ? 24 : 0))
		{
			Finish(TEXT("SURVIVED"));
			return false;
		}
		// -ATDSimRamp=G: from wave 11 enemy health grows by G per wave (1.05 = +5%), so the wave the sim
		// breaks at shows how much headroom the board has at that point of the game
		// (-ATDSimRampFrom=W starts the ramp after wave W instead of 10)
		float Ramp = 0.0f;
		if (FParse::Value(FCommandLine::Get(), TEXT("ATDSimRamp="), Ramp) && Ramp > 0.0f)
		{
			int32 From = 10;
			FParse::Value(FCommandLine::Get(), TEXT("ATDSimRampFrom="), From);
			const int32 Next = M->GetWave() + 1;
			M->DebugSetEnemyHealthPercent(100.0f * FMath::Pow(Ramp, (float)FMath::Max(0, Next - From)));
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("SIM ramp: wave %d at enemy health %.0f%%"), Next, M->GetEnemyHealthPercent());
		}
		M->ReleaseNextWave();
		UGameplayStatics::SetGlobalTimeDilation(PC.Get(), TimeScale);
	}
	return true;
}

// ---------------------------------------------------------------------------------------------
// Benchmark
// ---------------------------------------------------------------------------------------------

namespace
{
	/** Where the board's triangles come from: LOD0 triangles times instances, per owner class, split by shadow casting, and the biggest meshes */
	void LogTriangleCensus(UWorld* World)
	{
		struct FEntry { double Tris = 0.0; double ShadowTris = 0.0; int32 Draws = 0; int32 Prims = 0; };
		TMap<FString, FEntry> ByClass;
		TMap<const UStaticMesh*, TPair<FString, double>> ByMesh;
		double Total = 0.0, TotalShadow = 0.0;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			for (UActorComponent* C : It->GetComponents())
			{
				UStaticMeshComponent* SM = Cast<UStaticMeshComponent>(C);
				if (!SM || !SM->IsRegistered() || !SM->IsVisible() || !SM->GetStaticMesh() || !SM->GetStaticMesh()->GetRenderData()
					|| SM->GetStaticMesh()->GetRenderData()->LODResources.Num() == 0)
				{
					continue;
				}
				const FStaticMeshLODResources& LOD = SM->GetStaticMesh()->GetRenderData()->LODResources[0];
				const UInstancedStaticMeshComponent* ISM = Cast<UInstancedStaticMeshComponent>(SM);
				const int32 Count = ISM ? ISM->GetInstanceCount() : 1;
				const double Tris = (double)LOD.GetNumTriangles() * Count;
				FEntry& E = ByClass.FindOrAdd(It->GetClass()->GetName());
				E.Tris += Tris;
				E.ShadowTris += SM->CastShadow ? Tris : 0.0;
				E.Draws += LOD.Sections.Num();
				E.Prims += 1;
				Total += Tris;
				TotalShadow += SM->CastShadow ? Tris : 0.0;
				TPair<FString, double>& M = ByMesh.FindOrAdd(SM->GetStaticMesh());
				// the coarser levels too (the default view draws level 1, zoomed out level 2) and the component, to tell the meshes apart
				const TIndirectArray<FStaticMeshLODResources>& Levels = SM->GetStaticMesh()->GetRenderData()->LODResources;
				FString Coarser;
				for (int32 Level = 1; Level < Levels.Num(); ++Level)
				{
					Coarser += FString::Printf(TEXT("/%d"), Levels[Level].GetNumTriangles());
				}
				const ATDTower* Tower = Cast<ATDTower>(*It);
				const FString Owner = Tower ? FString::Printf(TEXT("type %d"), (int32)Tower->GetTowerType()) : FString();
				M.Key = FString::Printf(TEXT("%s %s %d%s tris %d sections%s"), *It->GetClass()->GetName(), *Owner, LOD.GetNumTriangles(), *Coarser, LOD.Sections.Num(), SM->CastShadow ? TEXT(" shadow") : TEXT(""));
				M.Value += Tris;
			}
		}
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("CENSUS total %.2fM tris, %.2fM cast shadows"), Total / 1e6, TotalShadow / 1e6);
		ByClass.ValueSort([](const FEntry& A, const FEntry& B) { return A.Tris > B.Tris; });
		for (const TPair<FString, FEntry>& P : ByClass)
		{
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("CENSUS class %-24s %8.0fk tris  %8.0fk shadow  %5d primitives  %6d sections"), *P.Key, P.Value.Tris / 1e3, P.Value.ShadowTris / 1e3, P.Value.Prims, P.Value.Draws);
		}
		ByMesh.ValueSort([](const TPair<FString, double>& A, const TPair<FString, double>& B) { return A.Value > B.Value; });
		int32 Shown = 0;
		for (const TPair<const UStaticMesh*, TPair<FString, double>>& P : ByMesh)
		{
			if (++Shown > 25)
			{
				break;
			}
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("CENSUS mesh %8.0fk  %s"), P.Value.Value / 1e3, *P.Value.Key);
		}
	}

	/** Which primitives moved since the last call: counts per owner class and component class, so per-frame transform updates can be traced to their source */
	void LogMovingCensus(UWorld* World, TMap<TWeakObjectPtr<UPrimitiveComponent>, FTransform>& Last, bool bReport)
	{
		TMap<FString, int32> Moved;
		int32 Total = 0, Prims = 0;
		TMap<TWeakObjectPtr<UPrimitiveComponent>, FTransform> Now;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			for (UActorComponent* C : It->GetComponents())
			{
				UPrimitiveComponent* P = Cast<UPrimitiveComponent>(C);
				if (!P || !P->IsRegistered() || !P->SceneProxy)
				{
					continue;
				}
				++Prims;
				Now.Add(P, P->GetComponentTransform());
				if (const FTransform* Old = Last.Find(P))
				{
					if (!Old->Equals(P->GetComponentTransform(), 0.0f))
					{
						++Total;
						Moved.FindOrAdd(FString::Printf(TEXT("%s %s%s"), *It->GetClass()->GetName(), *P->GetClass()->GetName(), P->bCastHiddenShadow ? TEXT(" (shadow copy)") : TEXT("")))++;
					}
				}
			}
		}
		if (bReport)
		{
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("MOVING %d of %d primitives moved in one frame"), Total, Prims);
			Moved.ValueSort([](int32 A, int32 B) { return A > B; });
			for (const TPair<FString, int32>& M : Moved)
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("MOVING %5d  %s"), M.Value, *M.Key);
			}
		}
		Last = MoveTemp(Now);
	}
}

void FTDPerf::Sample(float RealDeltaTime)
{
	Frames += 1.0;
	FrameMs += RealDeltaTime * 1000.0;
	GameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
	RenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	GpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
	DrawCalls += GNumDrawCallsRHI[0];
	Primitives += GNumPrimitivesDrawnRHI[0];
	WorstMs = FMath::Max(WorstMs, (double)RealDeltaTime * 1000.0);
	FrameTimes.Add(RealDeltaTime * 1000.0f);
}

void FTDPerf::Report(const TCHAR* Label)
{
	ATDGameMode* M = GM(PC.Get());
	int32 Components = 0;
	for (TActorIterator<AActor> It(PC->GetWorld()); It; ++It)
	{
		Components += It->GetComponents().Num();
	}
	const double N = FMath::Max(1.0, Frames);
	FrameTimes.Sort();
	// the fastest tenth of frames: another program on the GPU inflates the average, much less so this
	const float Best = FrameTimes.Num() > 0 ? FrameTimes[FrameTimes.Num() / 10] : 0.0f;
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("PERF %s: %.0f fps (best tenth %.0f fps)  frame %.2f ms  game %.2f ms  render %.2f ms  gpu %.2f ms  worst %.1f ms  draws %.0f  triangles %.0f  enemies %d  components %d"),
		Label, 1000.0 / (FrameMs / N), Best > 0.0f ? 1000.0f / Best : 0.0f, FrameMs / N, GameMs / N, RenderMs / N, GpuMs / N, WorstMs, DrawCalls / N, Primitives / N, M->GetEnemies().Num(), Components);
	// the median and the hitches (frames of 15 ms or more) and their share of the time: averages hide which one moved
	const float Median = FrameTimes.Num() > 0 ? FrameTimes[FrameTimes.Num() / 2] : 0.0f;
	int32 Hitches = 0;
	double HitchMs = 0.0;
	for (float Ms : FrameTimes)
	{
		if (Ms >= 15.0f)
		{
			++Hitches;
			HitchMs += Ms;
		}
	}
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("PERF %s: median frame %.2f ms  hitches %d (%.0f%% of the time)"), Label, Median, Hitches, FrameMs > 0.0 ? 100.0 * HitchMs / FrameMs : 0.0);
	if (PC->PlayerCameraManager)
	{
		// the view the models' levels of detail are picked for: the engine compares max(M00, M11) / 2 times the bounds radius with each level's screen size
		FMinimalViewInfo View = PC->PlayerCameraManager->GetCameraCacheView();
		int32 SizeX = 0, SizeY = 0;
		PC->GetViewportSize(SizeX, SizeY);
		ULocalPlayer* Player = PC->GetLocalPlayer();
		FSceneViewProjectionData Projection;
		if (Player && Player->ViewportClient && Player->ViewportClient->Viewport && Player->GetProjectionData(Player->ViewportClient->Viewport, Projection))
		{
			const FMatrix Proj = Projection.ProjectionMatrix;
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("PERF view: ortho width %.0f (game %.0f)  viewport %dx%d  M00 %.6f M11 %.6f  (1/width %.6f)"),
				View.OrthoWidth, TD::ViewWidth(), SizeX, SizeY, Proj.M[0][0], Proj.M[1][1], 1.0f / FMath::Max(1.0f, View.OrthoWidth));
		}
	}
	if (FCString::Strcmp(Label, TEXT("WHILE SPAWNING")) != 0)
	{
		LogTriangleCensus(PC->GetWorld());
	}
	Frames = FrameMs = GameMs = RenderMs = GpuMs = DrawCalls = Primitives = WorstMs = 0.0;
	FrameTimes.Reset();
}

bool FTDPerf::Tick(float RealDeltaTime)
{
	ATDGameMode* M = GM(PC.Get());
	if (!M || !M->GetGrid())
	{
		return false;
	}
	// uncapped; set only when it changed, since setting the cvar every frame runs every console variable sink each frame
	if (GEngine->GetMaxFPS() != 0.0f)
	{
		GEngine->SetMaxFPS(0.0f);
	}
	PhaseTime += RealDeltaTime;

	switch (Phase)
	{
	case 0:
		// the same board every run: the maze from the sim, no creatures yet
		M->StartNewGame();
		M->DebugAddPearls(200000);
		M->DebugSetLives(100000);
		for (const FPlanStep& Step : MakeMazePlan())
		{
			M->TryPlaceTower(Step.Cell, Step.Type, true);
		}
		Phase = 1;
		PhaseTime = 0.0f;
		break;
	case 1:
		// -ATDPerfZoom=<ortho width>: measure at another zoom (the default view is 1300; the models' finest level shows below 1250)
		if (PhaseTime > 1.0f && !bZoomSet)
		{
			bZoomSet = true;
			float ZoomWidth = 0.0f;
			ATDCameraPawn* Camera = Cast<ATDCameraPawn>(PC->GetPawn());
			if (Camera && FParse::Value(FCommandLine::Get(), TEXT("ATDPerfZoom="), ZoomWidth) && ZoomWidth > 0.0f)
			{
				Camera->SetZoomWidth(ZoomWidth);
			}
		}
		if (PhaseTime > 4.0f)
		{
			// -ATDPerfCsv: per-pass GPU times for every sampled frame (r.GPUCsvStatsEnabled) in Saved/Profiling/CSV, one file per phase
			if (!bCsvRunning && FParse::Param(FCommandLine::Get(), TEXT("ATDPerfCsv")))
			{
				bCsvRunning = true;
				PC->ConsoleCommand(TEXT("r.GPUCsvStatsEnabled 1"));
				PC->ConsoleCommand(TEXT("csvprofile start"));
				TRACE_BEGIN_REGION(TEXT("ATDPerfEmpty"));
			}
			Sample(RealDeltaTime);
		}
		if (PhaseTime > 10.0f)
		{
			if (bCsvRunning)
			{
				bCsvRunning = false;
				PC->ConsoleCommand(TEXT("csvprofile stop"));
				TRACE_END_REGION(TEXT("ATDPerfEmpty"));
			}
			Report(TEXT("EMPTY BOARD"));
			Phase = 2;
			PhaseTime = 0.0f;
		}
		break;
	case 2:
	{
		Sample(RealDeltaTime);
		const ETDEnemyType Mix[] = { ETDEnemyType::Crab, ETDEnemyType::Piranha, ETDEnemyType::Turtle, ETDEnemyType::Crab, ETDEnemyType::Manta, ETDEnemyType::SeaStar, ETDEnemyType::Cuttlefish, ETDEnemyType::ShockEel };
		while (Spawned < Count && Spawned * 0.1f <= PhaseTime)
		{
			// tough enough to survive the whole run, slow enough to stay on the board
			const ETDEnemyType Type = (Spawned == Count / 2) ? ETDEnemyType::Kraken : Mix[Spawned % UE_ARRAY_COUNT(Mix)];
			M->DebugSpawnEnemy(Type, 100000.0f, Type == ETDEnemyType::Piranha ? 0.1f : 0.25f);
			++Spawned;
		}
		if (Spawned >= Count)
		{
			Report(TEXT("WHILE SPAWNING"));
			Phase = 3;
			PhaseTime = 0.0f;
		}
		break;
	}
	case 3:
	{
		if (PhaseTime > 2.0f)
		{
			if (!bCsvRunning && !bShotTaken && FParse::Param(FCommandLine::Get(), TEXT("ATDPerfCsv")))
			{
				bCsvRunning = true;
				PC->ConsoleCommand(TEXT("csvprofile start"));
				TRACE_BEGIN_REGION(TEXT("ATDPerfHeavy"));
			}
			Sample(RealDeltaTime);
		}
		if (PhaseTime > 11.0f && CensusStep < 2)
		{
			LogMovingCensus(PC->GetWorld(), CensusTransforms, CensusStep == 1);
			++CensusStep;
		}
		FString CompareCommand;
		if (PhaseTime > 12.0f && FParse::Value(FCommandLine::Get(), TEXT("ATDCompare="), CompareCommand, false))
		{
			// pause so both shots show the same moment, let the lighting settle, shoot, apply the change, settle again, shoot
			CompareCommand.TrimQuotesInline();
			CompareTime += RealDeltaTime;
			if (CompareStep == 0)
			{
				if (bCsvRunning)
				{
					bCsvRunning = false;
					PC->ConsoleCommand(TEXT("csvprofile stop"));
				}
				UGameplayStatics::SetGamePaused(PC.Get(), true);
				CompareStep = 1;
				CompareTime = 0.0f;
			}
			else if (CompareStep == 1 && CompareTime > 3.0f)
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("COMPARE before"));
				PC->ConsoleCommand(TEXT("Shot showui"));
				CompareStep = 2;
				CompareTime = 0.0f;
			}
			else if (CompareStep == 2 && CompareTime > 1.0f)
			{
				PC->ConsoleCommand(CompareCommand);
				CompareStep = 3;
				CompareTime = 0.0f;
			}
			else if (CompareStep == 3 && CompareTime > 5.0f)
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("COMPARE after: %s"), *CompareCommand);
				PC->ConsoleCommand(TEXT("Shot showui"));
				CompareStep = 4;
				CompareTime = 0.0f;
			}
			else if (CompareStep == 4 && CompareTime > 2.0f)
			{
				UE_LOG(LogAquaticTowerDefense, Display, TEXT("PERF DONE"));
				return false;
			}
			return true;
		}
		if (PhaseTime > 12.0f && !bShotTaken)
		{
			if (bCsvRunning)
			{
				bCsvRunning = false;
				PC->ConsoleCommand(TEXT("csvprofile stop"));
				TRACE_END_REGION(TEXT("ATDPerfHeavy"));
			}
			bShotTaken = true;
			PC->ConsoleCommand(TEXT("Shot showui"));
			// where one heavy frame goes, written to the log: game thread call tree and GPU passes
			PC->ConsoleCommand(TEXT("stat dumpframe -ms=0.1"));
			PC->ConsoleCommand(TEXT("ProfileGPU"));
		}
		if (PhaseTime > 22.0f)
		{
			Report(TEXT("HEAVY WAVE"));
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("PERF DONE"));
			return false;
		}
		break;
	}
	default:
		break;
	}
	return true;
}

#endif // !UE_BUILD_SHIPPING
