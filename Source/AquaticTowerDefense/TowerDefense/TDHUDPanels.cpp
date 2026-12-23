// Aquatic Tower Defense - isometric underwater tower defense with mazing.

// Side panels: tower to build, placed tower (Stats | Items | Skills), creature details, storage and next-wave preview.

#include "TDHUD.h"
#include "TDGameMode.h"
#include "TDPlayerController.h"
#include "TDGrid.h"
#include "TDTower.h"
#include "TDEnemy.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "CanvasItem.h"
#include "Fonts/SlateFontInfo.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "TDHUDStyle.h"
#include "TDIcons.h"

using namespace TDHUDStyle;

void ATDHUD::DrawInfoPanel(ATDGameMode* GameMode, ATDPlayerController* PC)
{
	// a clicked creature stays pinned (creatures swim past the mouse too fast to read on hover),
	// then a creature under the mouse, then the selected tower
	if (ATDEnemy* Selected = PC->GetSelectedEnemy())
	{
		DrawEnemyPanel(GameMode, Selected);
		return;
	}
	if (ATDEnemy* Hovered = PC->GetHoveredEnemy())
	{
		DrawEnemyPanel(GameMode, Hovered);
		return;
	}
	if (ATDTower* Tower = PC->GetSelectedTower())
	{
		DrawTowerPanel(GameMode, PC, Tower);
		return;
	}
	if (!PC->HasSelectedType())
	{
		return;
	}

	// info about the tower type about to be built, laid out like the panel of a placed tower
	const float S = UIScale;
	const float PanelW = 350.0f * S;
	const float X = Canvas->ClipX - PanelW - 14.0f * S;
	const float Y = SideTop * S;
	const float Pad = 16.0f * S;
	const float InnerW = PanelW - Pad * 2.0f;

	const ETDTowerType Type = PC->GetSelectedType();
	const FTDTowerDef& Def = TD::Tower(Type);
	const bool bStats = Def.bAttacks || Def.bSupport;
	const float TitleH = HeaderIcon * S + 6.0f * S;
	const float CardH = 66.0f * S;
	const float ChipH = 24.0f * S;
	// the description wraps (effect words in their stat colors); what it can hit is left to the chip under it
	FString Description = Def.Description;
	Description.ReplaceInline(TEXT(". Crawling only."), TEXT("."));
	Description.ReplaceInline(TEXT(", crawling only."), TEXT("."));
	const TArray<TPair<FString, FLinearColor>> DescParts = ColorizeEffects(Description, DimText);
	const float DescLineH = 21.0f * S;
	const float DescH = WrappedColoredText(DescParts, 0, 0, InnerW, SizeField, DescLineH, false) + 8.0f * S;
	const float ContentH = (bStats ? CardH + 10.0f * S : 0.0f) + DescH + (Def.bAttacks ? ChipH + 10.0f * S : 0.0f);
	const FBox2D Rect(FVector2D(X, Y), FVector2D(X + PanelW, Y + Pad * 2.0f + TitleH + ContentH));

	FramedPanel(Rect, PanelEdge);

	float CY = Y + Pad;
	{
		const FString Price = FString::Printf(TEXT("%d"), TD::TowerCost(Type));
		const float PriceW = PearlAmount(Price, 0.0f, 0.0f, SizeBody, false);
		PanelHeader(TDIcons::Tower(Type), X + Pad, CY, InnerW - PriceW - 10.0f * S, Def.Name, AccentColor, FString(), PearlColor);
		PearlAmount(Price, X + Pad + InnerW - PriceW, CY + HeaderIcon * S * 0.5f, SizeBody);
	}
	CY += TitleH;

	// headline cards, as on a placed tower: damage, speed and range for attackers, aura range and XP for support towers
	if (bStats)
	{
		const float CardGap = 6.0f * S;
		const int32 Count = Def.bAttacks ? 3 : 2;
		const float CardW = (InnerW - (Count - 1) * CardGap) / Count;
		TArray<FString> Values;
		TArray<FString> Captions;
		TArray<FLinearColor> Colors;
		if (Def.bAttacks)
		{
			Values = { DamageRangeText(TD::TowerDamage(Type, 1), TD::TowerDamageSpread(Type)), FString::Printf(TEXT("%.2f/s"), TD::TowerRate(Type, 1)), FString::Printf(TEXT("%.2f"), TD::TowerRange(Type, 1)) };
			Captions = { TEXT("DAMAGE"), TEXT("SPEED"), TEXT("RANGE") };
			Colors = { StatDamage, StatRate, StatRange };
		}
		else
		{
			Values = { FString::Printf(TEXT("%.1f"), TD::TowerRange(Type, 1)), FString::Printf(TEXT("%.1f/s"), TD::SupportXpRate(Type)) };
			Captions = { TEXT("AURA RANGE"), TEXT("XP IN WAVES") };
			Colors = { StatRange, StatXp };
		}
		for (int32 i = 0; i < Count; ++i)
		{
			const float CardX = X + Pad + i * (CardW + CardGap);
			const FBox2D Card(FVector2D(CardX, CY), FVector2D(CardX + CardW, CY + CardH));
			StatCard(Card, Values[i], Captions[i], Colors[i], (Def.bAttacks && i == 0) ? FString(TD::DamageTypeName(Def.DamageType)) : FString());
			if (Card.IsInside(MousePos))
			{
				if (!Def.bAttacks)
				{
					SetTip({ { i == 0 ? FString(TEXT("Aura range")) : FString(TEXT("XP during waves")), Colors[i] },
						{ i == 0 ? FString::Printf(TEXT("%.1f tiles"), TD::TowerRange(Type, 1)) : FString::Printf(TEXT("%.1f XP per second"), TD::SupportXpRate(Type)), FLinearColor::White } });
				}
				else if (i == 0)
				{
					SetTip({ { FString::Printf(TEXT("Damage per hit (%s)"), TD::DamageTypeName(Def.DamageType)), StatDamage },
						{ TEXT("At level 1; each hit rolls within this range"), FLinearColor::White } });
				}
				else if (i == 1)
				{
					SetTip({ { TEXT("Attack speed"), StatRate }, { FString::Printf(TEXT("%.2f attacks per second at level 1"), TD::TowerRate(Type, 1)), FLinearColor::White } });
				}
				else
				{
					SetTip({ { TEXT("Range"), StatRange }, { FString::Printf(TEXT("%.2f tiles at level 1"), TD::TowerRange(Type, 1)), FLinearColor::White } });
				}
			}
		}
		CY += CardH + 10.0f * S;
	}

	WrappedColoredText(DescParts, X + Pad, CY, InnerW, SizeField, DescLineH);
	CY += DescH;

	// what it can hit, as a chip like the effect chips on a placed tower
	if (Def.bAttacks)
	{
		StatChip(X + Pad, CY, Def.bHitsFlying ? TEXT("Hits all creatures") : TEXT("Crawling creatures only"), Def.bHitsFlying ? StatRange : StatLoss, InnerW);
	}
}

// a headline stat card: value on top in its stat colour, caption under it, an accent bar on the left, and an optional small tag
void ATDHUD::StatCard(const FBox2D& Card, const FString& Value, const FString& Caption, const FLinearColor& StatColor, const FString& Tag)
{
	const float S = UIScale;
	const float CardX = Card.Min.X;
	const float CY = Card.Min.Y;
	const float CardW = Card.GetSize().X;
	const float CardH = Card.GetSize().Y;
	RoundFill(Card, InsetColor, RadiusButton * S);
	RoundFill(Card, WithAlpha(StatColor, 0.05f), RadiusButton * S);
	RoundFrame(Card, WithAlpha(StatColor, 0.16f), RadiusButton * S, 1.0f);
	RoundFill(Snap(FBox2D(FVector2D(CardX + 4.0f * S, CY + 10.0f * S), FVector2D(CardX + 7.0f * S, CY + CardH - 10.0f * S))), WithAlpha(StatColor, 0.85f), 1.5f * S);
	const float TX = CardX + 14.0f * S;
	const float TextW = CardW - 20.0f * S;
	{
		TGuardValue<bool> Bold(bBoldText, true);
		Text(Value, TX, CY + 20.0f * S, StatColor, FitSize(Value, 19.0f, TextW), false, true);
	}
	Text(Caption, TX, CY + 39.0f * S, FMath::Lerp(DimText, StatColor, 0.55f), SizeCaption, false, true);
	if (!Tag.IsEmpty())
	{
		const float TagSize = FitSize(Tag, SizeCaption, TextW - 10.0f * S);
		const float TagH = 16.0f * S;
		const FBox2D TagBox(FVector2D(TX, CY + 54.0f * S - TagH * 0.5f), FVector2D(TX + MeasureText(Tag, TagSize).X + 10.0f * S, CY + 54.0f * S + TagH * 0.5f));
		RoundFill(TagBox, WithAlpha(StatColor * 0.35f, 0.9f), 4.0f * S);
		TGuardValue<bool> Plain(bPlainText, true);
		Text(Tag, TagBox.GetCenter().X, TagBox.GetCenter().Y, FLinearColor::White, TagSize, true, true);
	}
}

// a rounded chip with its text in a lighter shade of its colour, no shadow; returns its width
float ATDHUD::StatChip(float X, float Y, const FString& Label, const FLinearColor& Color, float MaxW)
{
	const float S = UIScale;
	const float ChipH = 24.0f * S;
	const float TextSize = FitSize(Label, SizeSmall, MaxW - 16.0f * S);
	const float CW = MeasureText(Label, TextSize).X + 16.0f * S;
	const FBox2D Box(FVector2D(X, Y), FVector2D(X + CW, Y + ChipH));
	RoundFill(Box, WithAlpha(Color * 0.22f, 0.85f), ChipH * 0.5f);
	RoundFrame(Box, WithAlpha(Color, 0.45f), ChipH * 0.5f, 1.0f * S);
	TGuardValue<bool> Plain(bPlainText, true);
	Text(Label, Box.GetCenter().X, Box.GetCenter().Y, Lighten(Color, 0.15f), TextSize, true, true);
	return CW;
}

