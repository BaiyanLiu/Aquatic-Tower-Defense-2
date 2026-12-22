// Aquatic Tower Defense - isometric underwater tower defense with mazing.

#pragma once

#include "CoreMinimal.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Fonts/SlateFontInfo.h"
#include "TDItems.h"

/**
 *  Colors, sizes and font helpers shared by the HUD source files.
 *  "Abyssal Glass" look: rounded, translucent deep-teal panels, bioluminescent cyan accents,
 *  pearl gold for currency and the wave call, coral for lives and danger.
 */
namespace TDHUDStyle
{
	/** Color from 8-bit sRGB values (how the palette was picked), converted to the linear color the canvas expects */
	inline FLinearColor SRGB(uint8 R, uint8 G, uint8 B, float A = 1.0f)
	{
		auto ToLinear = [](uint8 C)
		{
			const float V = C / 255.0f;
			return V <= 0.04045f ? V / 12.92f : FMath::Pow((V + 0.055f) / 1.055f, 2.4f);
		};
		return FLinearColor(ToLinear(R), ToLinear(G), ToLinear(B), A);
	}

	// Palette shift (2026-12-17, "halfway to azure"): the cool UI and environment colours (here and the water, fog, lights,
	// seabed, rocks and tower platforms in TDGameMode, TDGrid, TDBoardSurface and TDTower) were moved halfway from their hue
	// towards azure (210 deg; for hues 150-230), saturation x1.15 and value x1.075, near-greys given a faint azure tint.
	// Warm accents, Kelp, GreenButton and the Stat* colours below were left as they were.
	// surfaces (glass)
	inline const FLinearColor PanelColor = SRGB(1, 24, 41, 0.68f);	// see-through glass; text keeps its outline and shadow
	inline const FLinearColor PanelEdge = SRGB(100, 205, 255, 0.34f);
	inline const FLinearColor ModalColor = SRGB(0, 18, 32, 0.86f);
	inline const FLinearColor TipColor = SRGB(0, 17, 30, 0.9f);
	inline const FLinearColor TrackColor = SRGB(0, 6, 13, 0.7f);
	inline const FLinearColor InsetColor = SRGB(0, 10, 19, 0.45f);	// stat cards, empty tiles, segmented tracks
	inline const FLinearColor InfoCardColor = SRGB(0, 13, 24, 0.76f);	// behind rows of small text on a panel, so the floor can't wash them out
	inline const FLinearColor ShadowColor(0.0f, 0.0f, 0.0f, 0.4f);

	// buttons: dark enough that white labels stay readable (the gold call-to-action gets dark text)
	inline const FLinearColor ButtonColor = SRGB(2, 57, 99, 0.8f);
	inline const FLinearColor ActiveButton = SRGB(0, 99, 157, 0.88f);
	inline const FLinearColor GreenButton = SRGB(0, 128, 104, 0.88f);
	inline const FLinearColor SupportButton = SRGB(76, 46, 140, 0.84f);
	inline const FLinearColor AmberButton = SRGB(255, 202, 112, 0.98f);
	inline const FLinearColor DangerButton = SRGB(140, 28, 52, 0.86f);
	inline const FLinearColor DisabledButton = SRGB(11, 28, 41, 0.62f);
	inline const FLinearColor ButtonEdge = SRGB(100, 205, 255, 0.42f);
	inline const FLinearColor DisabledEdge = SRGB(134, 216, 255, 0.08f);

	// text and accents
	inline const FLinearColor AccentColor = SRGB(68, 201, 255);
	inline const FLinearColor PearlColor = SRGB(255, 217, 138);
	inline const FLinearColor LifeColor = SRGB(255, 122, 142);
	inline const FLinearColor KelpColor = SRGB(107, 242, 176);
	inline const FLinearColor VioletColor = SRGB(176, 140, 255);
	inline const FLinearColor DimText = SRGB(149, 207, 241);
	inline const FLinearColor DisabledText = SRGB(100, 128, 144);
	inline const FLinearColor InfoText = SRGB(156, 209, 255);
	inline const FLinearColor ErrorText = SRGB(255, 107, 107);
	inline const FLinearColor DarkText = SRGB(42, 23, 0);
	inline const FLinearColor UniqueColor = SRGB(255, 226, 125);	// unique legendaries' border, tag and name: a pale gold kept apart from Legendary orange

