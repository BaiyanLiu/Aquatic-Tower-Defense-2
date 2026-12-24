// Aquatic Tower Defense - isometric underwater tower defense with mazing.
// Dev model gallery (ATDGallery): models as the game builds them, a few to a page, for previews.

#include "TDDevTools.h"
#include "TDPlayerController.h"
#include "TDModels.h"
#include "TDEnemy.h"
#include "TDGameMode.h"
#include "TDGrid.h"
#include "AquaticTowerDefense.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "GameFramework/HUD.h"

void ATDPlayerController::ATDFilm(const FString& Creature, float Seconds)
{
#if !UE_BUILD_SHIPPING
	DevTask = MakeShared<FTDFilm>(this, Creature, Seconds);
#endif
}

void ATDPlayerController::ATDGallery(int32 ModelsPerPage, int32 First, int32 Last)
{
#if !UE_BUILD_SHIPPING
	DevTask = MakeShared<FTDGallery>(this, ModelsPerPage, First, Last);
#endif
}

#if !UE_BUILD_SHIPPING

namespace
{
	/** Far from the board, so nothing of the game shows */
	const FVector GalleryOrigin(60000.0f, 0.0f, 0.0f);
	constexpr float ViewPitch = -35.0f;
	constexpr float ViewYaw = 45.0f;

	/** Smallest part each kind of model builds with in the game */
	float GameMinSize(ETDModel Id)
	{
		if (Id >= ETDModel::Crab && Id <= ETDModel::Megalodon)
		{
			return 3.0f;
		}
		if ((Id >= ETDModel::Archerfish && Id <= ETDModel::AcidVent) || Id >= ETDModel::ArcherfishTwin
			|| (Id >= ETDModel::Boulders && Id <= ETDModel::KelpTall) || Id == ETDModel::Spines)
		{
			return 2.5f;
		}
		return 0.0f;
	}

	/** Rough reach of a model: (horizontal radius, top height) from its parts and pivot offsets */
	FVector2D ModelExtent(ETDModel Id)
	{
		const FTDModel& Model = TD::GetModel(Id);
		TArray<FVector> PivotAt;
		PivotAt.SetNum(Model.NumPivots);
		for (int32 i = 0; i < Model.NumPivots; ++i)
		{
			const FTDModelPivot& P = Model.Pivots[i];
			PivotAt[i] = (P.Parent >= 0 ? PivotAt[P.Parent] : FVector::ZeroVector) + FVector(P.L[0], P.L[1], P.L[2]);
		}
		FVector2D Out(10.0f, 10.0f);
		for (int32 i = 0; i < Model.NumParts; ++i)
		{
			const FTDModelPart& P = Model.Parts[i];
			const FVector At = PivotAt[FMath::Min((int32)P.Pivot, Model.NumPivots - 1)] + FVector(P.L[0], P.L[1], P.L[2]);
			const float Half = FVector(P.S[0], P.S[1], P.S[2]).GetMax() * 0.5f;
			Out.X = FMath::Max(Out.X, FVector2D(At.X, At.Y).Size() + Half);
			Out.Y = FMath::Max(Out.Y, At.Z + Half);
		}
		return Out;
	}

	void AddLabel(AActor* Owner, const FVector& At, const FString& Text, float Size, const FColor& Color)
	{
		UTextRenderComponent* Label = NewObject<UTextRenderComponent>(Owner);
		Label->SetupAttachment(Owner->GetRootComponent());
		Label->SetText(FText::FromString(Text));
		Label->SetHorizontalAlignment(EHTA_Center);
		Label->SetVerticalAlignment(EVRTA_TextCenter);
		Label->SetWorldSize(Size);
		Label->SetTextRenderColor(Color);
		Label->SetCastShadow(false);
		Label->RegisterComponent();
		Label->SetWorldLocation(At + FVector(0.0f, 0.0f, Size * 0.8f));
		Label->SetWorldRotation((-FRotator(ViewPitch, ViewYaw, 0.0f).Vector()).Rotation());
		Owner->AddInstanceComponent(Label);
	}

	AActor* SpawnHolder(UWorld* World, const FVector& At, const FRotator& Rotation)
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Holder = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(At), Params);
		USceneComponent* Root = NewObject<USceneComponent>(Holder);
		Holder->SetRootComponent(Root);
		Root->RegisterComponent();
		Holder->AddInstanceComponent(Root);
		Root->SetWorldLocationAndRotation(At, Rotation);
		return Holder;
	}
}