void ATDHUD::DrawEnemyPanel(ATDGameMode* GameMode, ATDEnemy* Enemy)
{
	const float S = UIScale;
	const float PanelW = 420.0f * S;
	const float X = Canvas->ClipX - PanelW - 14.0f * S;
	const float Y = SideTop * S;
	const float Pad = 16.0f * S;
	const float Line = 27.0f * S;
	const float InnerW = PanelW - Pad * 2.0f;
	const FTDEnemyDef& Def = Enemy->GetDef();

	TArray<ETDStatus> Statuses;
	Enemy->GetStatuses(Statuses);

	const float IconSize = HeaderIcon * S;
	const FBox2D Rect(FVector2D(X, Y), FVector2D(X + PanelW, Y + Pad * 2.0f + Line * 8.0f + IconSize + 6.0f * S));
	FramedPanel(Rect, TD::EnemyIconColor(Enemy->GetEnemyType()));

	float CY = Y + Pad;
	PanelHeader(TDIcons::Enemy(Enemy->GetEnemyType()), X + Pad, CY, InnerW, Enemy->GetDisplayName(), TD::EnemyIconColor(Enemy->GetEnemyType()) * 1.2f,
		FString::Printf(TEXT("Wave %d"), Enemy->GetWave()), DimText);
	CY += IconSize + 6.0f * S;
	const FString Description = Def.Description;
	Text(Description, X + Pad, CY, DimText, FitSize(Description, SizeSmall, InnerW));
	CY += Line;

	// health bar: the numbers alone, the bar says what they are
	const float BarH = 18.0f * S;
	const float Fraction = FMath::Clamp(Enemy->GetHealth() / FMath::Max(1.0f, Enemy->GetMaxHealth()), 0.0f, 1.0f);
	const FBox2D HealthRect(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + BarH));
	Meter(HealthRect, Fraction, FMath::Lerp(FLinearColor(0.6f, 0.08f, 0.05f), FLinearColor(0.08f, 0.45f, 0.14f), Fraction),
		FString::Printf(TEXT("%s / %s"), *ShortNumber(Enemy->GetHealth()), *ShortNumber(Enemy->GetMaxHealth())));
	if (HealthRect.IsInside(MousePos))
	{
		SetTip({ { TEXT("Health"), StatGain }, { FString::Printf(TEXT("%s of %s left"), *ShortNumber(Enemy->GetHealth()), *ShortNumber(Enemy->GetMaxHealth())), FLinearColor::White } });
	}
	CY += BarH + 8.0f * S;

	// one row per fact; the longer explanations are in each row's tooltip
	auto RowTip = [this, X, Pad, InnerW, Line](float RowY, const TArray<TPair<FString, FLinearColor>>& Tip)
	{
		if (FBox2D(FVector2D(X + Pad, RowY - 3.0f * UIScale), FVector2D(X + Pad + InnerW, RowY + Line - 3.0f * UIScale)).IsInside(MousePos))
		{
			SetTip(Tip);
		}
	};
	const float Armor = Enemy->GetArmor();
	const float AuraArmor = Armor - Enemy->GetBaseArmor();
	const bool bAura = FMath::Abs(AuraArmor) > 0.5f;
	Field(X + Pad, CY, InnerW, TEXT("Armor"), FString::Printf(TEXT("%.0f%% %s%s"), Armor, TD::ArmorTypeName(Def.ArmorType),
		bAura ? *FString::Printf(TEXT("  (%+.0f)"), AuraArmor) : TEXT("")), FLinearColor::White);
	RowTip(CY, { { FString::Printf(TEXT("Armor: %s"), TD::ArmorTypeName(Def.ArmorType)), FLinearColor::White },
		{ bAura ? FString::Printf(TEXT("%+.0f%% from nearby auras"), AuraArmor) : FString(TEXT("No aura bonus")), DimText } });
	CY += Line;
	Field(X + Pad, CY, InnerW, TEXT("Speed"), FString::Printf(TEXT("%.2f tiles/s%s"), Enemy->GetCurrentSpeed(), Def.bFlying ? TEXT("  \u00B7  swimming") : TEXT("")), FLinearColor::White);
	CY += Line;
	{
		// a pearl and the number, then the XP, right-aligned like the other values
		const FString Pearls = FString::Printf(TEXT("%d"), Enemy->GetReward());
		const FString Xp = FString::Printf(TEXT("  \u00B7  %d XP"), FMath::RoundToInt(Def.Reward * TD::KillXpPerReward));
		const float LabelH = MeasureText(TEXT("Reward"), SizeField).Y;
		Text(TEXT("Reward"), X + Pad, CY, DimText, SizeField);
		const float XpW = MeasureText(Xp, SizeField).X;
		const float PearlW = PearlAmount(Pearls, 0.0f, 0.0f, SizeField, false);
		const float RX = X + Pad + InnerW - XpW - PearlW;
		PearlAmount(Pearls, RX, CY + LabelH * 0.5f, SizeField);
		Text(Xp, RX + PearlW, CY + LabelH * 0.5f, StatXp, SizeField, false, true);
		RowTip(CY, { { TEXT("Reward"), PearlColor }, { FString::Printf(TEXT("%d pearls and %d XP for the tower that kills it"), Enemy->GetReward(), FMath::RoundToInt(Def.Reward * TD::KillXpPerReward)), FLinearColor::White } });
	}
	CY += Line;
	Field(X + Pad, CY, InnerW, TEXT("Lives lost"), FString::Printf(TEXT("%d"), Def.LivesLost), LifeColor);
	RowTip(CY, { { TEXT("Lives lost"), LifeColor }, { TEXT("If it reaches the reef"), FLinearColor::White } });
	CY += Line;
	Field(X + Pad, CY, InnerW, TEXT("Item drop"), FString::Printf(TEXT("%g%%%s"), FMath::RoundToFloat(Enemy->GetDropChance() * 10000.0f) / 100.0f, Def.ItemLevelBonus > 0 ? *FString::Printf(TEXT("  \u00B7  Lv +%d"), Def.ItemLevelBonus) : TEXT("")),
		FLinearColor::White);
	RowTip(CY, { { TEXT("Item drop chance"), FLinearColor::White },
		{ Def.ItemLevelBonus > 0 ? FString::Printf(TEXT("Its items are %d levels above the wave's"), Def.ItemLevelBonus) : FString(TEXT("Items at the wave's level")), DimText } });
	CY += Line;

	// effects: the label, then a chip per effect on the same row (hover a chip for what it does)
	const float EffectsLabelW = Text(TEXT("Effects"), X + Pad, CY, DimText, SizeField).X;
	const float ChipH = 24.0f * S;
	const float ChipY = CY + MeasureText(TEXT("Effects"), SizeField).Y * 0.5f - ChipH * 0.5f;
	if (Statuses.Num() == 0)
	{
		const FString None = TEXT("None");
		Text(None, X + Pad + InnerW - MeasureText(None, SizeField).X, CY, DimText, SizeField);
	}
	float CX = X + Pad + EffectsLabelW + 12.0f * S;
	for (ETDStatus Status : Statuses)
	{
		const FString Label = TD::StatusName(Status);
		const FVector2D Extent = MeasureText(Label, SizeSmall);
		const float GemW = 14.0f * S;
		const FBox2D Chip(FVector2D(CX, ChipY), FVector2D(CX + Extent.X + 16.0f * S + GemW, ChipY + ChipH));
		if (Chip.Max.X > X + PanelW - Pad)
		{
			break;
		}
		RoundFill(Chip, WithAlpha(TD::StatusColor(Status) * 0.3f, 0.9f), Chip.GetSize().Y * 0.5f);
		{
			// a glass pill rimmed in the effect's colour, led by the same lit gem the creatures wear
			DetailedCardEdge(Chip, TD::StatusColor(Status), Chip.GetSize().Y * 0.5f, 1.0f);
			const FVector2D GemC(Chip.Min.X + 13.0f * S, Chip.GetCenter().Y);
			RoundFill(FBox2D(GemC - FVector2D(5.5f * S), GemC + FVector2D(5.5f * S)), FLinearColor(0, 0, 0, 0.6f), 5.5f * S);
			Pearl(GemC, 4.5f * S, TD::StatusColor(Status));
		}
		{
			TGuardValue<bool> Plain(bPlainText, true);
			Text(Label, Chip.GetCenter().X + GemW * 0.5f, Chip.GetCenter().Y, FLinearColor::White, SizeSmall, true, true);
		}
		if (Chip.IsInside(MousePos))
		{
			const float Time = Enemy->GetStatusTime(Status);
			SetTip({ { Label, TD::StatusColor(Status) }, { TD::StatusDescription(Status), FLinearColor::White },
				{ Time > 0.0f ? FString::Printf(TEXT("%.1f seconds left"), Time) : FString(TEXT("Lasts while the aura source is near")), DimText } }, true);
		}
		CX = Chip.Max.X + 6.0f * S;
	}
}