	/**
	 *  One color per kind of tower / item stat, used everywhere that stat is shown (tower cards, item tooltips,
	 *  comparisons), so the same attribute is recognizable at a glance. Bright enough to read on the dark glass.
	 */
	inline const FLinearColor StatDamage = SRGB(255, 132, 96);		// coral orange: damage, bonus damage vs kinds of creature
	inline const FLinearColor StatRate = SRGB(255, 232, 92);		// lemon: attack speed
	inline const FLinearColor StatRange = SRGB(112, 172, 255);		// cornflower: range, aura range
	inline const FLinearColor StatCrit = SRGB(255, 112, 196);		// pink: critical hits
	inline const FLinearColor StatSlow = SRGB(0, 215, 190);			// teal: slow
	inline const FLinearColor StatStun = SRGB(255, 168, 40);		// amber: stun
	inline const FLinearColor StatArea = SRGB(188, 150, 255);		// violet: splash, chain targets
	inline const FLinearColor StatDot = SRGB(150, 220, 60);			// green: poison
	inline const FLinearColor StatBleed = SRGB(215, 30, 60);		// crimson: bleed
	inline const FLinearColor StatPierce = SRGB(200, 125, 60);		// bronze: armor, armor pierce
	inline const FLinearColor StatXp = SRGB(255, 200, 255);			// pale orchid: XP gain
	inline const FLinearColor StatPearls = SRGB(255, 217, 138);		// pearl (same as PearlColor): pearls, item drop chance
	inline const FLinearColor StatLoss = SRGB(255, 112, 104);		// drawbacks and losses
	inline const FLinearColor StatGain = SRGB(120, 255, 140);		// gains in comparisons

	/** Stat color of an item effect */
	inline FLinearColor AffixColor(ETDAffix Affix)
	{
		switch (Affix)
		{
		case ETDAffix::DamagePct:
		case ETDAffix::DamageFlat:
		case ETDAffix::ArmoredDamage:
		case ETDAffix::BossDamage:
		case ETDAffix::Execute:
		case ETDAffix::AirDamage:		return StatDamage;
		case ETDAffix::RatePct:
		case ETDAffix::RetiredProjectileSpeed:	return StatRate;
		case ETDAffix::Range:
		case ETDAffix::RangePct:		return StatRange;
		case ETDAffix::Crit:
		case ETDAffix::CritDamage:		return StatCrit;
		case ETDAffix::SlowStrength:
		case ETDAffix::OnHitSlow:		return StatSlow;
		case ETDAffix::Stun:			return StatStun;
		case ETDAffix::Chain:
		case ETDAffix::Splash:			return StatArea;
		case ETDAffix::Poison:			return StatDot;
		case ETDAffix::Bleed:			return StatBleed;
		case ETDAffix::ArmorPierce:		return StatPierce;
		case ETDAffix::XpPct:
		case ETDAffix::XpTrickle:		return StatXp;
		case ETDAffix::BountyPct:
		case ETDAffix::GoldTrickle:
		case ETDAffix::ItemChance:		return StatPearls;
		default:						return FLinearColor::White;
		}
	}