FTDGallery::FTDGallery(ATDPlayerController* InPC, int32 InModelsPerPage, int32 InFirst, int32 InLast)
	: PC(InPC)
	, ModelsPerPage(FMath::Clamp(InModelsPerPage, 1, 16))
	, First(InFirst < 0 ? 0 : FMath::Min(InFirst, (int32)ETDModel::Count - 1))
	, Last(InLast < 0 ? (int32)ETDModel::Count - 1 : FMath::Clamp(InLast, 0, (int32)ETDModel::Count - 1))
{
	// -ATDGalleryList=3+4+54 shows only those models, in that order
	FString List;
	if (FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryList="), List))
	{
		TArray<FString> Items;
		List.ParseIntoArray(Items, TEXT("+"));
		for (const FString& Item : Items)
		{
			const int32 Id = FCString::Atoi(*Item);
			if (Id >= 0 && Id < (int32)ETDModel::Count)
			{
				Ids.Add(Id);
			}
		}
	}
	if (Ids.Num() == 0)
	{
		for (int32 Id = First; Id <= Last; ++Id)
		{
			Ids.Add(Id);
		}
	}
	Next = 0;
	Timer = 1.0f;
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("GALLERY models %d to %d, %d per page"), First, Last, ModelsPerPage);
}

void FTDGallery::ClearPage()
{
	for (const TWeakObjectPtr<AActor>& Actor : Spawned)
	{
		if (Actor.IsValid())
		{
			Actor->Destroy();
		}
	}
	Spawned.Reset();
}

void FTDGallery::BuildPage()
{
	ATDPlayerController* P = PC.Get();
	UWorld* World = P->GetWorld();
	const int32 Count = FMath::Min(ModelsPerPage, Ids.Num() - Next);
	const int32 Cols = Count <= 2 ? Count : FMath::DivideAndRoundUp(Count, 2);
	const int32 Rows = FMath::DivideAndRoundUp(Count, Cols);

	float Reach = 20.0f, Height = 20.0f;
	for (int32 i = 0; i < Count; ++i)
	{
		const FVector2D Extent = ModelExtent((ETDModel)Ids[Next + i]);
		Reach = FMath::Max(Reach, Extent.X);
		Height = FMath::Max(Height, Extent.Y);
	}

	// -ATDGalleryPitch=<deg> looks from another height, e.g. -8 for eye level or -80 from above
	float Pitch = ViewPitch;
	const bool bOwnPitch = FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryPitch="), Pitch);
	Pitch = FMath::Clamp(Pitch, -85.0f, -5.0f);
	const FRotator View(Pitch, ViewYaw, 0.0f);
	const FVector Right = FRotationMatrix(FRotator(0.0f, ViewYaw, 0.0f)).GetUnitAxis(EAxis::Y);
	const FVector Ahead = FRotator(0.0f, ViewYaw, 0.0f).Vector();
	const float SinPitch = FMath::Sin(FMath::DegreesToRadians(-Pitch));
	const float CosPitch = FMath::Cos(FMath::DegreesToRadians(-Pitch));
	const float CellW = Reach * 2.6f;
	const float CellScreenH = (Reach * 2.0f * SinPitch + Height * CosPitch) * 1.45f;
	const float CellD = CellScreenH / SinPitch;

	AActor* Stage = SpawnHolder(World, GalleryOrigin, FRotator::ZeroRotator);
	Spawned.Add(Stage);
	TD::AddShape(Stage, Stage->GetRootComponent(), ETDShape::Plane, FVector(0.0f, 0.0f, -0.5f), FVector(20000.0f, 20000.0f, 1.0f), FLinearColor(0.21f, 0.27f, 0.27f));

	const float LabelSize = FMath::Clamp(Reach * 0.32f, 9.0f, 40.0f);
	FString PageNames;
	for (int32 i = 0; i < Count; ++i)
	{
		const ETDModel Id = (ETDModel)Ids[Next + i];
		const int32 Col = i % Cols;
		const int32 Row = i / Cols;
		const FVector Center = GalleryOrigin + Right * ((Col - (Cols - 1) * 0.5f) * CellW) + Ahead * (((Rows - 1) * 0.5f - Row) * CellD);
		{
			const FVector At = Center;
			// -ATDGalleryYaw=<deg> turns every model, e.g. 135 for a side view
			float ModelYaw = 200.0f;
			FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryYaw="), ModelYaw);
			AActor* Holder = SpawnHolder(World, At, FRotator(0.0f, ModelYaw, 0.0f));
			FTDModelOptions Options;
			Options.MinSize = GameMinSize(Id);
			const FTDModelInstance Model = TD::BuildModel(Holder, Holder->GetRootComponent(), Id, Options);
			// -ATDGalleryTail=<deg> turns every Tail pivot as a wag would, to check that the fins stay joined on
			float TailYaw = 0.0f;
			if (FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryTail="), TailYaw))
			{
				for (USceneComponent* Tail : Model.FindAll(TEXT("Tail")))
				{
					Tail->SetRelativeRotation(FRotator(0.0f, TailYaw, 0.0f));
				}
			}
			Spawned.Add(Holder);
		}
		if (!bOwnPitch)	// (the labels face the usual view)
		{
			AddLabel(Stage, Center - Ahead * (Reach * 1.25f + LabelSize * 0.8f), TD::ModelName(Id), LabelSize, FColor::White);
		}
		PageNames += FString::Printf(TEXT("%s%d %s"), i ? TEXT(", ") : TEXT(""), (int32)Id, TD::ModelName(Id));
	}

	float Aspect = 16.0f / 9.0f;
	int32 SizeX = 0, SizeY = 0;
	P->GetViewportSize(SizeX, SizeY);
	if (SizeX > 0 && SizeY > 0)
	{
		Aspect = (float)SizeX / SizeY;
	}
	float OrthoWidth = FMath::Max(Cols * CellW, Rows * CellScreenH * Aspect) * 1.04f;
	// -ATDGalleryOrtho=<width> shows the models at a game zoom instead (1300 = the default view, 3000 = zoomed all the way out). The game's
	// ortho width is the view's height (the local player keeps the vertical extent), so a game zoom keeps that; the fitted pages keep the width.
	const bool bGameZoom = FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryOrtho="), OrthoWidth);
	const FVector LookAt = GalleryOrigin + FVector(0.0f, 0.0f, Height * 0.35f) - Ahead * Reach * 0.4f;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ACameraActor* Cam = World->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FTransform(View, LookAt - View.Vector() * 2600.0f), Params);
	Cam->GetCameraComponent()->SetProjectionMode(ECameraProjectionMode::Orthographic);
	Cam->GetCameraComponent()->SetOrthoWidth(OrthoWidth);
	Cam->GetCameraComponent()->bConstrainAspectRatio = false;
	Cam->GetCameraComponent()->SetUseCameraHeightAsViewTarget(false);
	Cam->GetCameraComponent()->bOverrideAspectRatioAxisConstraint = !bGameZoom;
	Cam->GetCameraComponent()->AspectRatioAxisConstraint = EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV;
	Spawned.Add(Cam);
	P->SetViewTarget(Cam);
	UE_LOG(LogAquaticTowerDefense, Display, TEXT("GALLERY page %d (reach %.0f, height %.0f, width %.0f, aspect %.2f): %s"), Page, Reach, Height, OrthoWidth, Aspect, *PageNames);
	Next += Count;
}