void ATDHUD::DrawWavePreview(ATDGameMode* GameMode)
{
	const float S = UIScale;
	const int32 Next = GameMode->GetWave() + 1;
	const bool bShowPreview = GameMode->GetRunRules().ShowsWavePreview();
	if (bShowPreview)
	{
		const int32 RulesKey = (int32)GameMode->GetRunRules().Mutators | (GameMode->GetRunRules().Tier << 16);
		if (PreviewWave != Next || PreviewRulesKey != RulesKey)
		{
			PreviewWave = Next;
			PreviewRulesKey = RulesKey;
			ATDGameMode::GetWaveComposition(Next, PreviewGroups);
		}
	}
	// Murky Water (mutator) hides what's coming
	static const TArray<TPair<ETDEnemyType, int32>> NoGroups;
	const TArray<TPair<ETDEnemyType, int32>>& Groups = bShowPreview ? PreviewGroups : NoGroups;
	const FString HiddenText = bShowPreview ? FString() : FString(TEXT("Hidden in murky water"));
	const float HealthMul = TD::WaveHealthMultiplier(Next) * GameMode->GetEnemyHealthPercent() / 100.0f;
	const TCHAR* Tag = !bShowPreview ? TEXT("") : (TD::IsBossWave(Next) ? TEXT("BOSS") : (ATDGameMode::IsMiniBossWave(Next) ? TEXT("MINI-BOSS") : (ATDGameMode::IsMixedWave(Next) ? TEXT("MIXED") : TEXT(""))));
	const FString TagText = Tag;

	// fast / shielded odds for each regular creature of the wave (bosses and the elite never roll them)
	const float ModChance = TD::ModifierChance(Next);
	const FString ModText = bShowPreview && ModChance > 0.0f ? FString::Printf(TEXT("FAST / SHIELD %d%%"), FMath::RoundToInt(ModChance * 100.0f)) : FString();

	// one creature group: tinted icon well and count, with details on hover
	auto Entry = [this, &Groups, Next, HealthMul, S](int32 i, const FBox2D& Rect, float IconW)
	{
		const ETDEnemyType Type = Groups[i].Key;
		const FTDEnemyDef& Def = TD::Enemy(Type);
		const FLinearColor Tint = TD::EnemyIconColor(Type);
		RoundFill(Rect, WithAlpha(Tint * 0.22f, 0.8f), RadiusButton * S);
		RoundFrame(Rect, WithAlpha(Tint, 0.4f), RadiusButton * S, 1.0f * S);
		const float IY = Rect.GetCenter().Y - IconW * 0.5f;
		const FBox2D IconRect(FVector2D(Rect.Min.X + 6.0f * S, IY), FVector2D(Rect.Min.X + 6.0f * S + IconW, IY + IconW));
		Icon(TDIcons::Enemy(Type), IconRect);
		{
			TGuardValue<bool> Plain(bPlainText, true);
			Text(FString::Printf(TEXT("%d"), Groups[i].Value), IconRect.Max.X + 4.0f * S, Rect.GetCenter().Y, FLinearColor::White, SizeField, false, true);
		}

		Buttons.Add({ Rect, EButton::PreviewEntry, i, false });
		if (Rect.IsInside(MousePos))
		{
			TArray<TPair<FString, FLinearColor>> Lines;
			Lines.Add({ FString::Printf(TEXT("%s  x%d"), Def.Name, Groups[i].Value), Tint * 1.2f });
			Lines.Add({ Def.Description, FLinearColor::White });
			// the same numbers the creatures spawn with: Swarm halves health and reward, flyers skip part of the wave
			// pressure, Frenzied Currents adds health, Armored Tide raises armor, Rising Tide speeds them up, Abyss 2 doubles leaks
			const FTDRunRules& Rules = TD::Run();
			const float Share = Rules.IsSwarm() && !Def.bBoss ? 0.5f : 1.0f;
			const float Health = Def.Health * HealthMul * Share * Rules.EnemyHealthScale() / (Def.bFlying ? TD::WavePressureLatePart(Next) : 1.0f);
			float Armor = Def.Armor + Def.ArmorGain * (Next - 1) + TD::EndlessArmorBonus(Next);
			Armor = Armor > 0.0f ? Armor * Rules.ArmorScale() : Armor;
			const float Speed = Def.Speed * Rules.RisingTideScale(Next) * (Next > TD::FinalWave ? TD::EndlessSpeedMultiplier(Next) : 1.0f);
			Lines.Add({ FString::Printf(TEXT("Health %s  \u00B7  armor %.0f%% %s  \u00B7  speed %.2f"), *ShortNumber(Health), Armor, TD::ArmorTypeName(Def.ArmorType), Speed), DimText });
			const float Reward = FMath::RoundToFloat(Def.Reward * Share * Rules.KillPearlScale() * 10.0f) / 10.0f;
			const int32 Leak = Rules.LeakLives(Def.LivesLost);
			Lines.Add({ FString::Printf(TEXT("%g %s  \u00B7  %d %s if it leaks  \u00B7  %g%% item drop"), Reward, Reward == 1.0f ? TEXT("pearl") : TEXT("pearls"),
				Leak, Leak == 1 ? TEXT("life") : TEXT("lives"), FMath::RoundToFloat(Def.DropChance * TD::DropRateScale * Share * Rules.DropChanceScale() * 10000.0f) / 100.0f), DimText });
			const FString LaneText = ATDGameMode::GetWaveLaneText(Next, Type);
			if (!LaneText.IsEmpty())
			{
				Lines.Add({ LaneText, AccentColor });
			}
			SetTip(Lines);
		}
	};
	auto EntryWidth = [this, &Groups, S](int32 i, float IconW)
	{
		// icon 6 in from the left edge, count 8 in from the right
		return 6.0f * S + IconW + 4.0f * S + MeasureText(FString::Printf(TEXT("%d"), Groups[i].Value), SizeField).X + 8.0f * S;
	};
	auto Pill = [this, S](const FString& PillText, const FLinearColor& Color, float X, float CY)
	{
		const FVector2D Extent = MeasureText(PillText, SizeCaption);
		const FBox2D Box(FVector2D(X, CY - Extent.Y * 0.5f - 3.0f * S), FVector2D(X + Extent.X + 14.0f * S, CY + Extent.Y * 0.5f + 3.0f * S));
		RoundFill(Box, WithAlpha(Color * 0.25f, 0.9f), 6.0f * S);
		RoundFrame(Box, WithAlpha(Color, 0.6f), 6.0f * S, 1.0f * S);
		TGuardValue<bool> Plain(bPlainText, true);
		Text(PillText, Box.GetCenter().X, Box.GetCenter().Y, Color, SizeCaption, true, true);
		return Box;
	};
	auto TagPill = [&Pill, &TagText](float X, float CY) { return Pill(TagText, VioletColor, X, CY).GetSize().X; };
	// the fast / shielded odds, with what they mean on hover
	auto ModPill = [this, &Pill, &ModText, ModChance](float X, float CY)
	{
		const FBox2D Box = Pill(ModText, StatRate, X, CY);
		if (Box.IsInside(MousePos))
		{
			const int32 Pct = FMath::RoundToInt(ModChance * 100.0f);
			SetTip({ { TEXT("Fast and shielded"), StatRate },
				{ FString::Printf(TEXT("Each creature: %d%% fast, %d%% shielded"), Pct, Pct), FLinearColor::White } });
		}
		return Box.GetSize().X;
	};
	auto PillWidth = [this, S](const FString& PillText) { return PillText.IsEmpty() ? 0.0f : 10.0f * S + MeasureText(PillText, SizeCaption).X + 14.0f * S; };

	// ---- the wave pill, centred in the top row: wave and goal, the next wave's creatures and tags, then the call button ----
	{
		const float Top = 12.0f * S;
		const float H = TopClusterH * S;
		// the content sits a little above centre so it clears the progress line along the bottom
		const float MidY = Top + H * 0.5f - 2.0f * S;
		const float Inner = 16.0f * S;
		const float SectionGap = 14.0f * S;
		const float IconW = 28.0f * S;
		const float EntryGap = 6.0f * S;

		const bool bWaveActive = GameMode->IsWaveActive();
		const int32 WaveNumber = bWaveActive ? GameMode->GetCurrentWaveNumber() : GameMode->GetWave();
		const FString WaveText = FString::Printf(TEXT("Wave %d"), WaveNumber);
		// "/ 100" until the final wave is beaten, then "endless"
		const FString WaveGoal = GameMode->IsEndless() ? FString(TEXT(" endless")) : FString::Printf(TEXT(" / %d"), TD::FinalWave);
		float WaveTextW = 0.0f;
		{
			TGuardValue<bool> Bold(bBoldText, true);
			WaveTextW = MeasureText(WaveText, SizeHeading).X;
		}
		const float WaveLabelW = WaveTextW + MeasureText(WaveGoal, SizeSmall).X;

		// the call button: release the next wave, or send it early for a bonus
		const bool bFinalWaveOut = !GameMode->IsEndless() && GameMode->GetWave() >= TD::FinalWave;
		const bool bSendEarly = bWaveActive && !bFinalWaveOut;
		const FString CallLabel = bFinalWaveOut ? FString(TEXT("Final wave"))
			: bWaveActive ? FString(TEXT("Send early"))
			: FString::Printf(TEXT("Release wave %d"), Next);
		const FString BonusText = FString::Printf(TEXT("%d"), GameMode->GetEarlyBonus());
		const float BonusW = bSendEarly ? 10.0f * S + PearlAmount(BonusText, 0.0f, 0.0f, SizeBody, false) : 0.0f;
		const float CallW = MeasureText(CallLabel, SizeBody).X + BonusW + 32.0f * S;
		const float CallH = H - 20.0f * S;

		const FString NextCaption = TEXT("NEXT");
		float NextW = 0.0f;
		if (Groups.Num() > 0)
		{
			NextW = MeasureText(NextCaption, SizeCaption).X;
			for (int32 i = 0; i < Groups.Num(); ++i)
			{
				NextW += EntryGap + EntryWidth(i, IconW);
			}
			NextW += PillWidth(TagText) + PillWidth(ModText);
		}
		else if (!HiddenText.IsEmpty())
		{
			NextW = MeasureText(HiddenText, SizeSmall).X;
		}
		const float CompactW = Inner + WaveLabelW + SectionGap + CallW + 7.0f * S;
		const float FullW = CompactW + (NextW > 0.0f ? NextW + SectionGap : 0.0f);

		const float Left = TopLeftRect.bIsValid ? TopLeftRect.Max.X + 12.0f * S : 14.0f * S;
		const float Right = TopRightRect.bIsValid ? TopRightRect.Min.X - 12.0f * S : Canvas->ClipX - 14.0f * S;
		const bool bFull = Right - Left >= FullW;
		const float RowW = bFull ? FullW : CompactW;
		// centred on the screen, moved aside only if the side clusters are in the way
		const float X = FMath::RoundToFloat(FMath::Clamp((Canvas->ClipX - RowW) * 0.5f, Left, FMath::Max(Left, Right - RowW)));
		const FBox2D Rect(FVector2D(X, Top), FVector2D(X + RowW, Top + H));
		FramedPanel(Rect, PanelEdge);
		PreviewPillBottom = Rect.Max.Y;

		// wave number in bold with the goal after it, centred on the NEXT caption's line
		float EX = X + Inner;
		{
			// the bold heading's glyphs sit about a pixel low of the smaller texts' centre, so lift it onto their line
			TGuardValue<bool> Bold(bBoldText, true);
			Text(WaveText, EX, MidY - 1.0f * S, FLinearColor::White, SizeHeading, false, true);
		}
		Text(WaveGoal, EX + WaveTextW, MidY, DimText, SizeSmall, false, true);
		if (FBox2D(FVector2D(EX, Top), FVector2D(EX + WaveLabelW, Top + H)).IsInside(MousePos))
		{
			TArray<TPair<FString, FLinearColor>> Tip = { { TEXT("Wave"), FLinearColor::White },
				{ TEXT("Waves released so far, with progress through the latest one along the bottom. Every 10th and every 25th wave brings a boss, and beating wave 100 wins the game. Endless mode follows, where creatures grow much stronger every wave."), FLinearColor::White } };
			if (bWaveActive)
			{
				Tip.Add({ FString::Printf(TEXT("Wave %d is %d%% through"), WaveNumber, FMath::RoundToInt(FMath::Clamp(GameMode->GetCurrentWaveProgress(), 0.0f, 1.0f) * 100)), AccentColor });
			}
			SetTip(Tip);
		}
		EX += WaveLabelW + SectionGap;

		if (bFull && Groups.Num() > 0)
		{
			Text(NextCaption, EX, MidY, DimText, SizeCaption, false, true);
			EX += MeasureText(NextCaption, SizeCaption).X;
			const float EntryH = IconW + 4.0f * S;
			for (int32 i = 0; i < Groups.Num(); ++i)
			{
				EX += EntryGap;
				const float EW = EntryWidth(i, IconW);
				Entry(i, FBox2D(FVector2D(EX, MidY - EntryH * 0.5f), FVector2D(EX + EW, MidY + EntryH * 0.5f)), IconW);
				EX += EW;
			}
			if (!TagText.IsEmpty())
			{
				EX += 10.0f * S + TagPill(EX + 10.0f * S, MidY);
			}
			if (!ModText.IsEmpty())
			{
				EX += 10.0f * S + ModPill(EX + 10.0f * S, MidY);
			}
			EX += SectionGap;
		}
		else if (bFull && !HiddenText.IsEmpty())
		{
			Text(HiddenText, EX, MidY, VioletColor, SizeSmall, false, true);
			EX += NextW + SectionGap;
		}

		const FBox2D CallRect(FVector2D(Rect.Max.X - 7.0f * S - CallW, MidY - CallH * 0.5f), FVector2D(Rect.Max.X - 7.0f * S, MidY + CallH * 0.5f));
		Button(CallRect, bSendEarly ? FString() : CallLabel, EButton::Wave, 0, bFinalWaveOut ? ButtonColor : AmberButton, true, false, SizeBody);
		if (bSendEarly)
		{
			// "Send early", a pearl and the bonus, centred as a group in the button's dark label colour
			const FVector2D C = CallRect.GetCenter();
			const float GroupW = MeasureText(CallLabel, SizeBody).X + BonusW;
			float LX = FMath::RoundToFloat(C.X - GroupW * 0.5f);
			LX += Text(CallLabel, LX, C.Y, DarkText, SizeBody, false, true).X + 10.0f * S;
			PearlAmount(BonusText, LX, C.Y, SizeBody, true, DarkText);
		}
		if (CallRect.IsInside(MousePos))
		{
			const FString Key = GameMode->GetKeyName(ETDBind::Wave);
			SetTip(bWaveActive && !bFinalWaveOut
				? TArray<TPair<FString, FLinearColor>>{ { FString::Printf(TEXT("Send wave %d early"), Next), PearlColor }, { FString::Printf(TEXT("Early bonus: +%d pearls  [%s]"), GameMode->GetEarlyBonus(), *Key), FLinearColor::White } }
				: TArray<TPair<FString, FLinearColor>>{ { bFinalWaveOut ? FString(TEXT("Final wave")) : FString::Printf(TEXT("Release wave %d"), Next), PearlColor }, { FString::Printf(TEXT("Press %s"), *Key), FLinearColor::White } });
		}

		// progress through the current wave: a thin line along the pill's bottom
		if (bWaveActive)
		{
			const float Progress = FMath::Clamp(GameMode->GetCurrentWaveProgress(), 0.0f, 1.0f);
			const float R = RadiusPanel * S;
			const FBox2D Track(FVector2D(Rect.Min.X + R, Rect.Max.Y - 7.0f * S), FVector2D(Rect.Max.X - R, Rect.Max.Y - 4.0f * S));
			RoundFill(Track, TrackColor, 1.5f * S);
			if (Progress > 0.0f)
			{
				RoundFill(FBox2D(Track.Min, FVector2D(Track.Min.X + FMath::Max(3.0f * S, Track.GetSize().X * Progress), Track.Max.Y)), AccentColor, 1.5f * S);
			}
		}

		if (bFull || !bShowPreview)
		{
			return;
		}
	}

	// ---- fallback (narrow screens): a card above the dock on the left ----
	const float IconW = 34.0f * S;
	const float Pad = 12.0f * S;
	const float EntryW = 84.0f * S;
	const float EntryH = IconW + 8.0f * S;
	const int32 PerRow = 4;
	const int32 Rows = FMath::DivideAndRoundUp(Groups.Num(), PerRow);
	const FString Title = FString::Printf(TEXT("Next: wave %d"), Next);
	const float TitleW = MeasureText(Title, SizeBody).X + PillWidth(TagText) + PillWidth(ModText);
	// only as wide as this wave needs
	const float W = Pad * 2.0f + FMath::Max(FMath::Min(Groups.Num(), PerRow) * EntryW - 6.0f * S, TitleW);
	const float H = Pad * 2.0f + 28.0f * S + Rows * (EntryH + 6.0f * S) - 6.0f * S;
	float X = 14.0f * S;
	const float Y = DockTop() - 14.0f * S - H;	// (the controls hint that sat above the dock is gone)

	// slide out from under an open storage panel
	if (StorageRect.bIsValid && StorageRect.Intersect(FBox2D(FVector2D(X, Y), FVector2D(X + W, Y + H))))
	{
		X = StorageRect.Max.X + 14.0f * S;
	}

	const FBox2D Rect(FVector2D(X, Y), FVector2D(X + W, Y + H));
	FramedPanel(Rect, PanelEdge);
	const float TitleY = Y + Pad + 10.0f * S;
	const float TW = Text(Title, X + Pad, TitleY, AccentColor, SizeBody, false, true).X;
	float PillX = X + Pad + TW;
	if (!TagText.IsEmpty())
	{
		PillX += 10.0f * S + TagPill(PillX + 10.0f * S, TitleY);
	}
	if (!ModText.IsEmpty())
	{
		ModPill(PillX + 10.0f * S, TitleY);
	}

	for (int32 i = 0; i < Groups.Num(); ++i)
	{
		const float EX = X + Pad + (i % PerRow) * EntryW;
		const float EY = Y + Pad + 28.0f * S + (i / PerRow) * (EntryH + 6.0f * S);
		Entry(i, FBox2D(FVector2D(EX, EY), FVector2D(EX + EntryW - 6.0f * S, EY + EntryH)), IconW);
	}
}