	/** Stat kind of an effect word ("chain", "stuns", "poison"...): index into EffectKindColors, or INDEX_NONE for any other word */
	inline int32 EffectWordKind(const FString& InWord)
	{
		FString Word = InWord.ToLower();
		// drop punctuation around the word ("(stun", "slows,", "damage.") and a per-second suffix ("XP/s")
		while (Word.Len() > 0 && !FChar::IsAlnum(Word[0]))
		{
			Word.RightChopInline(1);
		}
		while (Word.Len() > 0 && !FChar::IsAlnum(Word[Word.Len() - 1]))
		{
			Word.LeftChopInline(1);
		}
		Word.RemoveFromEnd(TEXT("/s"));
		Word.RemoveFromStart(TEXT("already-"));
		static const TMap<FString, int32> Words = []()
		{
			TMap<FString, int32> M;
			auto Add = [&M](int32 Kind, std::initializer_list<const TCHAR*> List) { for (const TCHAR* W : List) { M.Add(W, Kind); } };
			Add(0, { TEXT("execute"), TEXT("executes") });
			// "damage": colored on its own, left plain after another effect word or in a poison / bleed phrase (see ColorizeEffects)
			Add(12, { TEXT("damage"), TEXT("damages") });
			Add(1, { TEXT("crit"), TEXT("crits"), TEXT("critical") });
			Add(2, { TEXT("range") });
			Add(3, { TEXT("faster"), TEXT("rate"), TEXT("speed"), TEXT("attacks") });
			Add(4, { TEXT("slow"), TEXT("slows"), TEXT("slowed"), TEXT("slowing"), TEXT("chill"), TEXT("chills"), TEXT("chilled"), TEXT("chilling") });
			Add(10, { TEXT("freeze"), TEXT("freezes"), TEXT("frozen"), TEXT("stun"), TEXT("stuns"), TEXT("stunned"), TEXT("stunning"), TEXT("paralyze"), TEXT("paralyzes"),
				TEXT("paralyzed"), TEXT("paralyzing"), TEXT("concussion"), TEXT("knockback"), TEXT("root"), TEXT("roots"), TEXT("rooted"), TEXT("pin"), TEXT("pins"), TEXT("pinned") });
			Add(5, { TEXT("splash"), TEXT("splashes"), TEXT("chain"), TEXT("chains"), TEXT("chained"), TEXT("chaining"), TEXT("bounce"), TEXT("bounces"),
				TEXT("blast"), TEXT("explode"), TEXT("explodes"), TEXT("explosion"), TEXT("slash"), TEXT("slashes") });
			Add(6, { TEXT("poison"), TEXT("poisons"), TEXT("poisoned"), TEXT("toxin"), TEXT("toxins"), TEXT("venom"), TEXT("venomous") });
			Add(11, { TEXT("bleed"), TEXT("bleeds"), TEXT("bleeding") });
			Add(7, { TEXT("pierce"), TEXT("pierces"), TEXT("piercing"), TEXT("armor"), TEXT("armored") });
			Add(8, { TEXT("xp"), TEXT("experience") });
			Add(9, { TEXT("pearls"), TEXT("pearl"), TEXT("bounty"), TEXT("item"), TEXT("drop"), TEXT("sell") });
			return M;
		}();
		const int32* Kind = Words.Find(Word);
		return Kind ? *Kind : INDEX_NONE;
	}

	/** Colors of the effect kinds above, in order */
	inline FLinearColor EffectKindColor(int32 Kind)
	{
		const FLinearColor Colors[] = { StatDamage, StatCrit, StatRange, StatRate, StatSlow, StatArea, StatDot, StatPierce, StatXp, StatPearls, StatStun, StatBleed };
		return (Kind >= 0 && Kind < (int32)UE_ARRAY_COUNT(Colors)) ? Colors[Kind] : FLinearColor::Transparent;
	}

	/** Stat color of an effect word in a description, or transparent for any other word */
	inline FLinearColor EffectWordColor(const FString& InWord)
	{
		return EffectKindColor(EffectWordKind(InWord));
	}