bool FTDGallery::Tick(float RealDeltaTime)
{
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
	if (Phase == 0)
	{
		ClearPage();
		if (Next >= Ids.Num())
		{
			P->SetViewTarget(P->GetPawn());
			if (AHUD* HUD = P->GetHUD())
			{
				HUD->bShowHUD = true;
			}
			UE_LOG(LogAquaticTowerDefense, Display, TEXT("GALLERY DONE: %d pages in %s"), Page, *(FPaths::ProjectSavedDir() / TEXT("Gallery")));
			if (FParse::Param(FCommandLine::Get(), TEXT("ATDGalleryQuit")))
			{
				P->ConsoleCommand(TEXT("Quit"));
			}
			return false;
		}
		if (AHUD* HUD = P->GetHUD())
		{
			HUD->bShowHUD = false;
		}
		BuildPage();
		Phase = 1;
		Timer = 2.5f;	// lighting settles
		return true;
	}
	// -ATDGalleryName=<prefix> names the pages, so several galleries can run at once
	FString Prefix = TEXT("Page");
	FParse::Value(FCommandLine::Get(), TEXT("ATDGalleryName="), Prefix);
	FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Gallery/%s%02d.png"), *Prefix, Page), false, false);
	Phase = 0;
	Timer = 0.8f;
	++Page;
	return true;
}

// ---------------------------------------------------------------------------------------------
// Creature film
// ---------------------------------------------------------------------------------------------