void ATDHUD::DrawTowerPanel(ATDGameMode* GameMode, ATDPlayerController* PC, ATDTower* Tower)
{
	const float S = UIScale;
	const float PanelW = 350.0f * S;
	const float X = Canvas->ClipX - PanelW - 14.0f * S;
	const float Y = bFittingPanel ? FittedPanelTop : SideTop * S;
	const float Pad = 16.0f * S;
	const float Line = 27.0f * S;
	const float InnerW = PanelW - Pad * 2.0f;

	const ETDTowerType Type = Tower->GetTowerType();
	const FTDTowerDef& Def = TD::Tower(Type);
	const FTDTowerStats& Stats = Tower->GetStats();
	const bool bAttack = Tower->CanProgress();	// towers with levels, items and skills
	const int32 Tab = bAttack ? PC->GetPanelTab() : 0;

	// Skills tab layout, measured here so the panel grows to fit long descriptions instead of letting them run out of their boxes
	const float SkillIcon = 50.0f * S;
	const float SkillTextW = InnerW - SkillIcon - 10.0f * S;
	const float SkillLineH = 19.0f * S;
	const float SkillBtnH = 30.0f * S;
	auto SkillRowH = [this, Type, SkillTextW, SkillLineH, SkillBtnH, S](int32 i)
	{
		const FTDSkillDef* Skill = TD::Skill(Type, i);
		if (!Skill)
		{
			return 0.0f;
		}
		// name, wrapped description, then the Learn button under it (one description line gives the old 84)
		const float DescH = WrappedText(Skill->Description, 0, 0, SkillTextW, DimText, SizeSmall, SkillLineH, false);
		return FMath::Max(84.0f * S, 26.0f * S + DescH + 5.0f * S + SkillBtnH + 4.0f * S);
	};

	// form section: heading, then one wide card (chosen) or two side by side, each sized to its wrapped text.
	// Once a form is chosen it shrinks to a compact card and the advanced form follows the same way under its own heading.
	const FTDFormDef* PickedForm = Tower->CanSpecialise() ? TD::Form(Type, Tower->GetForm()) : nullptr;
	const FTDFormDef* PickedAdvanced = PickedForm ? TD::AdvancedForm(Type, Tower->GetForm(), Tower->GetAdvancedForm()) : nullptr;
	const bool bAdvancedStage = PickedForm != nullptr;
	// the big card: the chosen form until there's an advanced stage, then the chosen advanced form
	const FTDFormDef* ChosenForm = bAdvancedStage ? PickedAdvanced : PickedForm;
	auto ChoiceDef = [&](int32 Index) { return bAdvancedStage ? TD::AdvancedForm(Type, Tower->GetForm(), Index) : TD::Form(Type, Index); };
	const FString AdvancedHeading = TEXT("Advanced form");
	const float CompactLineH = 17.0f * S;
	// the level needed shows on the buttons and "permanent" in the cards' tooltips
	const FString FormHeading = TEXT("Form");
	const float FormHeadingLineH = 22.0f * S;
	const float FormCardGap = 8.0f * S;
	const float FormCardW = ChosenForm ? InnerW : (InnerW - FormCardGap) * 0.5f;
	const float FormTextW = FormCardW - (ChosenForm ? 24.0f : 20.0f) * S;
	const float FormLineH = (ChosenForm ? 20.0f : 16.0f) * S;
	const float FormTextSize = ChosenForm ? SizeSmall : SizeCaption;
	const float FormNameBase = ChosenForm ? SizeHeading : SizeBody;
	const float FormNameLineH = (ChosenForm ? 28.0f : 22.0f) * S;
	auto FormNameSize = [this, FormNameBase, FormTextW](const FString& Name)
	{
		// shrink a long name a little, but wrap it rather than go below body text
		return FMath::Max(SizeSmall, FitSize(Name, FormNameBase, FormTextW));
	};
	auto FormCardH = [&](const FTDFormDef* FormDef)
	{
		const FString Name = FormDef->Name;
		const float NameH = WrappedText(Name, 0, 0, FormTextW, FLinearColor::White, FormNameSize(Name), FormNameLineH, false);
		const float LinesH = WrappedText(FormDef->Line1, 0, 0, FormTextW, FLinearColor::White, FormTextSize, FormLineH, false)
			+ WrappedText(FormDef->Line2, 0, 0, FormTextW, FLinearColor::White, FormTextSize, FormLineH, false);
		return ChosenForm
			? FMath::Max(100.0f * S, 10.0f * S + NameH + 4.0f * S + LinesH + 10.0f * S)
			: FMath::Max(100.0f * S, 6.0f * S + NameH + 2.0f * S + LinesH + 6.0f * S + SkillBtnH + 8.0f * S);
	};
	// the chosen form once the advanced stage starts: its name and what it does on one compact card
	auto CompactNameW = [&]() { return PickedForm ? MeasureText(PickedForm->Name, SizeBody).X : 0.0f; };
	auto CompactCardH = [&]()
	{
		if (!PickedForm)
		{
			return 0.0f;
		}
		const float LineW = InnerW - 20.0f * S - CompactNameW() - 8.0f * S;
		const float LinesH = LineW > 40.0f * S ? WrappedText(PickedForm->Line1, 0, 0, LineW, FLinearColor::White, SizeCaption, CompactLineH, false) : 0.0f;
		return FMath::Max(32.0f * S, LinesH + 12.0f * S);
	};
	auto ChoiceCardsH = [&]()
	{
		if (ChosenForm)
		{
			return FormCardH(ChosenForm);
		}
		float CardH = 0.0f;
		for (int32 FormIndex = 1; FormIndex <= TD::FormsPerTower; ++FormIndex)
		{
			if (const FTDFormDef* FormDef = ChoiceDef(FormIndex))
			{
				CardH = FMath::Max(CardH, FormCardH(FormDef));
			}
		}
		return CardH;
	};
	auto FormSectionHeight = [&]()
	{
		if (!Tower->CanSpecialise())
		{
			return 0.0f;
		}
		const float HeadingH = WrappedText(FormHeading, 0, 0, InnerW, PearlColor, SizeBody, FormHeadingLineH, false);
		float H = HeadingH + 6.0f * S;
		if (bAdvancedStage)
		{
			H += CompactCardH() + 6.0f * S + WrappedText(AdvancedHeading, 0, 0, InnerW, PearlColor, SizeBody, FormHeadingLineH, false) + 6.0f * S;
		}
		return H + ChoiceCardsH() + 8.0f * S;
	};

	// Stats tab text rows (special ability, on-hit effects, auras), colored by effect and wrapped to the panel
	auto Percent = [](float Fraction) { return FString::Printf(TEXT("+%d%%"), FMath::RoundToInt(Fraction * 100)); };
	const float StatLineH = 21.0f * S;
	// the info rows below the stat cards sit on their own darker card (the glass alone lets the bright floor wash them out),
	// with the text inset like the stat cards' text
	const float InfoInset = 12.0f * S;
	const float InfoW = InnerW - 2.0f * InfoInset;
	auto StatRowH = [this, InfoW, StatLineH, Line, S](const TArray<TPair<FString, FLinearColor>>& Parts)
	{
		return FMath::Max(Line, WrappedColoredText(Parts, 0, 0, InfoW, SizeField, StatLineH, false) + 6.0f * S);
	};
	TArray<TArray<TPair<FString, FLinearColor>>> StatRows;
	TArray<TPair<FString, FLinearColor>> Chips;
	if (bAttack && Tab == 0)
	{
		if (Tower->IsSupportTower())
		{
			StatRows.Add(ColorizeEffects(Tower->GetSpecialText(), FLinearColor::White));
			StatRows.Add(ColorizeEffects(Stats.AuraXpTrickle > 0.0f ? FString::Printf(TEXT("Aura gives +%.1f XP/s"), Stats.AuraXpTrickle) : FString(TEXT("Strongest aura of each kind applies")), InfoText));
		}
		else
		{
			StatRows.Add(ColorizeEffects(Tower->GetSpecialText(), InfoText));

			// what the tower has beyond its headline numbers, as chips; nothing is listed when it has none
			auto Capitalized = [](FString Str) { if (Str.Len() > 0) { Str[0] = FChar::ToUpper(Str[0]); } return Str; };
			if (Stats.Crit > 0.0f)
			{
				Chips.Add({ Stats.CritMultiplier > 2.0f ? FString::Printf(TEXT("Crit %d%% x%.1f"), FMath::RoundToInt(Stats.Crit * 100), Stats.CritMultiplier) : FString::Printf(TEXT("Crit %d%%"), FMath::RoundToInt(Stats.Crit * 100)), StatCrit });
			}
			if (Stats.ArmorPierce > 0.0f)
			{
				Chips.Add({ FString::Printf(TEXT("Armor pierce %.0f"), Stats.ArmorPierce), StatPierce });
			}
			TArray<TPair<FString, FLinearColor>> Effects;
			if (Stats.PoisonPerTick > 0.0f && Type != ETDTowerType::Lionfish) Effects.Add({ FString::Printf(TEXT("poison %.1f"), Stats.PoisonPerTick), StatDot });
			if (Stats.OnHitSlow > 0.0f) Effects.Add({ FString::Printf(TEXT("slow %d%%"), FMath::RoundToInt(Stats.OnHitSlow * 100)), StatSlow });
			if (Stats.ExtraSplash > 0.0f) Effects.Add({ FString::Printf(TEXT("splash %.2f tiles"), Stats.ExtraSplash), StatArea });
			if (Stats.ExtraChain > 0) Effects.Add({ FString::Printf(TEXT("chain +%d targets"), Stats.ExtraChain), StatArea });
			if (Stats.StunChance > 0.0f) Effects.Add({ FString::Printf(TEXT("stun %d%%"), FMath::RoundToInt(Stats.StunChance * 100)), StatStun });
			for (const TPair<FString, FLinearColor>& Effect : Effects)
			{
				Chips.Add({ Capitalized(Effect.Key) + TEXT(" on hit"), Effect.Value });
			}
			if (Tower->GetAuraRateUp() > 0.0f) Chips.Add({ FString::Printf(TEXT("Aura +%d%% speed"), FMath::RoundToInt(Tower->GetAuraRateUp() * 100)), StatRate });
			if (Tower->GetAuraDamageUp() > 0.0f) Chips.Add({ FString::Printf(TEXT("Aura +%d%% damage"), FMath::RoundToInt(Tower->GetAuraDamageUp() * 100)), StatDamage });
			if (Tower->IsLulled()) Chips.Add({ TEXT("Lulled to sleep (Gloom Angler)"), StatLoss });
			if (Tower->GetAuraDamageDown() < 0.0f) Chips.Add({ FString::Printf(TEXT("Aura %d%% damage (Shock Eel)"), FMath::RoundToInt(Tower->GetAuraDamageDown() * 100)), StatLoss });
		}
	}
	float StatRowsH = 0.0f;
	for (const TArray<TPair<FString, FLinearColor>>& Parts : StatRows)
	{
		StatRowsH += StatRowH(Parts);
	}

	// Stats tab of an attack tower: three headline cards, the special ability, the chips, a summary line with
	// More stats, and the secondary stats when that is open
	const bool bAttackStats = bAttack && Tab == 0 && !Tower->IsSupportTower();
	const float HeadCardH = 66.0f * S;
	const float ChipH = 24.0f * S;
	const float ChipGap = 6.0f * S;
	const float MetaH = 24.0f * S;
	const float MoreRowH = 22.0f * S;
	const float MoreBoxH = 9.0f * MoreRowH + 9.0f * S + 16.0f * S;	// nine rows, the divider, the padding
	auto LayoutChips = [this, &Chips, ChipH, ChipGap, S](float X0, float Y0, float Width, bool bDraw)
	{
		if (Chips.Num() == 0)
		{
			return 0.0f;
		}
		float ChipX = X0;
		float ChipY = Y0;
		for (const TPair<FString, FLinearColor>& Chip : Chips)
		{
			const float TextSize = FitSize(Chip.Key, SizeSmall, Width - 16.0f * S);
			const float CW = MeasureText(Chip.Key, TextSize).X + 16.0f * S;
			if (ChipX > X0 && ChipX + CW > X0 + Width)
			{
				ChipX = X0;
				ChipY += ChipH + ChipGap;
			}
			if (bDraw)
			{
				StatChip(ChipX, ChipY, Chip.Key, Chip.Value, Width);
			}
			ChipX += CW + ChipGap;
		}
		return ChipY + ChipH - Y0;
	};
	const float SpecialH = (bAttackStats && !Tower->GetSpecialText().IsEmpty()) ? WrappedColoredText(StatRows[0], 0, 0, InnerW, SizeField, StatLineH, false) + 8.0f * S : 0.0f;
	const float ChipsH = bAttackStats ? LayoutChips(0.0f, 0.0f, InnerW, false) : 0.0f;
	const float AttackStatsH = HeadCardH + 10.0f * S + SpecialH + (ChipsH > 0.0f ? ChipsH + 10.0f * S : 0.0f) + MetaH + (bMoreStats ? 6.0f * S + MoreBoxH : 0.0f) + 4.0f * S;

	// content height per tab
	float ContentH = 2.0f * Line;
	if (bAttack)
	{
		// attack towers: three rows of stat cards, then three field rows and the text rows; support towers: two field rows and two text rows
		const float StatsH = Tower->IsSupportTower() ? 3.0f * Line + StatRowsH : AttackStatsH;
		float SkillsH = 0.0f;
		if (Tab == 2)
		{
			for (int32 i = 0; i < TD::SkillsPerTower; ++i)
			{
				SkillsH += SkillRowH(i);
			}
			SkillsH += FormSectionHeight();
		}
		ContentH = (Tab == 0) ? StatsH : (Tab == 1 ? 3.0f * 62.0f * S : SkillsH);
	}
	const float TitleH = HeaderIcon * S + 6.0f * S;
	const float XpBlockH = 26.0f * S;	// the thin XP bar and its numbers under it
	const float TabH = 32.0f * S;
	const float HeaderH = bAttack ? TitleH + XpBlockH + TabH + 12.0f * S : TitleH;
	// the targeting priority shares the bottom row with Sell, for towers that aim at one creature
	const bool bTargeting = Tower->CanChooseTargeting() || (Tower->IsAttackTower() && Tower->GetTowerType() == ETDTowerType::Puffer && Tower->GetForm() == 2);
	const float FooterRowH = 40.0f * S;
	const float FooterH = 12.0f * S + FooterRowH;
	const FBox2D Rect(FVector2D(X, Y), FVector2D(X + PanelW, Y + Pad * 2.0f + HeaderH + ContentH + FooterH));

	// a large interface size can make the panel reach down over the dock: draw it once more at a scale that fits above it
	const float FitBottom = DockTop() - 10.0f * S;
	if (!bFittingPanel && Rect.Max.Y > FitBottom)
	{
		TGuardValue<bool> Fitting(bFittingPanel, true);
		// keep the top level with the other side panels and shrink only what hangs below it
		TGuardValue<float> Top(FittedPanelTop, Y);
		TGuardValue<float> Scale(UIScale, UIScale * FMath::Max(0.6f, (FitBottom - Y) / (float)(Rect.Max.Y - Y) * 0.98f));
		DrawTowerPanel(GameMode, PC, Tower);
		return;
	}

	FramedPanel(Rect, PanelEdge);

	float CY = Y + Pad;

	// header: name, level, XP bar
	PanelHeader(TDIcons::Tower(Type), X + Pad, CY, InnerW, Def.Name, AccentColor,
		bAttack ? FString::Printf(TEXT("Lv %d/%d"), Tower->GetLevel(), TD::MaxTowerLevel) : FString(), DimText);
	CY += TitleH;

	if (bAttack)
	{
		// a thin XP bar with its numbers under the right end
		const float BarH = 6.0f * S;
		const float Fraction = Tower->IsMaxLevel() ? 1.0f : FMath::Clamp(Tower->GetXp() / FMath::Max(1, Tower->GetXpToNext()), 0.0f, 1.0f);
		const FString XpText = Tower->IsMaxLevel() ? FString(TEXT("MAX LEVEL"))
			: FString::Printf(TEXT("XP %d / %d"), FMath::FloorToInt(Tower->GetXp()), Tower->GetXpToNext());
		Meter(FBox2D(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + BarH)), Fraction, Tower->IsMaxLevel() ? WithAlpha(PearlColor * 0.6f, 0.95f) : SRGB(2, 126, 185, 0.95f), FString());
		Text(XpText, X + Pad + InnerW - MeasureText(XpText, SizeCaption).X, CY + BarH + 10.0f * S, Tower->IsMaxLevel() ? PearlColor : DimText, SizeCaption, false, true);
		CY += XpBlockH;

		// tabs as a segmented control; unspent skill points show as a count on the Skills tab, the keys in the tooltips
		const float TabGap = 4.0f * S;
		const float TabW = (InnerW - 2.0f * TabGap) / 3.0f;
		const int32 SkillPoints = Tower->GetSkillPoints();
		RoundFill(FBox2D(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + TabH)).ExpandBy(3.0f * S), InsetColor, (RadiusButton + 3.0f) * S);
		for (int32 i = 0; i < 3; ++i)
		{
			const FBox2D TabRect(FVector2D(X + Pad + i * (TabW + TabGap), CY), FVector2D(X + Pad + i * (TabW + TabGap) + TabW, CY + TabH));
			Button(TabRect, FString(), EButton::Tab, i, i == Tab ? ActiveButton : WithAlpha(ButtonColor, 0.3f), true, i == Tab, SizeField);
			const FString TabLabel = TabNames[i];
			const float LabelW = MeasureText(TabLabel, SizeField).X;
			const FString PointsText = FString::Printf(TEXT("%d"), SkillPoints);
			const float BadgeH = 18.0f * S;
			const float BadgeW = (i == 2 && SkillPoints > 0) ? FMath::Max(BadgeH, MeasureText(PointsText, SizeCaption).X + 10.0f * S) : 0.0f;
			const float GroupW = LabelW + (BadgeW > 0.0f ? 6.0f * S + BadgeW : 0.0f);
			const float LX = FMath::RoundToFloat(TabRect.GetCenter().X - GroupW * 0.5f);
			const float MidY = TabRect.GetCenter().Y;
			Text(TabLabel, LX, MidY, i == Tab ? FLinearColor::White : DimText, SizeField, false, true);
			if (BadgeW > 0.0f)
			{
				const FBox2D Badge(FVector2D(LX + LabelW + 6.0f * S, MidY - BadgeH * 0.5f), FVector2D(LX + LabelW + 6.0f * S + BadgeW, MidY + BadgeH * 0.5f));
				RoundFill(Badge, AmberButton, BadgeH * 0.5f);
				TGuardValue<bool> Bold(bBoldText, true);
				Text(PointsText, Badge.GetCenter().X, Badge.GetCenter().Y, DarkText, SizeCaption, true, true);
			}
			if (TabRect.IsInside(MousePos) && i > 0)
			{
				const FString Key = GameMode->GetKeyName(i == 1 ? ETDBind::Items : ETDBind::Skills);
				SetTip({ { TabLabel, AccentColor }, { i == 2 && SkillPoints > 0 ? FString::Printf(TEXT("%d skill point%s to spend  [%s]"), SkillPoints, SkillPoints == 1 ? TEXT("") : TEXT("s"), *Key) : FString::Printf(TEXT("Press %s"), *Key), FLinearColor::White } });
			}
		}
		// a thin, slowly drifting wave under the tab row instead of a straight rule
		WaveStrip(X + Pad + RadiusButton * S, X + Pad + InnerW - RadiusButton * S, CY + TabH + 4.0f * S, 5.0f * S, false, WithAlpha(AccentColor, 0.22f), (float)FMath::Fmod(Now() * 0.02, 1.0));
		CY += TabH + 12.0f * S;
	}

	// tab content
	if (!bAttack)
	{
		const FString Description = Def.Description;
		Text(Description, X + Pad, CY, DimText, FitSize(Description, SizeField, InnerW));
		CY += Line;
		Text(TEXT("Walls don't level up, hold items or learn skills"), X + Pad, CY, DimText, SizeSmall);
		CY += Line;
	}
	else if (Tab == 0)
	{
		// a text row that wraps instead of running past the panel (one line takes the usual Line)
		const float IX = X + Pad + InfoInset;
		auto Row = [this, &CY, &StatRowH, IX, InfoW, StatLineH](const TArray<TPair<FString, FLinearColor>>& Parts)
		{
			WrappedColoredText(Parts, IX, CY, InfoW, SizeField, StatLineH);
			CY += StatRowH(Parts);
		};
		// the darker card behind the info rows, from the current line down by Height
		auto InfoCard = [this, X, Pad, InnerW, S](float Top, float Height)
		{
			const FBox2D Card(FVector2D(X + Pad, Top), FVector2D(X + Pad + InnerW, Top + Height));
			RoundFill(Card, InfoCardColor, RadiusButton * S);
			RoundFrame(Card, WithAlpha(PanelEdge, 0.1f), RadiusButton * S, 1.0f);
		};

		if (Tower->IsSupportTower())
		{
			InfoCard(CY, 2.0f * Line + StatRowsH + 6.0f * S);
			CY += 6.0f * S;
			Row(StatRows[0]);
			FieldRow(IX, CY, InfoW, Line, TEXT("Aura range"), FString::Printf(TEXT("%.2f tiles"), Stats.Range), TEXT("Bonus XP"), Percent(Stats.XpMult - 1.0f), StatRange, StatXp);
			FieldRow(IX, CY, InfoW, Line, TEXT("XP in waves"), FString::Printf(TEXT("%.1f/s"), TD::SupportXpRate(Type) + Stats.XpTrickle), TEXT("Pearls"), FString::Printf(TEXT("%.2f/s"), Stats.GoldTrickle), StatXp, StatPearls);
			Row(StatRows[1]);
		}
		else
		{
			// three headline cards: value on top in its stat colour, caption under it, an accent bar on the left;
			// the damage card adds the damage type as a small tag
			{
				const float CardGap = 6.0f * S;
				const float CardW = (InnerW - 2.0f * CardGap) / 3.0f;
				const FString Values[3] = {
					DamageRangeText(Tower->GetDamage(), TD::TowerDamageSpread(Type)),
					FString::Printf(TEXT("%.2f/s"), Tower->GetRate()),
					Tower->GetAuraRangeUp() > 0.0f ? FString::Printf(TEXT("%.2f +%.1f"), Tower->GetRange(), Tower->GetAuraRangeUp()) : FString::Printf(TEXT("%.2f"), Tower->GetRange()) };
				const TCHAR* const Captions[3] = { TEXT("DAMAGE"), TEXT("SPEED"), TEXT("RANGE") };
				const FLinearColor Colors[3] = { StatDamage, StatRate, StatRange };
				for (int32 i = 0; i < 3; ++i)
				{
					const float CardX = X + Pad + i * (CardW + CardGap);
					const FBox2D Card(FVector2D(CardX, CY), FVector2D(CardX + CardW, CY + HeadCardH));
					const FLinearColor& StatColor = Colors[i];
					StatCard(Card, Values[i], Captions[i], StatColor, i == 0 ? FString(TD::DamageTypeName(Def.DamageType)) : FString());
					if (Card.IsInside(MousePos))
					{
						if (i == 0)
						{
							const float Spread = TD::TowerDamageSpread(Type);
							SetTip({ { FString::Printf(TEXT("Damage per hit (%s)"), TD::DamageTypeName(Def.DamageType)), StatDamage },
								{ FString::Printf(TEXT("Each hit rolls between %s, %s on average (%s%d%%)"), *DamageRangeText(Tower->GetDamage(), Spread), *ShortNumber(Tower->GetDamage(), 1), TEXT("+/-"), FMath::RoundToInt(Spread * 100)), FLinearColor::White },
								{ TEXT("Critical hits multiply the rolled damage"), DimText } });
						}
						else if (i == 1)
						{
							TArray<TPair<FString, FLinearColor>> RateTip = { { TEXT("Attack speed"), StatRate }, { FString::Printf(TEXT("%.2f attacks per second"), Tower->GetRate()), FLinearColor::White } };
							if (Tower->IsOnWarmTile())
							{
								RateTip.Add({ FString::Printf(TEXT("Includes +%d%% from the warm vent tile"), FMath::RoundToInt(TD::WarmRateBonus * 100.0f)), DimText });
							}
							SetTip(RateTip);
						}
						else
						{
							SetTip({ { TEXT("Range"), StatRange }, { Tower->GetAuraRangeUp() > 0.0f ? FString::Printf(TEXT("%.2f tiles, including +%.1f from sonar"), Tower->GetRange(), Tower->GetAuraRangeUp()) : FString::Printf(TEXT("%.2f tiles"), Tower->GetRange()), FLinearColor::White } });
						}
					}
				}
				CY += HeadCardH + 10.0f * S;
			}

			// the special ability, then the chips
			if (SpecialH > 0.0f)
			{
				WrappedColoredText(StatRows[0], X + Pad, CY, InnerW, SizeField, StatLineH);
				CY += SpecialH;
			}
			if (ChipsH > 0.0f)
			{
				LayoutChips(X + Pad, CY, InnerW, true);
				CY += ChipsH + 10.0f * S;
			}

			// summary on the left, More stats on the right
			{
				const float MidY = CY + MetaH * 0.5f;
				const FString Summary = FString::Printf(TEXT("%s damage  \u00B7  %d kills"), *ShortNumber(Tower->GetDamageDone()), Tower->GetKills());
				const FString MoreLabel = bMoreStats ? FString(TEXT("Fewer stats")) : FString(TEXT("More stats"));
				const float MoreW = MeasureText(MoreLabel, SizeSmall).X;
				Text(Summary, X + Pad, MidY, DimText, FitSize(Summary, SizeSmall, InnerW - MoreW - 16.0f * S), false, true);
				const FBox2D MoreRect(FVector2D(X + Pad + InnerW - MoreW - 8.0f * S, CY), FVector2D(X + Pad + InnerW, CY + MetaH));
				const bool bHover = MoreRect.IsInside(MousePos);
				Text(MoreLabel, MoreRect.Max.X - MoreW, MidY, bHover ? Lighten(AccentColor, 0.3f) : AccentColor, SizeSmall, false, true);
				// underline while hovered, so it reads as a link
				if (bHover)
				{
					Fill(FBox2D(FVector2D(MoreRect.Max.X - MoreW, MidY + 9.0f * S), FVector2D(MoreRect.Max.X, MidY + 9.0f * S + FMath::Max(1.0f, S))), Lighten(AccentColor, 0.3f));
				}
				Buttons.Add({ MoreRect, EButton::MoreStats, 0, true });
				CY += MetaH;
			}

			// the secondary stats, on their own darker card
			if (bMoreStats)
			{
				CY += 6.0f * S;
				const FBox2D Box(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + MoreBoxH));
				RoundFill(Box, InfoCardColor, RadiusButton * S);
				RoundFrame(Box, WithAlpha(PanelEdge, 0.1f), RadiusButton * S, 1.0f);
				const float LX = Box.Min.X + 12.0f * S;
				const float RX = Box.Max.X - 12.0f * S;
				float RowY = Box.Min.Y + 8.0f * S;
				auto MoreRow = [this, &RowY, LX, RX, MoreRowH](const TCHAR* Label, const FString& Value, const FLinearColor& Color)
				{
					const float MidY = RowY + MoreRowH * 0.5f;
					Text(Label, LX, MidY, DimText, SizeSmall, false, true);
					Text(Value, RX - MeasureText(Value, SizeSmall).X, MidY, Color, SizeSmall, false, true);
					RowY += MoreRowH;
				};
				MoreRow(TEXT("Critical hit"), Stats.CritMultiplier > 2.0f ? FString::Printf(TEXT("%d%% (x%.1f)"), FMath::RoundToInt(Stats.Crit * 100), Stats.CritMultiplier) : FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Stats.Crit * 100)), StatCrit);
				MoreRow(TEXT("Armor pierce"), FString::Printf(TEXT("%.0f"), Stats.ArmorPierce), StatPierce);
				MoreRow(TEXT("Projectile"), Stats.ProjectileSpeed > 0.0f ? FString::Printf(TEXT("%.1f tiles/s"), Stats.ProjectileSpeed) : FString(TEXT("Instant")), FLinearColor::White);
				MoreRow(TEXT("Targets"), Tower->HitsFlying() ? FString(TEXT("All creatures")) : FString(TEXT("Crawling only")), FLinearColor::White);
				// a hairline between what the tower is and what it has done
				Fill(FBox2D(FVector2D(LX, RowY + 4.0f * S), FVector2D(RX, RowY + 4.0f * S + FMath::Max(1.0f, FMath::RoundToFloat(S)))), WithAlpha(PanelEdge, 0.15f));
				RowY += 9.0f * S;
				MoreRow(TEXT("Damage dealt"), ShortNumber(Tower->GetDamageDone()), StatDamage);
				MoreRow(TEXT("Kills"), FString::Printf(TEXT("%d"), Tower->GetKills()), FLinearColor::White);
				MoreRow(TEXT("Bonus XP"), Percent(Stats.XpMult - 1.0f), StatXp);
				MoreRow(TEXT("Bonus pearls"), Percent(Stats.BountyPct), StatPearls);
				MoreRow(TEXT("Item chance"), Percent(Stats.ItemChance), StatPearls);
				CY += MoreBoxH;
			}
		}
	}
	else if (Tab == 1)
	{
		const float TileSize = 50.0f * S;
		for (int32 SlotIndex = 0; SlotIndex < (int32)ETDItemSlot::Count; ++SlotIndex)
		{
			const ETDItemSlot Slot = (ETDItemSlot)SlotIndex;
			const FTDItem& Item = Tower->GetEquipped(Slot);
			const FBox2D TileRect(FVector2D(X + Pad, CY), FVector2D(X + Pad + TileSize, CY + TileSize));
			const float TX = X + Pad + TileSize + 10.0f * S;
			const float TextW = X + PanelW - Pad - TX;
			if (GameMode->GetRunRules().IsItemSlotLocked(Slot) && !Item.IsValid())
			{
				// Lean Reef (mutator): a greyed, locked slot
				RoundFill(TileRect, WithAlpha(InsetColor, 0.35f), RadiusTile * S);
				RoundFrame(TileRect, WithAlpha(DisabledText, 0.4f), RadiusTile * S, 1.0f);
				Padlock(TileRect.ExpandBy(-14.0f * S), DisabledText);
				const FString LockedText = FString::Printf(TEXT("%s slot locked (Lean Reef)"), TD::SlotName(Slot));
				Text(LockedText, TX, CY + TileSize * 0.5f, DisabledText, FitSize(LockedText, SizeField, TextW), false, true);
				CY += 62.0f * S;
				continue;
			}
			ItemTile(TileRect, &Item, EButton::EquippedItem, SlotIndex);

			if (Item.IsValid())
			{
				Text(Item.Name, TX, CY + 3.0f * S, TD::RarityColor(Item.Rarity) * 1.15f, FitSize(Item.Name, SizeBody, TextW));
				const FString ItemLine = FString::Printf(TEXT("%s %s"), TD::RarityName(Item.Rarity), TD::SlotName(Slot));
				Text(ItemLine, TX, CY + 27.0f * S, DimText, FitSize(ItemLine, SizeSmall, TextW));
			}
			else
			{
				Text(FString::Printf(TEXT("Empty %s slot"), TD::SlotName(Slot)), TX, CY + TileSize * 0.5f, DimText, SizeField, false, true);
				// how to fill it, on hover (the hint line under the slots is gone)
				if (FBox2D(TileRect.Min, FVector2D(X + PanelW - Pad, TileRect.Max.Y)).IsInside(MousePos))
				{
					SetTip({ { FString::Printf(TEXT("Empty %s slot"), TD::SlotName(Slot)), DimText },
						{ PC->IsStorageOpen() ? FString(TEXT("Double-click an item in storage to equip it")) : FString::Printf(TEXT("Open storage [%s] and double-click an item to equip it"), *GameMode->GetKeyName(ETDBind::Storage)), FLinearColor::White } });
				}
			}
			CY += 62.0f * S;
		}
	}
	else
	{
		const float BtnW = 110.0f * S;
		const float BtnH = SkillBtnH;
		for (int32 i = 0; i < TD::SkillsPerTower; ++i)
		{
			const FTDSkillDef* Skill = TD::Skill(Type, i);
			if (!Skill)
			{
				continue;
			}
			const int32 Rank = Tower->GetSkillRank(i);
			const float RowH = SkillRowH(i);

			// icon on a small plate, gold rimmed once learned
			const FBox2D Plate(FVector2D(X + Pad, CY + 2.0f * S), FVector2D(X + Pad + SkillIcon, CY + 2.0f * S + SkillIcon));
			// the rim grows with the rank: a dim edge until learned, then an accent rim that brightens and thickens,
			// and a pearl-gold rim with a soft glow at the top rank
			const bool bMaxRank = Rank >= TD::MaxSkillRank;
			const float RankF = TD::MaxSkillRank > 1 ? FMath::Clamp((Rank - 1) / (float)(TD::MaxSkillRank - 1), 0.0f, 1.0f) : 1.0f;
			FLinearColor Rim = WithAlpha(ButtonEdge, 0.18f);
			float RimW = 1.0f;
			if (bMaxRank)
			{
				Rim = PearlColor;
				RimW = 2.0f;
				Glow(Plate, WithAlpha(PearlColor, 0.3f), RadiusButton * S, 7.0f * S);
			}
			else if (Rank > 0)
			{
				Rim = WithAlpha(FMath::Lerp(AccentColor * 0.8f, AccentColor, RankF), FMath::Lerp(0.6f, 0.95f, RankF));
				RimW = FMath::Lerp(1.0f, 1.8f, RankF);
				Glow(Plate, WithAlpha(AccentColor, 0.06f + 0.12f * RankF), RadiusButton * S, 5.0f * S);
			}
			RoundFill(Plate, InsetColor, RadiusButton * S);
			RoundFrame(Plate, Rim, RadiusButton * S, RimW * S);
			Icon(TDIcons::Skill(Type, i), Plate.ExpandBy(-3.0f * S), Rank > 0 ? FLinearColor::White : FLinearColor(0.75f, 0.78f, 0.8f, 0.9f));
			// one small pip per rank under the plate, lit for each rank learned
			{
				const float Pip = FMath::Max(3.0f, FMath::RoundToFloat(4.0f * S));
				const float PipGap = FMath::Max(2.0f, FMath::RoundToFloat(2.5f * S));
				const float RowW = TD::MaxSkillRank * Pip + (TD::MaxSkillRank - 1) * PipGap;
				float PX = FMath::RoundToFloat(Plate.GetCenter().X - RowW * 0.5f);
				const float PY = FMath::RoundToFloat(Plate.Max.Y + 4.0f * S);
				for (int32 r = 0; r < TD::MaxSkillRank; ++r)
				{
					const FBox2D PipRect(FVector2D(PX, PY), FVector2D(PX + Pip, PY + Pip));
					const bool bLit = r < Rank;
					RoundFill(PipRect, bLit ? (bMaxRank ? PearlColor : AccentColor) : WithAlpha(ButtonEdge, 0.25f), Pip * 0.5f);
					PX += Pip + PipGap;
				}
			}

			const float TX = Plate.Max.X + 10.0f * S;
			const float TextW = X + PanelW - Pad - TX;
			const FString RankText = FString::Printf(TEXT("Rank %d of %d"), Rank, TD::MaxSkillRank);
			const float RankW = MeasureText(RankText, SizeSmall).X;
			const FString SkillName = Skill->Name;
			// name and rank share one centre line, so the smaller rank text sits level with the name
			const float TitleMidY = CY + 11.0f * S;
			Text(SkillName, TX, TitleMidY, Rank > 0 ? PearlColor : FLinearColor::White, FitSize(SkillName, SizeBody, TextW - RankW - 10.0f * S), false, true);
			Text(RankText, X + PanelW - Pad - RankW, TitleMidY, Rank > 0 ? PearlColor : DimText, SizeSmall, false, true);
			// description wrapped under the name, effect words in their stat colors
			const float DescH = WrappedColoredText(ColorizeEffects(Skill->Description, DimText), TX, CY + 26.0f * S, TextW, SizeSmall, SkillLineH);

			FString Reason;
			const bool bCanLearn = Tower->CanLearnSkill(i, &Reason);
			FString Label;
			bool bEnabled = false;
			int32 LearnCost = 0;
			if (bCanLearn)
			{
				const int32 Cost = TD::SkillCost(Type, i, Rank + 1);
				bEnabled = GameMode->GetPearls() >= Cost;
				LearnCost = Cost;
				Label = FString();
			}
			else
			{
				Label = Reason.Replace(TEXT("Requires level"), TEXT("Needs level"));
			}
			const float BtnY = CY + FMath::Max(50.0f * S, 26.0f * S + DescH + 5.0f * S);
			const FBox2D BtnRect(FVector2D(X + PanelW - Pad - BtnW, BtnY), FVector2D(X + PanelW - Pad, BtnY + BtnH));
			Button(BtnRect, Label, EButton::LearnSkill, i, GreenButton, bEnabled, false, SizeSmall);
			if (bCanLearn)
			{
				// a pearl and the cost, centred as a group
				const FString CostText = FString::Printf(TEXT("%d"), LearnCost);
				const float PearlSize = 16.0f * S;
				const float GroupW = PearlSize + 5.0f * S + MeasureText(CostText, SizeField).X;
				const FVector2D C = BtnRect.GetCenter();
				const float GX = FMath::RoundToFloat(C.X - GroupW * 0.5f);
				Icon(TDIcons::Misc(ETDMiscIcon::Pearl), FBox2D(FVector2D(GX, C.Y - PearlSize * 0.5f), FVector2D(GX + PearlSize, C.Y + PearlSize * 0.5f)), bEnabled ? FLinearColor::White : FLinearColor(0.55f, 0.55f, 0.55f, 0.8f));
				Text(CostText, GX + PearlSize + 5.0f * S, C.Y, bEnabled ? FLinearColor::White : DisabledText, SizeField, false, true);
				if (BtnRect.IsInside(MousePos))
				{
					SetTip({ { FString::Printf(TEXT("Learn %s rank %d"), *SkillName, Rank + 1), PearlColor }, { FString::Printf(TEXT("Costs %d pearls"), LearnCost), FLinearColor::White } });
				}
			}
			CY += RowH;
		}

		// specialisation: two forms side by side until one is picked, then the chosen one
		if (Tower->CanSpecialise())
		{
			// heading, wrapped if a large interface size makes it too long for one line
			CY += WrappedText(FormHeading, X + Pad, CY, InnerW, PearlColor, SizeBody, FormHeadingLineH) + 6.0f * S;

			if (bAdvancedStage)
			{
				// the chosen form, compact: its name and what it does, then the advanced form's heading
				const float CompactH = CompactCardH();
				const FBox2D Card(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + CompactH));
				const FLinearColor FormColor = TD::FormColor(Tower->GetForm());
				Glow(Card, WithAlpha(FormColor, 0.12f), RadiusButton * S, 5.0f * S);
				RoundFill(Card, InsetColor, RadiusButton * S);
				RoundFrame(Card, FormColor, RadiusButton * S, 1.5f * S);
				const float NameW = CompactNameW();
				Text(PickedForm->Name, Card.Min.X + 10.0f * S, Card.GetCenter().Y, FormColor, SizeBody, false, true);
				const float LineX = Card.Min.X + 10.0f * S + NameW + 8.0f * S;
				const float LineW = Card.Max.X - 10.0f * S - LineX;
				if (LineW > 40.0f * S)
				{
					const float LinesH = WrappedText(PickedForm->Line1, 0, 0, LineW, FLinearColor::White, SizeCaption, CompactLineH, false);
					WrappedColoredText(ColorizeEffects(PickedForm->Line1, DimText), LineX, Card.GetCenter().Y - LinesH * 0.5f, LineW, SizeCaption, CompactLineH);
				}
				if (Card.IsInside(MousePos))
				{
					SetTip({ { PickedForm->Name, PearlColor }, { PickedForm->Line1, FLinearColor::White }, { PickedForm->Line2, DimText } }, true);
				}
				CY += CompactH + 6.0f * S;
				CY += WrappedText(AdvancedHeading, X + Pad, CY, InnerW, PearlColor, SizeBody, FormHeadingLineH) + 6.0f * S;
			}

			const float CardH = ChoiceCardsH();
			if (ChosenForm)
			{
				const FBox2D Card(FVector2D(X + Pad, CY), FVector2D(X + Pad + InnerW, CY + CardH));
				const FLinearColor FormColor = TD::FormColor(Tower->GetForm());
				Glow(Card, WithAlpha(FormColor, 0.18f), RadiusButton * S, 6.0f * S);
				RoundFill(Card, InsetColor, RadiusButton * S);
				RoundFrame(Card, FormColor, RadiusButton * S, 1.5f * S);
				const float TX = Card.Min.X + 12.0f * S;
				const FString Name = ChosenForm->Name;
				float TY = CY + 10.0f * S;
				TY += WrappedText(Name, TX, TY, FormTextW, FormColor, FormNameSize(Name), FormNameLineH) + 4.0f * S;
				TY += WrappedColoredText(ColorizeEffects(ChosenForm->Line1, FLinearColor::White), TX, TY, FormTextW, FormTextSize, FormLineH);
				WrappedColoredText(ColorizeEffects(ChosenForm->Line2, DimText), TX, TY, FormTextW, FormTextSize, FormLineH);
			}
			else
			{
				FString Reason;
				const bool bCanChoose = bAdvancedStage ? Tower->CanChooseAdvancedForm(&Reason) : Tower->CanChooseForm(&Reason);
				const int32 Armed = PC->GetArmedForm();
				// the button's id: forms 1 and 2, advanced forms 11 and 12 (see ATDPlayerController::ClickForm)
				const int32 ParamBase = bAdvancedStage ? TD::AdvancedFormParam : 0;
				for (int32 FormIndex = 1; FormIndex <= TD::FormsPerTower; ++FormIndex)
				{
					const FTDFormDef* FormDef = ChoiceDef(FormIndex);
					if (!FormDef)
					{
						continue;
					}
					const float CX0 = X + Pad + (FormIndex - 1) * (FormCardW + FormCardGap);
					const FBox2D Card(FVector2D(CX0, CY), FVector2D(CX0 + FormCardW, CY + CardH));
					const bool bArmed = Armed == ParamBase + FormIndex;
					RoundFill(Card, InsetColor, RadiusButton * S);
					// advanced choices keep the form's colour
					const FLinearColor FormColor = TD::FormColor(bAdvancedStage ? Tower->GetForm() : FormIndex);
					RoundFrame(Card, bArmed ? FormColor : WithAlpha(FormColor, 0.35f), RadiusButton * S, (bArmed ? 1.5f : 1.0f) * S);
					const float TX = Card.Min.X + 10.0f * S;
					const FString Name = FormDef->Name;
					float TY = CY + 6.0f * S;
					TY += WrappedText(Name, TX, TY, FormTextW, bCanChoose ? FormColor : DimText, FormNameSize(Name), FormNameLineH) + 2.0f * S;
					TY += WrappedColoredText(ColorizeEffects(FormDef->Line1, FLinearColor::White), TX, TY, FormTextW, FormTextSize, FormLineH);
					WrappedColoredText(ColorizeEffects(FormDef->Line2, DimText), TX, TY, FormTextW, FormTextSize, FormLineH);

					// the button label must stay readable: a long "Become ..." falls back to a short label
					const FBox2D BtnRect(FVector2D(TX, Card.Max.Y - 8.0f * S - BtnH), FVector2D(Card.Max.X - 10.0f * S, Card.Max.Y - 8.0f * S));
					FString Label = !bCanChoose ? Reason : (bArmed ? FString(TEXT("Click again to confirm")) : FString::Printf(TEXT("Become %s"), FormDef->Name));
					const float LabelRoom = (float)BtnRect.GetSize().X - 14.0f * S;
					if (FitSize(Label, SizeSmall, LabelRoom) < SizeCaption)
					{
						Label = !bCanChoose ? FString(TEXT("Not yet")) : (bArmed ? FString(TEXT("Confirm")) : FString(TEXT("Choose")));
					}
					Button(BtnRect, Label, EButton::ChooseForm, ParamBase + FormIndex, bArmed ? ActiveButton : GreenButton, bCanChoose, bArmed, SizeSmall);
					if (Card.IsInside(MousePos))
					{
						SetTip({ { FormDef->Name, PearlColor }, { FormDef->Line1, FLinearColor::White }, { FormDef->Line2, DimText } }, true);
					}
				}
			}
			CY += CardH + 8.0f * S;
		}
	}

	// footer: one row with the targeting priority ([<] name [>]) on the left and Sell on the right
	// (Sell takes the whole row for towers that don't aim)
	const float RowY = Rect.Max.Y - Pad - FooterRowH;
	const FString SellKey = GameMode->GetKeyName(ETDBind::Sell);
	const int32 SellValue = GameMode->GetSellValue(Tower);
	const FString SellValueText = FString::Printf(TEXT("%d"), SellValue);
	const float PearlIcon = 16.0f * S;
	const float ValueGroupW = 8.0f * S + PearlIcon + 4.0f * S + MeasureText(SellValueText, SizeField).X;
	const float SellGroupW = MeasureText(TEXT("Sell"), SizeField).X + ValueGroupW;
	const float ConfirmGroupW = MeasureText(TEXT("Confirm"), SizeField).X + ValueGroupW;
	// as wide as its widest label, so it doesn't jump when it's armed
	const float SellW = bTargeting ? FMath::Max(SellGroupW, ConfirmGroupW) + 28.0f * S : InnerW;
	const FBox2D SellRect(FVector2D(X + Pad + InnerW - SellW, RowY), FVector2D(X + Pad + InnerW, RowY + FooterRowH));

	if (bTargeting)
	{
		const bool bChoose = Tower->CanChooseTargeting();
		const ETDTargeting Mode = Tower->GetEffectiveTargeting();
		const float SelW = InnerW - SellW - 8.0f * S;
		const float ArrowW = 30.0f * S;
		const float SelX = X + Pad;
		const FBox2D Prev(FVector2D(SelX, RowY), FVector2D(SelX + ArrowW, RowY + FooterRowH));
		const FBox2D Next(FVector2D(SelX + SelW - ArrowW, RowY), FVector2D(SelX + SelW, RowY + FooterRowH));
		const FBox2D Middle(FVector2D(Prev.Max.X + 4.0f * S, RowY), FVector2D(Next.Min.X - 4.0f * S, RowY + FooterRowH));
		Button(Prev, TEXT("<"), EButton::TargetCycle, -1, ButtonColor, bChoose, false, SizeBody);
		Button(Next, TEXT(">"), EButton::TargetCycle, 1, ButtonColor, bChoose, false, SizeBody);
		RoundFill(Middle, InsetColor, RadiusButton * S);
		// "Target:" dim, then the mode, centred together
		{
			const FString Lead = TEXT("Target: ");
			const FString ModeText = bChoose ? FString(TD::TargetingName(Mode)) : FString(TEXT("Toughest"));
			const float Room = Middle.GetSize().X - 12.0f * S;
			const float Size = FMath::Min(FitSize(Lead + ModeText, SizeField, Room), SizeField);
			const float LeadW = MeasureText(Lead, Size).X;
			const float GroupW = LeadW + MeasureText(ModeText, Size).X;
			const float LX = FMath::RoundToFloat(Middle.GetCenter().X - GroupW * 0.5f);
			Text(Lead, LX, Middle.GetCenter().Y, DimText, Size, false, true);
			Text(ModeText, LX + LeadW, Middle.GetCenter().Y, bChoose ? AccentColor : DimText, Size, false, true);
		}
		if (FBox2D(Prev.Min, Next.Max).IsInside(MousePos))
		{
			TArray<TPair<FString, FLinearColor>> Tip = { { TEXT("Targeting priority"), AccentColor } };
			if (!bChoose)
			{
				Tip.Add({ TEXT("The Deep Lobber always lobs at the toughest creature in range."), FLinearColor::White });
			}
			else
			{
				for (int32 m = 0; m < TD::TargetingCount; ++m)
				{
					const ETDTargeting Each = (ETDTargeting)m;
					Tip.Add({ FString::Printf(TEXT("%s: %s"), TD::TargetingName(Each), TD::TargetingDescription(Each)), Each == Mode ? AccentColor : DimText });
				}
				Tip.Add({ FString::Printf(TEXT("Click the arrows or press %s. New %s towers start with the last choice."), *GameMode->GetKeyName(ETDBind::Targeting), Tower->GetDef().Name), FLinearColor::White });
			}
			SetTip(Tip);
		}
	}

	// sell: the first press arms the button itself (no popup): it lights up and asks to be pressed again, for 3 seconds
	const bool bArmed = PC->GetPendingSell() == Tower;
	if (bArmed && PC->IsSellArmedByClick() && !SellRect.IsInside(MousePos))
	{
		PC->CancelSell();	// armed by a click, then the mouse moved away
	}
	const bool bShowArmed = PC->GetPendingSell() == Tower;
	FString SellBlocked;
	if (!GameMode->CanSellTower(Tower, &SellBlocked))
	{
		// Fixed Towers (mutator): no selling after the tower's own build phase
		Button(SellRect, TEXT("Can't sell"), EButton::Sell, 0, DangerButton, false, false, SizeField);
		if (SellRect.IsInside(MousePos))
		{
			SetTip({ { TEXT("Fixed Towers"), LifeColor }, { TEXT("Towers and walls can only be sold in the build phase they were bought in."), FLinearColor::White } });
		}
		return;
	}
	Button(SellRect, FString(), EButton::Sell, 0, bShowArmed ? SRGB(156, 34, 52, 0.96f) : DangerButton, true, bShowArmed, SizeField);
	if (bShowArmed)
	{
		// a coral rim over the accent highlight, so it reads as a warning
		RoundFrame(SellRect, LifeColor, RadiusButton * S, 1.5f * S);
	}
	{
		// "Sell" (or "Confirm" when armed), a pearl and the value, centred as a group
		const FVector2D C = SellRect.GetCenter();
		const TCHAR* const Lead = bShowArmed ? TEXT("Confirm") : TEXT("Sell");
		float SX = FMath::RoundToFloat(C.X - (bShowArmed ? ConfirmGroupW : SellGroupW) * 0.5f);
		SX += Text(Lead, SX, C.Y, FLinearColor::White, SizeField, false, true).X + 8.0f * S;
		Icon(TDIcons::Misc(ETDMiscIcon::Pearl), FBox2D(FVector2D(SX, C.Y - PearlIcon * 0.5f), FVector2D(SX + PearlIcon, C.Y + PearlIcon * 0.5f)));
		SX += PearlIcon + 4.0f * S;
		Text(SellValueText, SX, C.Y, PearlColor, SizeField, false, true);
	}
	if (SellRect.IsInside(MousePos))
	{
		TArray<TPair<FString, FLinearColor>> Tip = { { FString::Printf(TEXT("Sell for %d pearls  [%s]"), SellValue, *SellKey), PearlColor } };
		if (Tower->GetEquippedCount() > 0)
		{
			Tip.Add({ TEXT("Its items go to storage"), FLinearColor::White });
		}
		Tip.Add({ bShowArmed ? FString(TEXT("Press again to confirm")) : FString(TEXT("Press twice to confirm")), DimText });
		SetTip(Tip);
	}
}