	/**
	 *  Splits a description into colored pieces so every effect reads the same way wherever it is shown
	 *  (skills, specialisations, tower stats, tooltips). Only effect words are colored, never numbers:
	 *  - Every effect word takes its effect's color: "stun", "splash", "chains", "poison", "slowed", "bleeding".
	 *  - Effect words side by side stay one piece ("attack speed"); a trailing "damage" is left out ("poison damage" colors "poison").
	 *  - "damage" on its own takes the damage color; after another effect word it stays plain. "range" is colored only as a stat ("+1 tile range").
	 *  - Drawbacks ("-15% poison damage") keep the effect's own color, so an effect always reads the same.
	 *  Punctuation next to a colored word stays in Base, as does everything else.
	 */
	inline TArray<TPair<FString, FLinearColor>> ColorizeEffects(const FString& InText, const FLinearColor& Base)
	{
		// words with their trailing spaces
		TArray<FString> Tokens;
		TArray<FString> Bare;
		for (int32 i = 0; i < InText.Len();)
		{
			int32 j = i;
			while (j < InText.Len() && InText[j] != TCHAR(' '))
			{
				++j;
			}
			int32 k = j;
			while (k < InText.Len() && InText[k] == TCHAR(' '))
			{
				++k;
			}
			Tokens.Add(InText.Mid(i, k - i));
			Bare.Add(InText.Mid(i, j - i));
			i = k;
		}
		const int32 Num = Tokens.Num();

		auto EndsPhrase = [](const FString& Word)
		{
			if (Word.IsEmpty())
			{
				return false;
			}
			const TCHAR Last = Word[Word.Len() - 1];
			return Last == TCHAR(',') || Last == TCHAR('.') || Last == TCHAR(';') || Last == TCHAR(':') || Last == TCHAR(')');
		};

		TArray<FLinearColor> Colors;
		Colors.Init(Base, Num);
		TArray<bool> bColored;
		bColored.Init(false, Num);

		const int32 DamageKind = 12;
		const int32 RangeKind = 2;
		const int32 RateKind = 3;
		// inside a "Poison: ..." / "Bleed: ..." phrase the damage belongs to the poison or bleed, so it stays plain
		bool bInDotLabel = false;
		for (int32 i = 0; i < Num; ++i)
		{
			if (i > 0 && EndsPhrase(Bare[i - 1]) && !Bare[i - 1].EndsWith(TEXT(":")))
			{
				bInDotLabel = false;
			}
			if (Bare[i].EndsWith(TEXT(":")))
			{
				const int32 LabelKind = EffectWordKind(Bare[i]);
				bInDotLabel = LabelKind == 6 || LabelKind == 11;	// poison, bleed
			}
			// "attack" counts only as part of "attack speed" ("Every 3rd attack" stays plain)
			const bool bAttackSpeed = i + 1 < Num && Bare[i].Equals(TEXT("attack"), ESearchCase::IgnoreCase) && EffectWordKind(Bare[i + 1]) == RateKind;
			const int32 Kind = bAttackSpeed ? RateKind : EffectWordKind(Bare[i]);
			if (bColored[i] || Kind == INDEX_NONE)
			{
				continue;
			}
			// "damage" on its own takes the damage color; after another effect word it stays plain ("poison damage" colors "poison")
			if (Kind == DamageKind)
			{
				// nor when the phrase says there is none ("Spread deals no hit damage"), nor in "full damage" (Trident)
				bool bNegated = i > 0 && Bare[i - 1].Equals(TEXT("full"), ESearchCase::IgnoreCase);
				for (int32 k = i - 1; k >= 0 && !EndsPhrase(Bare[k]); --k)
				{
					bNegated |= Bare[k].Equals(TEXT("no"), ESearchCase::IgnoreCase);
				}
				if (!bInDotLabel && !bNegated && !(i > 0 && bColored[i - 1] && !EndsPhrase(Bare[i - 1])))
				{
					Colors[i] = StatDamage;
					bColored[i] = true;
				}
				continue;
			}
			// "range" is a stat only after a number, "tiles" or "aura" ("+1 tile range", "aura range"), not in "in range" or "Long range"
			if (Kind == RangeKind && i > 0)
			{
				const FString Prev = Bare[i - 1].ToLower();
				bool bPrevDigit = false;
				for (TCHAR C : Prev)
				{
					bPrevDigit |= FChar::IsDigit(C) != 0;
				}
				if (!bPrevDigit && Prev != TEXT("tile") && Prev != TEXT("tiles") && Prev != TEXT("aura"))
				{
					continue;
				}
			}
			else if (Kind == RangeKind)
			{
				continue;
			}
			// effect words right after it join it ("attack speed"), but not "damage" ("poison damage" colors "poison")
			int32 Last = i;
			while (Last + 1 < Num && !EndsPhrase(Bare[Last]) && EffectWordKind(Bare[Last + 1]) != INDEX_NONE && EffectWordKind(Bare[Last + 1]) != DamageKind)
			{
				++Last;
			}
			for (int32 k = i; k <= Last; ++k)
			{
				Colors[k] = EffectKindColor(Kind);
				bColored[k] = true;
			}
		}

		// merge neighbours of the same color; punctuation and spaces around a colored word stay in the base color
		TArray<TPair<FString, FLinearColor>> Parts;
		auto Append = [&Parts](const FString& Piece, const FLinearColor& C)
		{
			if (Piece.IsEmpty())
			{
				return;
			}
			if (Parts.Num() > 0 && Parts.Last().Value.Equals(C))
			{
				Parts.Last().Key += Piece;
			}
			else
			{
				Parts.Add({ Piece, C });
			}
		};
		for (int32 i = 0; i < Num; ++i)
		{
			const FString& Token = Tokens[i];
			if (!bColored[i])
			{
				Append(Token, Base);
				continue;
			}
			int32 Start = 0;
			while (Start < Token.Len() && !FChar::IsAlnum(Token[Start]))
			{
				++Start;
			}
			int32 End = Token.Len();
			while (End > Start && !FChar::IsAlnum(Token[End - 1]))
			{
				--End;
			}
			// a word followed by another colored word keeps the space between, so "attack speed" stays one piece
			const bool bJoinNext = i + 1 < Num && bColored[i + 1] && Colors[i + 1].Equals(Colors[i]) && End == Bare[i].Len();
			Append(Token.Left(Start), Base);
			Append(Token.Mid(Start, End - Start), Colors[i]);
			Append(Token.Mid(End), bJoinNext ? Colors[i] : Base);
		}
		return Parts;
	}