bool FTDFilm::Tick(float RealDeltaTime)
{
	ATDPlayerController* P = PC.Get();
	ATDGameMode* Game = P ? P->GetWorld()->GetAuthGameMode<ATDGameMode>() : nullptr;
	if (!Game)
	{
		return false;
	}
	constexpr int32 WarmUp = 60;	// frames for the board, the models and the lighting to settle
	++Step;
	if (Step == 1)
	{
		Game->StartNewGame();
		Game->DebugAddPearls(1000000);
		if (AHUD* HUD = P->GetHUD())
		{
			HUD->bShowHUD = false;
		}
		// walls across the straight way, so the creature has to turn
		ATDGrid* Grid = Game->GetGrid();
		FIntPoint Cell = TD::SpawnCell(), Dir = TD::SpawnDir(0);
		for (int32 i = 0; i < 4; ++i)
		{
			FIntPoint To;
			if (Grid->GetNextStep(Cell, Dir, To))
			{
				Dir = To - Cell;
				Cell = To;
			}
		}
		const FIntPoint Across(-Dir.Y, Dir.X);
		for (const int32 i : { 0, 1 })
		{
			Game->TryPlaceTower(Cell + Across * i, ETDTowerType::Wall, true);
		}
		return true;
	}
	if (Step < WarmUp)
	{
		return true;
	}
	if (Step == WarmUp)
	{
		for (int32 t = 0; t < (int32)ETDEnemyType::Count; ++t)
		{
			if (FString(TD::Enemy((ETDEnemyType)t).Name).Replace(TEXT(" "), TEXT("")) == Creature)
			{
				Game->DebugSpawnEnemy((ETDEnemyType)t, 1.0f, 1.0f);
				Star = Game->GetEnemies().Last();
				if (FParse::Param(FCommandLine::Get(), TEXT("ATDFilmElite")))
				{
					Star->ApplyModifiers(TDMod::Elite);
				}
				if (FParse::Param(FCommandLine::Get(), TEXT("ATDFilmTitan")))
				{
					Star->ApplyModifiers(TDMod::Titan);
				}
			}
		}
		float Pitch = -35.0f, Yaw = 45.0f, Width = 420.0f;
		FParse::Value(FCommandLine::Get(), TEXT("ATDFilmPitch="), Pitch);
		FParse::Value(FCommandLine::Get(), TEXT("ATDFilmYaw="), Yaw);
		FParse::Value(FCommandLine::Get(), TEXT("ATDFilmWidth="), Width);
		ACameraActor* Cam = P->GetWorld()->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator(Pitch, Yaw, 0.0f));
		Cam->GetCameraComponent()->SetProjectionMode(ECameraProjectionMode::Orthographic);
		Cam->GetCameraComponent()->SetOrthoWidth(Width);
		Cam->GetCameraComponent()->bConstrainAspectRatio = false;
		Cam->GetCameraComponent()->SetUseCameraHeightAsViewTarget(false);
		Cam->GetCameraComponent()->bOverrideAspectRatioAxisConstraint = true;
		Cam->GetCameraComponent()->AspectRatioAxisConstraint = EAspectRatioAxisConstraint::AspectRatio_MaintainXFOV;
		Camera = Cam;
		P->SetViewTarget(Cam);
	}

	ATDEnemy* Enemy = Star.Get();
	const float Time = (Step - WarmUp) * RealDeltaTime;
	if (!Enemy || Time > Seconds + 4.0f)
	{
		UE_LOG(LogAquaticTowerDefense, Display, TEXT("FILM DONE: %s, %d pictures"), *Creature, Frame);
		P->ConsoleCommand(TEXT("Quit"));
		return false;
	}
	if (Enemy->IsAlive())
	{
		// (dying creatures sink and hop: the view stays where they fell)
		LookAt = Enemy->GetActorLocation() + FVector(0.0f, 0.0f, 35.0f);
		if (Time >= Seconds)
		{
			for (int32 i = 0; i < 8 && Enemy->IsAlive(); ++i)
			{
				Enemy->DealDamage(1e9f, nullptr);
			}
		}
		else if (FMath::Abs(Time - Seconds * 0.3f) < RealDeltaTime * 0.6f)
		{
			Enemy->ApplySlow(0.8f, 0.1f);	// (sets off the Parrotfish's scales)
		}
	}
	if (Camera.IsValid())
	{
		Camera->SetActorLocation(LookAt - Camera->GetActorRotation().Vector() * 2000.0f);
	}
	if ((Step - WarmUp) % 3 == 0)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Film/%s_%03d.png"), *Creature, Frame++), false, false);
	}
	return true;
}

#endif