void ATDHUD::DrawStorage(ATDGameMode* GameMode, ATDPlayerController* PC)
{
	const float S = UIScale;
	const float Tile = 48.0f * S;
	const float Gap = 6.0f * S;
	const float Pad = 16.0f * S;
	const int32 RowCount = FMath::DivideAndRoundUp(TD::StorageSlots, StorageColumns);
	const float GridW = StorageColumns * Tile + (StorageColumns - 1) * Gap;
	const float GridH = RowCount * Tile + (RowCount - 1) * Gap;
	const float HeaderH = 52.0f * S;
	const float FooterH = 76.0f * S;	// one hint line and one row of buttons, so the bottom padding matches the sides

	const float X = 14.0f * S;
	// below the score strip, which stays in view under the top-left cluster
	const float StripBottom = TopLeftRect.bIsValid ? TopLeftRect.Max.Y + (TopLeftGap + RunStripH + TopLeftGap) * UIScale : SideTop * S;
	const float Y = bFittingPanel ? FittedPanelTop : StripBottom;
	const FBox2D Rect(FVector2D(X, Y), FVector2D(X + GridW + Pad * 2.0f, Y + Pad * 2.0f + HeaderH + GridH + FooterH));

	// a large interface size can make the panel reach down over the dock: draw it once more at a scale that fits above it
	const float FitBottom = DockTop() - 10.0f * S;
	if (!bFittingPanel && Rect.Max.Y > FitBottom)
	{
		TGuardValue<bool> Fitting(bFittingPanel, true);
		TGuardValue<float> Top(FittedPanelTop, Y);
		TGuardValue<float> Scale(UIScale, UIScale * FMath::Max(0.6f, (FitBottom - Y) / (float)(Rect.Max.Y - Y) * 0.98f));
		DrawStorage(GameMode, PC);
		return;
	}

	FramedPanel(Rect, PanelEdge);
	StorageRect = Rect;

	const TArray<FTDItem>& Storage = GameMode->GetStorage();
	// header: title, count and a thin capacity bar
	const float TitleW = Text(TEXT("Storage"), X + Pad, Y + Pad + 16.0f * S, AccentColor, SizeHeading, false, true).X;
	const int32 Capacity = GameMode->GetStorageCapacity();	// fewer slots with Hungry Deep (cursed boon)
	Text(FString::Printf(TEXT("%d / %d"), Storage.Num(), Capacity), X + Pad + TitleW + 10.0f * S, Y + Pad + 17.0f * S, Storage.Num() > Capacity ? LifeColor : DimText, SizeSmall, false, true);
	{
		const FBox2D Track(FVector2D(X + Pad, Y + Pad + 40.0f * S), FVector2D(X + Pad + GridW, Y + Pad + 44.0f * S));
		const float Used = FMath::Clamp((float)Storage.Num() / FMath::Max(1, Capacity), 0.0f, 1.0f);
		RoundFill(Track, TrackColor, 2.0f * S);
		if (Used > 0.0f)
		{
			RoundFill(FBox2D(Track.Min, FVector2D(Track.Min.X + FMath::Max(4.0f * S, Track.GetSize().X * Used), Track.Max.Y)), Used >= 0.9f ? LifeColor : AccentColor, 2.0f * S);
		}
	}

	const float SortW = 90.0f * S;
	Button(FBox2D(FVector2D(Rect.Max.X - Pad - SortW, Y + Pad), FVector2D(Rect.Max.X - Pad, Y + Pad + 32.0f * S)), TEXT("Sort"), EButton::Sort, 0, ButtonColor, Storage.Num() > 1, false, SizeField);

	const float GX = X + Pad;
	const float GY = Y + Pad + HeaderH;
	for (int32 i = 0; i < TD::StorageSlots; ++i)
	{
		const int32 Col = i % StorageColumns;
		const int32 Row = i / StorageColumns;
		const FVector2D Min(GX + Col * (Tile + Gap), GY + Row * (Tile + Gap));
		if (i >= Capacity && !Storage.IsValidIndex(i))
		{
			// a slot Hungry Deep took away: dimmed and crossed out
			const FBox2D Lost(Min, Min + FVector2D(Tile, Tile));
			RoundFill(Lost, WithAlpha(LifeColor * 0.12f, 0.5f), RadiusTile * S);
			Text(TEXT("x"), Lost.GetCenter().X, Lost.GetCenter().Y, WithAlpha(LifeColor, 0.35f), SizeBody, true, true);
			continue;
		}
		ItemTile(FBox2D(Min, Min + FVector2D(Tile, Tile)), Storage.IsValidIndex(i) ? &Storage[i] : nullptr, EButton::StorageItem, i);
	}

	// workbench item gets a bright double frame
	const int32 Bench = PC->GetWorkbenchIndex();
	if (Bench >= 0)
	{
		const FVector2D Min(GX + (Bench % StorageColumns) * (Tile + Gap), GY + (Bench / StorageColumns) * (Tile + Gap));
		const FBox2D Picked = FBox2D(Min, Min + FVector2D(Tile, Tile)).ExpandBy(3.0f * S);
		Glow(Picked, WithAlpha(AccentColor, 0.35f), (RadiusTile + 3.0f) * S, 6.0f * S);
		RoundFrame(Picked, AccentColor, (RadiusTile + 3.0f) * S, 2.0f * S);
	}

	const bool bCanEquip = PC->GetSelectedTower() && PC->GetSelectedTower()->CanProgress();
	const FTDItem* Item = Storage.IsValidIndex(Bench) ? &Storage[Bench] : nullptr;
	const bool bCanUpgrade = Item && Item->Level < TD::MaxItemLevel;
	const bool bUnique = Item && TD::IsUnique(*Item);

	// one hint line: how to use the grid, or what the picked item's actions cost
	{
		FString Hint;
		if (Item)
		{
			Hint = FString::Printf(TEXT("Salvage +%d"), TD::SalvageValue(Item->Rarity));
			Hint += bCanUpgrade ? FString::Printf(TEXT("  \u00B7  Upgrade %d"), TD::UpgradeCost(*Item)) : FString(TEXT("  \u00B7  Max level"));
			if (!bUnique)
			{
				Hint += FString::Printf(TEXT("  \u00B7  Reroll %d"), TD::RerollCost(*Item));
			}
			Hint += TEXT(" pearls");
		}
		else
		{
			Hint = bCanEquip ? TEXT("Click to pick  \u00B7  double-click to equip  \u00B7  right-click to salvage")
				: TEXT("Click to pick  \u00B7  right-click to salvage  \u00B7  select a tower to equip");
		}
		Text(Hint, X + Pad, GY + GridH + 19.0f * S, Item ? PearlColor : DimText, FitSize(Hint, SizeSmall, GridW), false, true);
	}

	// the workbench buttons in one row: equip, salvage, upgrade, reroll, lock, and the auto-salvage setting for new drops
	{
		const float BY = GY + GridH + 36.0f * S;
		const float BH = 32.0f * S;
		const float BGap = 5.0f * S;
		const int32 BtnCount = 4;
		// the last button holds the auto-salvage dots, so it gets a little more room
		const float AutoW = (GridW - BGap * (BtnCount - 1)) / BtnCount + 12.0f * S;
		const float BW = (GridW - BGap * (BtnCount - 1) - AutoW) / (BtnCount - 1);
		auto BtnRect = [GX, BY, BH, BW, BGap](int32 Index) { return FBox2D(FVector2D(GX + Index * (BW + BGap), BY), FVector2D(GX + Index * (BW + BGap) + BW, BY + BH)); };
		const FBox2D UpRect = BtnRect(0);
		const FBox2D RerollRect = BtnRect(1);
		const FBox2D LockRect = BtnRect(2);
		const FBox2D AutoRect(FVector2D(GX + GridW - AutoW, BY), FVector2D(GX + GridW, BY + BH));

		// every label at one size (the smallest that fits all of them), centred in its button
		const FString UpgradeLabel = (Item && !bCanUpgrade) ? FString(TEXT("Max")) : FString(TEXT("Upgrade"));
		const FString RerollLabel = TEXT("Reroll");
		const FString LockLabel = (Item && Item->bLocked) ? FString(TEXT("Unlock")) : FString(TEXT("Lock"));
		float LabelSize = SizeSmall;
		for (const FString* Label : { &UpgradeLabel, &RerollLabel, &LockLabel })
		{
			LabelSize = FMath::Min(LabelSize, FitSize(*Label, SizeSmall, BW - 10.0f * S));
		}
		auto ActionButton = [this, LabelSize](const FBox2D& Box, const FString& Label, EButton Id, const FLinearColor& Base, bool bEnabled)
		{
			Button(Box, FString(), Id, 0, Base, bEnabled, false, LabelSize);
			Text(Label, Box.GetCenter().X, Box.GetCenter().Y, bEnabled ? FLinearColor::White : DisabledText, LabelSize, true, true);
		};
		ActionButton(UpRect, UpgradeLabel, EButton::ItemUpgrade, GreenButton, bCanUpgrade && GameMode->GetPearls() >= TD::UpgradeCost(*Item));
		ActionButton(RerollRect, RerollLabel, EButton::ItemReroll, ButtonColor, Item && !bUnique && GameMode->GetPearls() >= TD::RerollCost(*Item));
		ActionButton(LockRect, LockLabel, EButton::ItemLock, ButtonColor, Item != nullptr);

		const int32 Auto = GameMode->GetAutoSalvage();
		// off looks disabled (dark button, dim label) but stays clickable so it can be turned on
		Button(AutoRect, FString(), EButton::CycleAutoSalvage, 0, Auto > 0 ? ButtonColor : DisabledButton, true, Auto > 0, LabelSize);
		{
			// label plus one dot per rarity being salvaged (Common, Rare, Epic), in the rarity colour; no dots when off
			const FString AutoLabel = TEXT("Auto");
			const float Dot = 8.0f * S, DotGap = 4.0f * S, LabelGap = 6.0f * S;
			const int32 DotCount = FMath::Clamp(Auto, 0, 3);
			const float DotsW = DotCount > 0 ? LabelGap + Dot * DotCount + DotGap * (DotCount - 1) : 0.0f;
			const float MaxDotsW = LabelGap + Dot * 3.0f + DotGap * 2.0f;
			const float AutoSize = FMath::Min(LabelSize, FitSize(AutoLabel, SizeSmall, AutoRect.GetSize().X - 12.0f * S - MaxDotsW));
			const float LabelW = MeasureText(AutoLabel, AutoSize).X;
			const FVector2D C = AutoRect.GetCenter();
			const float Left = FMath::RoundToFloat(C.X - (LabelW + DotsW) * 0.5f);
			Text(AutoLabel, Left, C.Y, Auto > 0 ? FLinearColor::White : DisabledText, AutoSize, false, true);
			for (int32 r = 0; r < DotCount; ++r)
			{
				const float DX = Left + LabelW + LabelGap + r * (Dot + DotGap);
				const FBox2D DotRect(FVector2D(DX, C.Y - Dot * 0.5f), FVector2D(DX + Dot, C.Y + Dot * 0.5f));
				RoundFill(DotRect.ExpandBy(1.0f * S), FLinearColor(0.0f, 0.0f, 0.0f, 0.5f), Dot * 0.5f + 1.0f * S);
				RoundFill(DotRect, Lighten(TD::RarityColor((ETDRarity)r), 0.2f), Dot * 0.5f);
			}
		}

		// the costs and details that the short labels leave out
		if (AutoRect.IsInside(MousePos))
		{
			static const TCHAR* const AutoModes[] = { TEXT("Off"), TEXT("Common"), TEXT("Common and Rare"), TEXT("Common, Rare and Epic") };
			SetTip({ { FString::Printf(TEXT("Auto-salvage: %s"), AutoModes[FMath::Clamp(Auto, 0, 3)]), AccentColor },
				{ TEXT("Drops of the chosen rarities turn straight into pearls instead of going to storage"), FLinearColor::White },
				{ TEXT("Click to cycle: Off, Common, up to Rare, up to Epic"), DimText } });
		}
		else if (UpRect.IsInside(MousePos))
		{
			SetTip({ { Item && bCanUpgrade ? FString::Printf(TEXT("Upgrade for %d pearls"), TD::UpgradeCost(*Item)) : FString(TEXT("Upgrade")), PearlColor },
				{ Item ? FString::Printf(TEXT("+%d item levels: its bonuses grow, drawbacks stay the same (item level %d now)"), TD::ItemUpgradeLevels, Item->Level)
					: FString::Printf(TEXT("+%d item levels: its bonuses grow, drawbacks stay the same"), TD::ItemUpgradeLevels), FLinearColor::White } });
		}
		else if (RerollRect.IsInside(MousePos))
		{
			if (bUnique)
			{
				SetTip({ { TEXT("Uniques can't be rerolled"), UniqueColor }, { TEXT("A unique is one of a kind. It can still be upgraded."), FLinearColor::White } });
			}
			else
			{
				SetTip({ { Item ? FString::Printf(TEXT("Reroll for %d pearls"), TD::RerollCost(*Item)) : FString(TEXT("Reroll")), PearlColor },
					{ TEXT("Turns it into a different item of the same slot, rarity and level"), FLinearColor::White } });
			}
		}
		else if (LockRect.IsInside(MousePos))
		{
			SetTip({ { TEXT("Lock"), PearlColor }, { TEXT("A locked item can't be salvaged, and Sort leaves it in its place"), FLinearColor::White } });
		}
	}
}