	/** Text sizes (before UI scale): headings at 20 and above are bold */
	constexpr float SizeHeading = 21.0f;
	constexpr float SizeBody = 17.0f;
	constexpr float SizeField = 16.0f;
	constexpr float SizeSmall = 15.0f;
	constexpr float SizeCaption = 12.0f;
	constexpr float SizeMin = 11.0f;

	/** Corner radii (before UI scale) */
	constexpr float RadiusPanel = 16.0f;
	constexpr float RadiusButton = 10.0f;
	constexpr float RadiusTile = 8.0f;

	/** Top of the side panels, below the floating top clusters (before UI scale) */
	constexpr float SideTop = 76.0f;
	/** Height of the floating top clusters (before UI scale) */
	constexpr float TopClusterH = 52.0f;
	/** One gap round the top-left cluster (before UI scale): storage button to the pearls/lives pill, cluster to the score strip, and strip to the storage panel */
	constexpr float TopLeftGap = 8.0f;
	/** Height of the score and boons strip under the top-left cluster (before UI scale) */
	constexpr float RunStripH = 36.0f;

	constexpr double ToastDuration = 2.6;
	constexpr double FloaterDuration = 1.1;
	constexpr int32 StorageColumns = 8;

	/** Tower dock button height and panel header icon size (before UI scale) */
	constexpr float DockSlotHeight = 92.0f;
	constexpr float HeaderIcon = 40.0f;

	inline const TCHAR* const TabNames[] = { TEXT("Stats"), TEXT("Items"), TEXT("Skills") };

	inline UFont* HUDFont()
	{
		return GEngine ? GEngine->GetMediumFont() : nullptr;
	}

	/** Whole pixels, so edges stay crisp and frames keep an even thickness */
	inline FBox2D Snap(const FBox2D& Rect)
	{
		return FBox2D(FVector2D(FMath::RoundToFloat(Rect.Min.X), FMath::RoundToFloat(Rect.Min.Y)),
			FVector2D(FMath::RoundToFloat(Rect.Max.X), FMath::RoundToFloat(Rect.Max.Y)));
	}

	/**
	 *  Builds a font rasterized at the exact pixel size (crisp at any resolution), bold for headings,
	 *  with a dark outline so text stays readable over the seabed.
	 *  Weight follows the unscaled size, so the hierarchy looks the same at every resolution; bBold forces bold at any size.
	 */
	inline FSlateFontInfo MakeFont(float Size, float Scale, bool bBold = false)
	{
		const float PixelSize = Size * Scale;
		// Slate font sizes are in points at 96 DPI
		const int32 Points = FMath::Max(6, FMath::RoundToInt(PixelSize * 0.75f));
		FSlateFontInfo Info(HUDFont(), Points, (bBold || Size >= 20.0f) ? FName(TEXT("Bold")) : FName(TEXT("Regular")));
		Info.OutlineSettings.OutlineSize = FMath::Max(1, FMath::RoundToInt(PixelSize / 14.0f));
		Info.OutlineSettings.OutlineColor = FLinearColor(0.0f, 0.0f, 0.0f, 0.9f);
		return Info;
	}

	inline FLinearColor WithAlpha(FLinearColor Color, float Alpha)
	{
		Color.A = Alpha;
		return Color;
	}

	/**
	 *  Short form for big numbers so they fit panels and tooltips: 9,999 and below are shown in full
	 *  (with Decimals places), larger ones as 12.4K, 3.21M, 1.5B, 2.04T.
	 */
	inline FString ShortNumber(double Value, int32 Decimals = 0)
	{
		const double Abs = FMath::Abs(Value);
		if (Abs < 10000.0)
		{
			return Decimals >= 2 ? FString::Printf(TEXT("%.2f"), Value) : (Decimals == 1 ? FString::Printf(TEXT("%.1f"), Value) : FString::Printf(TEXT("%.0f"), Value));
		}
		static const TCHAR* const Suffixes[] = { TEXT("K"), TEXT("M"), TEXT("B"), TEXT("T") };
		double Scaled = Value / 1000.0;
		int32 Index = 0;
		while (FMath::Abs(Scaled) >= 999.5 && Index < 3)
		{
			Scaled /= 1000.0;
			++Index;
		}
		const double ScaledAbs = FMath::Abs(Scaled);
		const FString Number = ScaledAbs < 10.0 ? FString::Printf(TEXT("%.2f"), Scaled) : (ScaledAbs < 100.0 ? FString::Printf(TEXT("%.1f"), Scaled) : FString::Printf(TEXT("%.0f"), Scaled));
		return Number + Suffixes[Index];
	}

	/** A tower's per-hit damage range, "22-31" (one decimal while the top of the range is below 10) */
	inline FString DamageRangeText(float Average, float Spread)
	{
		const float Low = Average * (1.0f - Spread);
		const float High = Average * (1.0f + Spread);
		const int32 Decimals = High < 10.0f ? 1 : 0;
		if (ShortNumber(Low, Decimals) == ShortNumber(High, Decimals))
		{
			return ShortNumber(Average, Decimals);
		}
		return ShortNumber(Low, Decimals) + TEXT("-") + ShortNumber(High, Decimals);
	}

	/** Moves a color toward white (hover highlight), keeping its alpha */
	inline FLinearColor Lighten(const FLinearColor& Color, float Amount)
	{
		FLinearColor Out = FMath::Lerp(Color, FLinearColor::White, Amount);
		Out.A = Color.A;
		return Out;
	}

	/** True for light fills (the gold button) that need dark text */
	inline bool IsLightFill(const FLinearColor& Color)
	{
		return Color.GetLuminance() > 0.35f;
	}
}
