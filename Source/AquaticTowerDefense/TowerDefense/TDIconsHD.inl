// Aquatic Tower Defense - HD icon artwork (atd.DetailedIcons 2), included by TDIcons.cpp inside its anonymous namespace.
// Each subject is drawn as a few organic forms melted together (smooth unions), so limbs grow out of bodies and
// silhouettes read as one creature rather than separate shapes; detail is then painted inside those forms.

	/** Smooth union of two distances: K (icon units) is how far the blend reaches */
	float SMin(float A, float B, float K)
	{
		const float H = FMath::Max(K - FMath::Abs(A - B), 0.0f) / K;
		return FMath::Min(A, B) - H * H * K * 0.25f;
	}

	/** Smooth subtraction: carves B out of A with a rounded edge */
	float SSub(float A, float B, float K)
	{
		return -SMin(-A, B, K);
	}

	/** Mirrors a point across the vertical centre line of the icon (for symmetric creatures) */
	FV MirrorX(FV Q, float Cx = 0.5f)
	{
		return FV(Cx - FMath::Abs(Q.X - Cx), Q.Y);
	}

	/** Small shiny granules with lit tops scattered inside a shape */
	void Granules(FPainter& P, TFunctionRef<float(FV)> Inside, FV Min, FV Max, int32 Count, float R0, float R1, const FLinearColor& Dark, const FLinearColor& Lit, int32 Seed)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const FV At(FMath::Lerp(Min.X, Max.X, Rand01(Seed, i * 3)), FMath::Lerp(Min.Y, Max.Y, Rand01(Seed, i * 3 + 1)));
			if (Inside(At) > -R1)
			{
				continue;
			}
			const float R = FMath::Lerp(R0, R1, Rand01(Seed, i * 3 + 2));
			P.MCircle(At + FV(R * 0.25f, R * 0.3f), R, Dark);
			P.MCircle(At, R * 0.8f, Alpha(Lit, Lit.A * 0.6f));
			P.MCircle(At - FV(R * 0.3f, R * 0.35f), R * 0.32f, Hex(0xFFFFFF, 0.55f));
		}
	}

	/** A glossy cartoon eye: white ball, coloured iris, pupil, two catch lights. Look is the pupil offset (units of R).
	 *  Down is the way the face's chin points and Flip = -1 mirrors the catch lights, so a pair on a tilted face matches. */
	void HDEye(FPainter& P, FV C, float R, const FLinearColor& Iris, FV Look = FV(0.0f, 0.0f), float IrisScale = 0.62f, FV Down = FV(0.0f, 1.0f), float Flip = 1.0f)
	{
		const FV Right = FV(Down.Y, -Down.X) * Flip;
		P.Ball(C, R, Hex(0xF6FAFC), 0.3f);
		FClip Clip(P, [C, R](FV Q) { return SdCircle(Q, C, R); });
		const FV I = C + Look * R;
		P.MCircle(I, R * IrisScale, Iris);
		P.Mark([I, R, IrisScale](FV Q) { return FMath::Abs(SdCircle(Q, I, R * IrisScale)) - R * 0.05f; }, Alpha(Tone(Iris, 0.45f), 0.9f));
		for (int32 k = 0; k < 14; ++k)
		{
			const FV Dir = Spin(FV(1.0f, 0.0f), k * 360.0f / 14.0f);
			P.MCapsule(I + Dir * R * IrisScale * 0.5f, I + Dir * R * IrisScale * 0.9f, R * 0.025f, Alpha(Tone(Iris, 1.5f), 0.45f));
		}
		P.MCircle(I, R * IrisScale * 0.52f, Hex(0x081014));
		P.Mark([C, R, Down, Right](FV Q)
		{
			const FV L = Q - C - Down * (R * 0.55f);
			return SdEllipse(FV(FV::DotProduct(L, Right), FV::DotProduct(L, Down)), FV(0.0f, 0.0f), R * 0.9f, R * 0.4f);
		}, Hex(0x5A7080, 0.18f), R * 0.25f);
		P.MCircle(I - Right * (R * 0.22f) - Down * (R * 0.24f), R * 0.17f, Hex(0xFFFFFF, 0.95f));
		P.MCircle(I + Right * (R * 0.2f) + Down * (R * 0.2f), R * 0.07f, Hex(0xFFFFFF, 0.7f));
	}

	/**
	 *  An angry glare over an eye: a heavy lid slanting down towards the inner side (Inner = +1 or -1 in X),
	 *  with a dark lash edge, and a raised brow ridge above it angled the same way.
	 *  Down is the way the face's chin points: for a face drawn at an angle, both lids then tilt with it and stay mirrored.
	 */
	void HDAngryLid(FPainter& P, FV C, float R, float Inner, const FLinearColor& Skin, float Slant = 0.75f, float Drop = 0.05f, FV Down = FV(0.0f, 1.0f))
	{
		const FV Right(Down.Y, -Down.X);
		const auto Lid = [C, R, Inner, Slant, Drop, Down, Right](FV Q)
		{
			const FV L(FV::DotProduct(Q - C, Right), FV::DotProduct(Q - C, Down));
			// the lid edge: a line that sinks towards the inner corner
			const float Edge = (L.Y - (-R * Drop + Inner * L.X * Slant)) / FMath::Sqrt(1.0f + Slant * Slant);
			return FMath::Max(SdCircle(Q, C, R * 1.02f), Edge);
		};
		{
			FWith With(P);
			P.Look.Dome = 0.15f;
			P.Look.Spec = 0.4f;
			P.Fill(Lid, Skin);
		}
		{
			FClip Clip(P, [C, R](FV Q) { return SdCircle(Q, C, R * 1.02f); });
			P.Mark([C, R, Inner, Slant, Drop, Down, Right](FV Q)
			{
				const FV L(FV::DotProduct(Q - C, Right), FV::DotProduct(Q - C, Down));
				return FMath::Abs((L.Y - (-R * Drop + Inner * L.X * Slant)) / FMath::Sqrt(1.0f + Slant * Slant)) - R * 0.07f;
			}, Hex(0x10080A, 0.95f));
		}
		// the brow: a thick wedge over the eye, low and heavy on the inner side
		const FV In = C + Right * (Inner * R * 1.05f) - Down * (R * 0.55f), Out = C - Right * (Inner * R * 1.1f) - Down * (R * 1.45f);
		const TArray<FV> Brow = Smooth({ Out, (In + Out) * 0.5f - Down * (R * 0.12f), In });
		P.Fill([Brow, R](FV Q) { return SdRibbon(Q, Brow, R * 0.18f, R * 0.34f); }, Tone(Skin, 0.6f));
	}

	// ------------------------------------------------------------------ creatures

	void HDCrab(FPainter& P)
	{
		const FLinearColor Shell = Hex(0xEE5E24), ShellDeep = Hex(0xA8381A), ShellPale = Hex(0xFFB27A), Under = Hex(0xF6C89A);

		// ---- walking legs: three segments each, jointed, ending in a sharp dark dactyl
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			const float F = (float)Side;
			for (int32 i = 0; i < 4; ++i)
			{
				const float Y = 0.53f + i * 0.05f;
				const float Out = 0.18f - i * 0.012f;
				// front legs reach forwards, back legs trail behind
				const float Sweep = (i - 1.5f) * 0.045f;
				const FV Root(0.5f + F * 0.2f, Y);
				const FV Knee(0.5f + F * (0.2f + Out), Y - 0.075f + Sweep * 0.6f);
				const FV Ankle(0.5f + F * (0.24f + Out + 0.03f - FMath::Abs(Sweep) * 0.3f), Y + 0.04f + Sweep * 1.6f);
				const FV Tip(0.5f + F * (0.22f + Out + 0.02f - FMath::Abs(Sweep) * 0.4f), Y + 0.11f + Sweep * 2.2f);
				const auto Leg = [=](FV Q)
				{
					const float Upper = SdCapsule(Q, Root, Knee, 0.026f - i * 0.002f);
					const float Lower = SdRibbon(Q, { Knee, FMath::Lerp(Knee, Ankle, 0.5f) + FV(F * 0.006f, 0.0f), Ankle }, 0.02f, 0.016f);
					const float Claw = SdRibbon(Q, { Ankle, FMath::Lerp(Ankle, Tip, 0.5f) + FV(F * 0.008f, 0.0f), Tip }, 0.014f, 0.003f);
					return SMin(SMin(Upper, Lower, 0.012f), Claw, 0.01f);
				};
				{
					FWith With(P);
					P.Look.Dome = 0.05f;
					P.Look.Spec = 0.45f;
					P.Fill(Leg, i % 2 ? Tone(Shell, 0.92f) : Shell);
				}
				FClip Clip(P, Leg);
				// pale underside, dark joint bands, bristles and a dark claw tip
				P.MCapsule(Root + FV(0.0f, 0.012f), Knee + FV(0.0f, 0.012f), 0.012f, Alpha(Under, 0.55f));
				P.MCircle(Knee, 0.016f, Alpha(ShellDeep, 0.55f));
				P.MCircle(Ankle, 0.013f, Alpha(ShellDeep, 0.55f));
				P.MCapsule(Ankle + (Tip - Ankle) * 0.45f, Tip + (Tip - Ankle) * 0.2f, 0.016f, Hex(0x3A140A, 0.9f));
				for (int32 k = 1; k < 5; ++k)
				{
					const FV At = FMath::Lerp(Root, Knee, k / 5.0f);
					P.MCapsule(At + FV(0.0f, -0.018f), At + FV(F * 0.006f, -0.03f), 0.0022f, Hex(0x5A200C, 0.9f));
				}
			}
		}

		// ---- chelipeds: arm segments flowing into a swollen claw with a real gap between the fingers
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			const float F = (float)Side;
			auto X = [F](float U, float V) { return FV(0.5f + F * U, V); };
			const FV Shoulder = X(0.19f, 0.5f), Elbow = X(0.3f, 0.43f), Wrist = X(0.3f, 0.34f);
			const FV Palm = X(0.29f, 0.24f);
			const auto Arm = [=](FV Q)
			{
				const float Merus = SdRibbon(Q, { Shoulder, X(0.27f, 0.47f), Elbow }, 0.036f, 0.032f);
				const float Carpus = SdRibbon(Q, { Elbow, X(0.31f, 0.37f), Wrist }, 0.034f, 0.03f);
				return SMin(Merus, Carpus, 0.02f);
			};
			const auto Hand = [=](FV Q)
			{
				// the palm, tilted inwards, and two curved fingers that meet at the tips
				const FV L = Spin(Q - Palm, F * -18.0f);
				const float PalmD = SdEllipse(L, FV(0.0f, 0.0f), 0.1f, 0.105f);
				const float Fixed = SdRibbon(L, { FV(F * 0.05f, -0.06f), FV(F * 0.05f, -0.13f), FV(F * 0.012f, -0.2f) }, 0.042f, 0.009f);
				const float Dactyl = SdRibbon(L, { FV(F * -0.055f, -0.055f), FV(F * -0.075f, -0.13f), FV(F * -0.03f, -0.195f) }, 0.036f, 0.008f);
				// the gap between the fingers is cut out, so it shows whatever lies behind
				const float Gap = SdEllipse(L, FV(F * -0.008f, -0.13f), 0.026f, 0.06f);
				return SSub(SMin(PalmD, FMath::Min(Fixed, Dactyl), 0.03f), Gap, 0.01f);
			};
			{
				FWith With(P);
				P.Look.Dome = 0.08f;
				P.Look.Spec = 0.5f;
				P.Fill(Arm, Tone(Shell, 0.95f));
			}
			{
				FClip Clip(P, Arm);
				P.MCapsule(Shoulder + FV(0.0f, 0.016f), Elbow + FV(F * 0.012f, 0.012f), 0.012f, Alpha(Under, 0.5f));
				P.MCircle(Elbow, 0.022f, Alpha(ShellDeep, 0.45f));
				for (int32 k = 0; k < 4; ++k)
				{
					const FV At = FMath::Lerp(Elbow, Wrist, 0.2f + k * 0.2f) + FV(-F * 0.028f, 0.0f);
					P.MCircle(At, 0.0055f, Hex(0xFFD8B8, 0.95f));
				}
			}
			{
				FWith With(P);
				P.Look.Dome = 0.1f;
				P.Look.Spec = 0.7f;
				P.Fill(Hand, Shell);
			}
			FClip Clip(P, Hand);
			const FV Up = Spin(FV(0.0f, -1.0f), F * 18.0f);
			const FV Across = Spin(FV(F, 0.0f), F * 18.0f);
			// a pale inner face, a dark rich back, rows of tubercles, teeth along the biting edges and dark finger tips
			P.MEllipse(Palm - Across * 0.045f + Up * 0.01f, 0.05f, 0.09f, Alpha(ShellPale, 0.6f), 0.035f);
			P.MEllipse(Palm + Across * 0.065f + Up * 0.02f, 0.04f, 0.09f, Alpha(ShellDeep, 0.5f), 0.035f);
			for (int32 k = 0; k < 10; ++k)
			{
				const FV At = Palm + Across * (0.045f - (k % 3) * 0.03f) + Up * (-0.07f + k * 0.013f);
				P.MCircle(At, 0.006f, Hex(0x9A3012, 0.8f));
				P.MCircle(At - FV(0.002f, 0.002f), 0.003f, Hex(0xFFD0A8, 0.9f));
			}
			for (int32 k = 0; k < 5; ++k)
			{
				P.MCircle(Palm + Up * (0.09f + k * 0.02f) + Across * 0.024f, 0.007f, Hex(0xFFF0E0, 0.95f));
				P.MCircle(Palm + Up * (0.085f + k * 0.02f) - Across * 0.04f, 0.006f, Hex(0xFFF0E0, 0.95f));
			}
			P.MCircle(Palm + Up * 0.2f + Across * 0.012f, 0.035f, Hex(0x2E0E06, 0.92f));
			P.MCircle(Palm + Up * 0.195f - Across * 0.03f, 0.032f, Hex(0x2E0E06, 0.92f));
		}

		// ---- the carapace: broad, with toothed front edges and a gently domed back
		const auto Body = [](FV Q)
		{
			const FV M = MirrorX(Q);
			float D = SdEllipse(Q, FV(0.5f, 0.57f), 0.25f, 0.16f);
			D = SMin(D, SdEllipse(Q, FV(0.5f, 0.5f), 0.2f, 0.1f), 0.06f);
			// four teeth along each front-lateral edge
			for (int32 i = 0; i < 4; ++i)
			{
				const float A = FMath::DegreesToRadians(200.0f + i * 14.0f);
				const FV At(0.5f + FMath::Cos(A) * 0.25f, 0.55f + FMath::Sin(A) * 0.15f);
				D = SMin(D, SdCircle(M, At, 0.018f), 0.02f);
			}
			// eye sockets notch the front
			D = SSub(D, SdCircle(M, FV(0.43f, 0.405f), 0.03f), 0.015f);
			return D;
		};
		{
			FWith With(P);
			P.Look.Dome = 0.2f;
			P.Look.Spec = 0.55f;
			P.Look.Grain = 0.05f;
			P.Fill(Body, Shell);
		}
		{
			FClip Clip(P, Body);
			// rim of pale underside showing at the back, rich darker crown
			P.MEllipse(FV(0.5f, 0.73f), 0.24f, 0.06f, Alpha(Under, 0.8f), 0.03f);
			P.MEllipse(FV(0.5f, 0.5f), 0.17f, 0.07f, Alpha(ShellDeep, 0.35f), 0.05f);
			// the H-shaped grooves that divide the shell into regions
			// (arched, so the front of the shell reads as a frown rather than a smile)
			P.MLine(Smooth({ FV(0.4f, 0.56f), FV(0.45f, 0.505f), FV(0.5f, 0.49f), FV(0.55f, 0.505f), FV(0.6f, 0.56f) }), 0.004f, Alpha(ShellDeep, 0.7f));
			P.MLine(Smooth({ FV(0.401f, 0.566f), FV(0.451f, 0.511f), FV(0.5f, 0.497f), FV(0.549f, 0.511f), FV(0.599f, 0.566f) }), 0.002f, Hex(0xFFD2A8, 0.4f));
			for (const float F : { -1.0f, 1.0f })
			{
				P.MLine(Smooth({ FV(0.5f + F * 0.06f, 0.6f), FV(0.5f + F * 0.11f, 0.64f), FV(0.5f + F * 0.13f, 0.7f) }), 0.0035f, Alpha(ShellDeep, 0.55f));
				P.MLine(Smooth({ FV(0.5f + F * 0.16f, 0.5f), FV(0.5f + F * 0.18f, 0.56f), FV(0.5f + F * 0.2f, 0.6f) }), 0.003f, Alpha(ShellDeep, 0.45f));
			}
			Granules(P, Body, FV(0.26f, 0.41f), FV(0.74f, 0.72f), 70, 0.0035f, 0.007f, Alpha(ShellDeep, 0.5f), ShellPale, 401);
			Speckle(P, FV(0.25f, 0.4f), FV(0.75f, 0.73f), 120, 0.0015f, 0.0035f, Alpha(ShellDeep, 0.5f), 402);
			P.MEllipse(FV(0.42f, 0.47f), 0.1f, 0.03f, Hex(0xFFFFFF, 0.22f), 0.03f);
		}

		// ---- stalked eyes in their sockets, and small mouthparts between them
		for (const float F : { -1.0f, 1.0f })
		{
			const FV Socket(0.5f + F * 0.07f, 0.41f), Eye(0.5f + F * 0.08f, 0.355f);
			P.Capsule(Socket, Eye, 0.016f, Tone(Shell, 0.9f));
			HDEye(P, Eye, 0.036f, Hex(0x2A2016), FV(F * -0.18f, 0.22f), 0.5f);
			HDAngryLid(P, Eye, 0.036f, -F, Tone(Shell, 0.85f));
		}
		P.Ellipse(FV(0.5f, 0.425f), 0.035f, 0.016f, Hex(0xC24A22));
		P.MCapsule(FV(0.5f, 0.414f), FV(0.5f, 0.436f), 0.002f, Hex(0x5A1A08, 0.9f));
		P.MCapsule(FV(0.48f, 0.42f), FV(0.52f, 0.42f), 0.002f, Hex(0xFFC8A0, 0.6f));
	}

	/** A fin membrane between rays fanning from Root: Tips are the ray ends (in order around the fin edge) */
	void HDFin(FPainter& P, FV Root, const TArray<FV>& Tips, const FLinearColor& Membrane, const FLinearColor& Ray, float Width = 0.02f)
	{
		TArray<FV> Outline;
		Outline.Add(Root);
		for (const FV& T : Tips)
		{
			Outline.Add(T);
		}
		const TArray<FV> Shape = Smooth(Outline, true, 4);
		const auto Fin = [&Shape, Width](FV Q) { return SdPoly(Q, Shape) - Width * 0.3f; };
		{
			FWith With(P);
			P.Look.Dome = 0.04f;
			P.Look.Spec = 0.25f;
			P.Fill(Fin, Membrane);
		}
		FClip Clip(P, Fin);
		for (int32 i = 0; i < Tips.Num(); ++i)
		{
			P.MLine(Smooth({ Root, FMath::Lerp(Root, Tips[i], 0.55f) + (Tips[i] - Root).GetSafeNormal() * 0.0f, Tips[i] }), 0.0028f, Ray);
			if (i + 1 < Tips.Num())
			{
				const FV Mid = (Tips[i] + Tips[i + 1]) * 0.5f;
				P.MLine({ FMath::Lerp(Root, Mid, 0.35f), Mid }, 0.0015f, Alpha(Ray, Ray.A * 0.5f));
			}
		}
		P.Mark([&Shape](FV Q) { return FMath::Abs(SdPoly(Q, Shape) + 0.01f) - 0.006f; }, Alpha(Tone(Membrane, 1.5f), 0.35f));
	}

	void HDPiranha(FPainter& P)
	{
		const FLinearColor Silver = Hex(0xB8C4CC), Back = Hex(0x56626E), Red = Hex(0xE0402E), RedDeep = Hex(0x8E1C1C), FinC = Hex(0x8E3A34), RayC = Hex(0x3A1210, 0.8f);

		// fins behind the body: forked tail, dorsal, adipose, anal and pelvic
		HDFin(P, FV(0.26f, 0.5f), { FV(0.1f, 0.26f), FV(0.06f, 0.3f), FV(0.1f, 0.42f), FV(0.12f, 0.5f), FV(0.1f, 0.58f), FV(0.06f, 0.7f), FV(0.1f, 0.74f) }, FinC, RayC);
		HDFin(P, FV(0.47f, 0.27f), { FV(0.36f, 0.27f), FV(0.38f, 0.18f), FV(0.44f, 0.13f), FV(0.5f, 0.14f), FV(0.56f, 0.24f) }, Back, Hex(0x1E262E, 0.8f));
		HDFin(P, FV(0.4f, 0.69f), { FV(0.32f, 0.66f), FV(0.3f, 0.78f), FV(0.38f, 0.83f), FV(0.48f, 0.78f), FV(0.5f, 0.71f) }, Hex(0xC8443A), RayC);
		HDFin(P, FV(0.6f, 0.73f), { FV(0.54f, 0.74f), FV(0.55f, 0.84f), FV(0.62f, 0.85f), FV(0.66f, 0.75f) }, Hex(0xC8443A), RayC);

		// deep body with a blunt head and a heavy jutting lower jaw; the gape is carved out of it
		const TArray<FV> Outline = Smooth({ FV(0.25f, 0.5f), FV(0.32f, 0.37f), FV(0.45f, 0.26f), FV(0.6f, 0.23f), FV(0.74f, 0.27f), FV(0.85f, 0.36f), FV(0.91f, 0.46f), FV(0.95f, 0.56f), FV(0.93f, 0.63f), FV(0.82f, 0.7f), FV(0.64f, 0.75f), FV(0.46f, 0.72f), FV(0.32f, 0.62f) }, true, 6);
		// the open mouth: a wedge between the upper and lower jaw lines
		const FV UpA(0.925f, 0.5f), UpB(0.76f, 0.55f), LoA(0.96f, 0.6f), LoB(0.76f, 0.575f);
		const TArray<FV> Gape = { UpA, UpB, LoB, LoA };
		// the carved gape runs out past the snout so no sliver of body is left across the front of the mouth
		const TArray<FV> GapeCut = { UpA + (UpA - UpB) * 0.6f, UpA, UpB, LoB, LoA, LoA + (LoA - LoB) * 0.6f };
		const auto Body = [&Outline, &GapeCut](FV Q) { return SSub(SdPoly(Q, Outline), SdPoly(Q, GapeCut), 0.006f); };
		{
			FWith With(P);
			P.Look.Dome = 0.22f;
			P.Look.Spec = 0.7f;
			P.Fill(Body, Silver);
		}
		{
			FClip Clip(P, Body);
			// dark olive back fading into silver flanks, and the fiery throat and belly
			P.MEllipse(FV(0.58f, 0.22f), 0.4f, 0.13f, Back, 0.08f);
			P.MEllipse(FV(0.66f, 0.75f), 0.34f, 0.12f, Alpha(Red, 0.95f), 0.06f);
			P.MEllipse(FV(0.86f, 0.64f), 0.1f, 0.06f, Alpha(Red, 0.9f), 0.04f);
			P.MEllipse(FV(0.6f, 0.79f), 0.28f, 0.06f, Alpha(RedDeep, 0.5f), 0.04f);
			// fine scales over the flank, glitter, and a scatter of dark spots
			Scales(P, FV(0.28f, 0.32f), FV(0.74f, 0.74f), 0.026f, 0.0f, Hex(0x5E6A74, 0.35f), Hex(0xFFFFFF, 0.3f));
			Speckle(P, FV(0.3f, 0.3f), FV(0.76f, 0.7f), 60, 0.0015f, 0.004f, Hex(0xFFFFFF, 0.85f), 411);
			Speckle(P, FV(0.36f, 0.3f), FV(0.7f, 0.56f), 28, 0.004f, 0.008f, Hex(0x2A343C, 0.55f), 412);
			// lateral line
			P.MLine(Smooth({ FV(0.28f, 0.49f), FV(0.45f, 0.43f), FV(0.62f, 0.41f), FV(0.72f, 0.42f) }), 0.0025f, Hex(0x3E4A54, 0.6f));
			for (int32 i = 0; i < 18; ++i)
			{
				P.MCircle(FV(0.3f + i * 0.023f, 0.485f - FMath::Sin(i * 0.17f) * 0.07f), 0.0022f, Hex(0xE8F0F4, 0.8f));
			}
			// gill cover: a curved plate edge behind the eye, lit on its rim
			P.MArc(FV(0.6f, 0.47f), 0.15f, 0.007f, -55.0f, 62.0f, Hex(0x3A4650, 0.7f));
			P.MArc(FV(0.595f, 0.47f), 0.15f, 0.003f, -50.0f, 58.0f, Hex(0xFFFFFF, 0.5f));
			// lips along the jaw lines and a dark mouth corner
			P.MLine({ UpA + FV(0.005f, -0.012f), UpB + FV(0.0f, -0.012f) }, 0.007f, Hex(0x7A848C, 0.6f));
			P.MCircle(UpB + FV(-0.005f, 0.008f), 0.012f, Hex(0x2A0A0E, 0.8f));
			P.MEllipse(FV(0.5f, 0.32f), 0.16f, 0.03f, Hex(0xFFFFFF, 0.28f), 0.03f);
		}

		// the mouth interior and razor teeth set exactly along the jaw lines, interlocking
		{
			// the mouth interior stays inside the head's silhouette, so the open front reads as the lips' edge
			FClip Mouth(P, [&Outline](FV Q) { return SdPoly(Q, Outline) + 0.004f; });
			P.MPoly(Gape, Hex(0x3A0A12));
		}
		P.MPoly({ UpB, (UpB + LoB) * 0.5f + FV(0.03f, 0.0f), LoB }, Hex(0x1A0408));
		const int32 Count = 6;
		for (int32 i = 0; i < Count; ++i)
		{
			const float T0 = (i + 0.1f) / Count, T1 = (i + 0.9f) / Count;
			const FV A = FMath::Lerp(UpA, UpB, T0), B = FMath::Lerp(UpA, UpB, T1);
			const FV Down = FV(-(UpB - UpA).Y, (UpB - UpA).X).GetSafeNormal() * -1.0f;
			const FV TipU = (A + B) * 0.5f + FV(0.0f, 0.03f - i * 0.002f);
			P.Poly({ A + FV(0.0f, -0.004f), B + FV(0.0f, -0.004f), TipU }, Hex(0xF4F2EA));
			const float S0 = (i + 0.6f) / Count, S1 = (i + 1.4f) / Count;
			if (S1 <= 1.02f)
			{
				const FV C = FMath::Lerp(LoA, LoB, S0), D = FMath::Lerp(LoA, LoB, FMath::Min(S1, 1.0f));
				P.Poly({ C + FV(0.0f, 0.004f), D + FV(0.0f, 0.004f), (C + D) * 0.5f + FV(0.0f, -0.03f + i * 0.002f) }, Hex(0xF4F2EA));
			}
		}

		// pectoral fin on the flank
		HDFin(P, FV(0.6f, 0.58f), { FV(0.54f, 0.58f), FV(0.48f, 0.62f), FV(0.47f, 0.67f), FV(0.52f, 0.67f), FV(0.6f, 0.62f) }, Hex(0xE8665A), RayC);

		// the eye high on the head, and a heavy brow ridge that stops at the eye's edge
		const FV EyeC(0.775f, 0.38f);
		const float EyeR = 0.042f;
		P.Circle(EyeC, EyeR + 0.008f, Hex(0x3A444C));
		{
			FClip Clip(P, [EyeC, EyeR](FV Q) { return SdCircle(Q, EyeC, EyeR); });
			P.Ball(EyeC, EyeR, Hex(0xE8601A), 0.4f);
			P.Mark([EyeC, EyeR](FV Q) { return FMath::Abs(SdCircle(Q, EyeC, EyeR * 0.92f)) - EyeR * 0.08f; }, Hex(0xB83A10, 0.8f));
			P.MCircle(EyeC + FV(0.006f, 0.002f), EyeR * 0.5f, Hex(0x06090C));
			P.MCircle(EyeC + FV(-EyeR * 0.3f, -EyeR * 0.15f), EyeR * 0.16f, Hex(0xFFFFFF, 0.95f));
		}
		// a heavy lid glaring down towards the snout
		HDAngryLid(P, EyeC, EyeR, 1.0f, Hex(0x56626E), 0.8f, 0.0f);
		// nostril
		P.MCircle(FV(0.885f, 0.44f), 0.006f, Hex(0x1A2228));
	}

	/** Nearest and second-nearest distance from Q to a set of seed points (for natural plates, scales and cells) */
	void Voronoi(FV Q, const TArray<FV>& Seeds, float& OutF1, float& OutF2, int32& OutNearest)
	{
		OutF1 = OutF2 = 1e6f;
		OutNearest = 0;
		for (int32 i = 0; i < Seeds.Num(); ++i)
		{
			const float D = (Q - Seeds[i]).Size();
			if (D < OutF1)
			{
				OutF2 = OutF1;
				OutF1 = D;
				OutNearest = i;
			}
			else if (D < OutF2)
			{
				OutF2 = D;
			}
		}
	}

	/**
	 *  Paints natural plates (turtle scutes, head scales, pebbly skin) from seed points inside the current clip:
	 *  each plate gets a lit dome, concentric growth rings and optional radiating streaks, separated by dark seams.
	 */
	void Plates(FPainter& P, const TArray<FV>& Seeds, float Seam, const FLinearColor& SeamColor, const FLinearColor& Light, int32 Rings, float RingStep, const FLinearColor& Streak = FLinearColor(0, 0, 0, 0))
	{
		// soft lit centre on each plate
		P.Mark([&Seeds](FV Q) { float F1, F2; int32 N; Voronoi(Q, Seeds, F1, F2, N); return -(F2 - F1) * 0.5f + 0.012f; }, Light, 0.025f);
		if (Streak.A > 0.0f)
		{
			P.Mark([&Seeds](FV Q)
			{
				float F1, F2; int32 N; Voronoi(Q, Seeds, F1, F2, N);
				const FV D = Q - Seeds[N];
				const float A = FMath::Atan2(D.Y, D.X) * 7.0f + Rand01(N, 3) * 6.0f;
				return (0.4f - FMath::Abs(FMath::Sin(A + Noise2(Q * 30.0f) * 1.2f))) * 0.01f;
			}, Streak, 0.004f);
		}
		for (int32 k = 1; k <= Rings; ++k)
		{
			P.Mark([&Seeds, k, RingStep](FV Q)
			{
				float F1, F2; int32 N; Voronoi(Q, Seeds, F1, F2, N);
				const float Edge = (F2 - F1) * 0.5f;
				return FMath::Abs(Edge - k * RingStep) - RingStep * 0.12f;
			}, Alpha(SeamColor, SeamColor.A * 0.4f));
		}
		// seams, with a thin light lip on the upper side
		P.Mark([&Seeds, Seam](FV Q) { float F1, F2; int32 N; Voronoi(Q - FV(0.0f, Seam * 0.9f), Seeds, F1, F2, N); return (F2 - F1) * 0.5f - Seam * 0.5f; }, Hex(0xFFFFFF, 0.25f));
		P.Mark([&Seeds, Seam](FV Q) { float F1, F2; int32 N; Voronoi(Q, Seeds, F1, F2, N); return (F2 - F1) * 0.5f - Seam; }, SeamColor);
	}

	void HDTurtle(FPainter& P)
	{
		const FLinearColor Skin = Hex(0x8CA456), SkinDark = Hex(0x4E6630), SkinPale = Hex(0xE6E2A0);
		const FLinearColor ShellC = Hex(0x7A6A34), Amber = Hex(0xD8A040), SeamC = Hex(0x2E2410, 0.9f);

		// a scaled limb: fill, then irregular plate scales inside it, and a pale trailing edge
		auto Limb = [&](const TArray<FV>& Path, float R0, float R1, int32 Seed, float Scale)
		{
			const auto Shape = [&Path, R0, R1](FV Q) { return SdRibbon(Q, Path, R0, R1); };
			{
				FWith With(P);
				P.Look.Dome = 0.05f;
				P.Look.Spec = 0.35f;
				P.Fill(Shape, Skin);
			}
			FClip Clip(P, Shape);
			TArray<FV> Seeds;
			for (int32 i = 0; i < 40; ++i)
			{
				FV Pos, Tan;
				Along(Path, Rand01(Seed, i), Pos, Tan);
				Seeds.Add(Pos + FV(-Tan.Y, Tan.X) * ((Rand01(Seed + 1, i) - 0.5f) * 2.0f * R0));
			}
			Plates(P, Seeds, 0.0022f * Scale, Alpha(SkinDark, 0.85f), Hex(0xE8F0B0, 0.35f), 0, 0.01f);
			// the pale leading edge of the flipper
			TArray<FV> Edge;
			for (int32 i = 0; i <= 12; ++i)
			{
				FV Pos, Tan;
				Along(Path, i / 12.0f, Pos, Tan);
				Edge.Add(Pos - FV(-Tan.Y, Tan.X) * FMath::Lerp(R0, R1, i / 12.0f) * 0.85f);
			}
			P.MLine(Edge, 0.006f, Alpha(SkinPale, 0.6f));
		};

		// rear flippers and tail, then the big front flippers swept back in a stroke
		Limb(Smooth({ FV(0.26f, 0.34f), FV(0.18f, 0.27f), FV(0.11f, 0.26f) }), 0.045f, 0.018f, 501, 1.0f);
		Limb(Smooth({ FV(0.26f, 0.66f), FV(0.18f, 0.73f), FV(0.11f, 0.74f) }), 0.045f, 0.018f, 502, 1.0f);
		Limb(Smooth({ FV(0.2f, 0.5f), FV(0.13f, 0.5f), FV(0.08f, 0.52f) }), 0.03f, 0.006f, 503, 1.0f);
		Limb(Smooth({ FV(0.6f, 0.33f), FV(0.67f, 0.21f), FV(0.64f, 0.11f), FV(0.52f, 0.05f) }), 0.075f, 0.02f, 504, 1.0f);
		Limb(Smooth({ FV(0.6f, 0.67f), FV(0.67f, 0.79f), FV(0.64f, 0.89f), FV(0.52f, 0.95f) }), 0.075f, 0.02f, 505, 1.0f);

		// neck and head with large head scales, a hooked beak and side eyes
		const auto Head = [](FV Q) { return SMin(SdCapsule(Q, FV(0.72f, 0.5f), FV(0.82f, 0.5f), 0.055f), SdEllipse(Q, FV(0.86f, 0.5f), 0.08f, 0.066f), 0.04f); };
		{
			FWith With(P);
			P.Look.Dome = 0.12f;
			P.Look.Spec = 0.45f;
			P.Fill(Head, Skin);
		}
		{
			FClip Clip(P, Head);
			const TArray<FV> HeadSeeds = { FV(0.9f, 0.5f), FV(0.86f, 0.47f), FV(0.86f, 0.53f), FV(0.83f, 0.5f), FV(0.8f, 0.46f), FV(0.8f, 0.54f), FV(0.77f, 0.5f), FV(0.89f, 0.45f), FV(0.89f, 0.55f), FV(0.84f, 0.43f), FV(0.84f, 0.57f), FV(0.74f, 0.47f), FV(0.74f, 0.53f) };
			Plates(P, HeadSeeds, 0.003f, Alpha(SkinDark, 0.9f), Hex(0xF0F8C0, 0.35f), 0, 0.01f);
			P.MEllipse(FV(0.86f, 0.5f), 0.05f, 0.02f, Hex(0xFFFFE0, 0.18f), 0.02f);
		}
		P.Fill([](FV Q) { return SdPoly(Q, { FV(0.925f, 0.47f), FV(0.965f, 0.5f), FV(0.925f, 0.53f) }) - 0.006f; }, Hex(0x5A5030));
		for (const float F : { -1.0f, 1.0f })
		{
			const FV Eye(0.875f, 0.5f + F * 0.052f);
			P.Ball(Eye, 0.016f, Hex(0x2A1A10), 0.8f);
			P.MCircle(Eye + FV(-0.004f, -0.004f), 0.004f, White);
		}

		// the carapace: an egg-shaped dome with a serrated margin of small scutes
		const auto Shell = [](FV Q)
		{
			const float Wave = FMath::Sin(FMath::Atan2(Q.Y - 0.5f, Q.X - 0.45f) * 13.0f) * 0.004f;
			return SdEllipse(Q, FV(0.45f, 0.5f), 0.3f, 0.25f) + Wave;
		};
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.6f;
			P.Fill(Shell, ShellC);
		}
		{
			FClip Clip(P, Shell);
			TArray<FV> Seeds = { FV(0.25f, 0.5f), FV(0.36f, 0.5f), FV(0.47f, 0.5f), FV(0.58f, 0.5f), FV(0.68f, 0.5f) };
			for (int32 i = 0; i < 4; ++i)
			{
				const float X = 0.3f + i * 0.115f;
				const float Y = 0.14f - FMath::Abs(i - 1.5f) * 0.02f;
				Seeds.Add(FV(X, 0.5f - Y));
				Seeds.Add(FV(X, 0.5f + Y));
			}
			for (int32 i = 0; i < 26; ++i)
			{
				const float A = FMath::DegreesToRadians(i * 360.0f / 26.0f);
				Seeds.Add(FV(0.45f + FMath::Cos(A) * 0.29f, 0.5f + FMath::Sin(A) * 0.24f));
			}
			P.MEllipse(FV(0.45f, 0.5f), 0.22f, 0.17f, Alpha(Hex(0x9A8440), 0.6f), 0.08f);
			Plates(P, Seeds, 0.0035f, SeamC, Hex(0xF0D890, 0.3f), 4, 0.011f, Alpha(Amber, 0.35f));
			Speckle(P, FV(0.15f, 0.25f), FV(0.75f, 0.75f), 80, 0.002f, 0.005f, Hex(0x2E2410, 0.45f), 506);
			// algae fuzz and a barnacle hitchhiker on the back edge
			P.MEllipse(FV(0.24f, 0.62f), 0.06f, 0.035f, Hex(0x5E9A48, 0.55f), 0.03f);
			P.Ball(FV(0.28f, 0.66f), 0.016f, Hex(0xE8E2D0), 0.2f);
			P.MCircle(FV(0.28f, 0.66f), 0.006f, Hex(0x3A3028));
			P.MEllipse(FV(0.4f, 0.36f), 0.14f, 0.04f, Hex(0xFFFFFF, 0.2f), 0.04f);
		}
	}

	/** A forked lightning arc from A to B with a side branch, glowing */
	void HDLightning(FPainter& P, FV A, FV B, int32 Seed, float W = 0.005f, const FLinearColor& Glow = Hex(0xE8C820))
	{
		TArray<FV> Main;
		const FV D = B - A, N(-D.Y, D.X);
		for (int32 i = 0; i <= 6; ++i)
		{
			const float T = i / 6.0f;
			Main.Add(A + D * T + N * ((i == 0 || i == 6) ? 0.0f : (Rand01(Seed, i) - 0.5f) * 0.35f));
		}
		const FV Fork = Main[3], ForkEnd = Fork + Spin(D * 0.4f, Rand01(Seed, 9) > 0.5f ? 35.0f : -35.0f);
		const TArray<FV> Branch = { Fork, (Fork + ForkEnd) * 0.5f + N * 0.08f, ForkEnd };
		for (const TArray<FV>* L : { (const TArray<FV>*)&Main, &Branch })
		{
			const float Wd = L == &Main ? W : W * 0.6f;
			P.Glow([L, Wd](FV Q) { return SdPolyline(Q, *L, Wd); }, Glow, 0.04f, 0.7f);
			P.MLine(*L, Wd, Hex(0xFFF6C0));
			P.MLine(*L, Wd * 0.4f, Hex(0xFFFFFF));
		}
	}

	void HDManta(FPainter& P)
	{
		const FLinearColor Back = Hex(0x262E3E), BackLight = Hex(0x3E4A62), Belly = Hex(0xE4ECF2);
		// whip tail
		const TArray<FV> Tail = Smooth({ FV(0.5f, 0.66f), FV(0.52f, 0.8f), FV(0.49f, 0.9f), FV(0.46f, 0.98f) });
		P.Ribbon(Tail, 0.016f, 0.004f, Hex(0x1C2230));
		// broad wings sweeping back to pointed tips, the pale underside catching light along the trailing edge
		const TArray<FV> Wings = Smooth({ FV(0.5f, 0.2f), FV(0.62f, 0.24f), FV(0.78f, 0.33f), FV(0.92f, 0.44f), FV(0.99f, 0.53f), FV(0.88f, 0.55f), FV(0.72f, 0.56f), FV(0.6f, 0.62f), FV(0.5f, 0.7f), FV(0.4f, 0.62f), FV(0.28f, 0.56f), FV(0.12f, 0.55f), FV(0.01f, 0.53f), FV(0.08f, 0.44f), FV(0.22f, 0.33f), FV(0.38f, 0.24f) }, true, 5);
		P.Fill([&Wings](FV Q) { return SdPoly(Q - FV(0.0f, 0.014f), Wings); }, Belly);
		const auto Body = [&Wings](FV Q) { return SdPoly(Q, Wings); };
		{
			FWith With(P);
			P.Look.Dome = 0.12f;
			P.Look.Spec = 0.55f;
			P.Fill(Body, Back);
		}
		{
			FClip Clip(P, Body);
			// raised body ridge, white shoulder chevrons, wing muscles and a starry skin speckle
			P.MEllipse(FV(0.5f, 0.45f), 0.13f, 0.22f, Alpha(BackLight, 0.85f), 0.07f);
			const TArray<FV> Chevron = Smooth({ FV(0.57f, 0.29f), FV(0.68f, 0.3f), FV(0.8f, 0.37f), FV(0.66f, 0.38f), FV(0.58f, 0.36f) }, true, 4);
			for (const float F : { -1.0f, 1.0f })
			{
				P.Mark([F, &Chevron](FV Q) { return SdPoly(MirrorX(Q) * FV(-1.0f, 1.0f) + FV(1.0f, 0.0f), Chevron); }, Hex(0xE8F0F6, 0.9f), 0.008f);
				for (int32 i = 0; i < 5; ++i)
				{
					P.MLine(Smooth({ FV(0.5f + F * 0.12f, 0.36f + i * 0.04f), FV(0.5f + F * (0.25f + i * 0.02f), 0.4f + i * 0.035f), FV(0.5f + F * (0.38f + i * 0.02f), 0.47f + i * 0.02f) }), 0.003f, Hex(0x56688A, 0.45f));
				}
			}
			Speckle(P, FV(0.02f, 0.2f), FV(0.98f, 0.7f), 150, 0.0015f, 0.004f, Hex(0xB8C8E0, 0.5f), 601);
			Speckle(P, FV(0.15f, 0.3f), FV(0.85f, 0.6f), 40, 0.004f, 0.009f, Hex(0x0E121C, 0.6f), 602);
			P.MLine(Smooth({ FV(0.5f, 0.3f), FV(0.5f, 0.5f), FV(0.5f, 0.68f) }), 0.004f, Hex(0x7A8CB0, 0.6f));
			P.MLine(Smooth({ FV(0.3f, 0.32f), FV(0.18f, 0.39f), FV(0.06f, 0.48f) }), 0.006f, Hex(0xFFFFFF, 0.16f));
			P.MLine(Smooth({ FV(0.7f, 0.32f), FV(0.82f, 0.39f), FV(0.94f, 0.48f) }), 0.006f, Hex(0xFFFFFF, 0.16f));
		}
		// cephalic fins curled forward like horns, with the wide mouth between them
		for (const float F : { -1.0f, 1.0f })
		{
			const TArray<FV> Horn = Smooth({ FV(0.5f + F * 0.07f, 0.25f), FV(0.5f + F * 0.1f, 0.17f), FV(0.5f + F * 0.085f, 0.09f), FV(0.5f + F * 0.06f, 0.06f) });
			{
				FWith With(P);
				P.Look.Dome = 10.0f;
				P.Look.Spec = 0.4f;
				P.Ribbon(Horn, 0.028f, 0.012f, Hex(0x323C52));
			}
			FClip Clip(P, [&Horn](FV Q) { return SdRibbon(Q, Horn, 0.028f, 0.012f); });
			for (int32 k = 1; k < 6; ++k)
			{
				FV Pos, Tan;
				Along(Horn, k / 6.0f, Pos, Tan);
				P.MCapsule(Pos - FV(-Tan.Y, Tan.X) * 0.025f, Pos + FV(-Tan.Y, Tan.X) * 0.025f, 0.002f, Hex(0x141A26, 0.8f));
			}
		}
		P.Fill([](FV Q) { return SdEllipse(Q, FV(0.5f, 0.215f), 0.06f, 0.016f); }, Hex(0xD8E2EA));
		P.MEllipse(FV(0.5f, 0.218f), 0.045f, 0.006f, Hex(0x141A26));
		for (const float F : { -1.0f, 1.0f })
		{
			const FV Eye(0.5f + F * 0.085f, 0.27f);
			P.Ball(Eye, 0.02f, Hex(0x3A2A1A), 0.8f);
			P.MCircle(Eye + FV(-0.005f, -0.006f), 0.005f, White);
		}
	}

	void HDKraken(FPainter& P)
	{
		const FLinearColor Skin = Hex(0x9A48C4), SkinDeep = Hex(0x5A1E88), SkinPale = Hex(0xE2A8F2), Sucker = Hex(0xF2D0F8);
		// eight arms flowing out of the head as one melted form, curling at the tips
		TArray<TArray<FV>> Arms;
		Arms.Add(Smooth({ FV(0.4f, 0.55f), FV(0.22f, 0.56f), FV(0.08f, 0.47f), FV(0.07f, 0.36f), FV(0.15f, 0.31f), FV(0.2f, 0.37f) }, false, 6));
		Arms.Add(Smooth({ FV(0.42f, 0.6f), FV(0.24f, 0.7f), FV(0.1f, 0.76f), FV(0.06f, 0.86f), FV(0.14f, 0.9f), FV(0.18f, 0.84f) }, false, 6));
		Arms.Add(Smooth({ FV(0.45f, 0.63f), FV(0.36f, 0.78f), FV(0.28f, 0.88f), FV(0.3f, 0.97f), FV(0.37f, 0.95f) }, false, 6));
		Arms.Add(Smooth({ FV(0.48f, 0.65f), FV(0.46f, 0.8f), FV(0.44f, 0.92f), FV(0.4f, 0.98f) }, false, 6));
		for (int32 i = 0; i < 4; ++i)
		{
			TArray<FV> M;
			for (const FV& Pt : Arms[i])
			{
				M.Add(FV(1.0f - Pt.X, Pt.Y));
			}
			Arms.Add(M);
		}
		const float R0 = 0.07f, R1 = 0.014f;
		const auto Mantle = [](FV Q)
		{
			float D = SdEllipse(Q, FV(0.5f, 0.3f), 0.24f, 0.27f);
			D = SMin(D, SdEllipse(Q, FV(0.5f, 0.52f), 0.19f, 0.13f), 0.08f);
			return D;
		};
		const auto Whole = [&Arms, R0, R1, &Mantle](FV Q)
		{
			float D = Mantle(Q);
			for (const TArray<FV>& A : Arms)
			{
				D = SMin(D, SdRibbon(Q, A, R0, R1), 0.05f);
			}
			return D;
		};
		{
			FWith With(P);
			P.Look.Dome = 0.16f;
			P.Look.Spec = 0.55f;
			P.Fill(Whole, Skin);
		}
		{
			FClip Clip(P, Whole);
			// darker arms underneath, suckers along the inside of each curl, skin texture everywhere
			P.MEllipse(FV(0.5f, 0.8f), 0.5f, 0.25f, Alpha(SkinDeep, 0.35f), 0.15f);
			for (int32 a = 0; a < Arms.Num(); ++a)
			{
				const float Side = a < 4 ? 1.0f : -1.0f;
				for (int32 k = 2; k < 16; ++k)
				{
					FV Pos, Tan;
					const float T = k / 16.0f;
					Along(Arms[a], T, Pos, Tan);
					const float R = FMath::Lerp(R0, R1, T);
					const FV N = FV(-Tan.Y, Tan.X) * Side;
					const FV C = Pos + N * R * 0.55f;
					const float Sr = R * 0.32f;
					P.MCircle(C + FV(Sr * 0.2f, Sr * 0.25f), Sr * 1.1f, Alpha(SkinDeep, 0.6f));
					P.MCircle(C, Sr, Sucker);
					P.MCircle(C + FV(Sr * 0.1f, Sr * 0.15f), Sr * 0.45f, Hex(0xA05AB8));
					P.MCircle(C - FV(Sr * 0.35f, Sr * 0.35f), Sr * 0.25f, Hex(0xFFFFFF, 0.7f));
				}
				// a lit ridge down the top of each arm
				TArray<FV> Ridge;
				for (int32 k = 0; k <= 14; ++k)
				{
					FV Pos, Tan;
					Along(Arms[a], k / 14.0f, Pos, Tan);
					Ridge.Add(Pos - FV(-Tan.Y, Tan.X) * Side * FMath::Lerp(R0, R1, k / 14.0f) * 0.35f);
				}
				P.MLine(Ridge, 0.004f, Alpha(SkinPale, 0.35f));
			}
			// mottled mantle with raised papillae and branching veins
			Speckle(P, FV(0.26f, 0.03f), FV(0.74f, 0.62f), 140, 0.003f, 0.009f, Alpha(SkinDeep, 0.45f), 611);
			Granules(P, Mantle, FV(0.27f, 0.05f), FV(0.73f, 0.5f), 45, 0.005f, 0.011f, Alpha(SkinDeep, 0.6f), SkinPale, 612);
			for (const float F : { -1.0f, 1.0f })
			{
				P.MLine(Smooth({ FV(0.5f + F * 0.04f, 0.07f), FV(0.5f + F * 0.1f, 0.14f), FV(0.5f + F * 0.12f, 0.24f) }), 0.003f, Alpha(SkinDeep, 0.55f));
				P.MLine(Smooth({ FV(0.5f + F * 0.1f, 0.14f), FV(0.5f + F * 0.17f, 0.18f) }), 0.0025f, Alpha(SkinDeep, 0.5f));
			}
			P.MEllipse(FV(0.42f, 0.13f), 0.1f, 0.05f, Hex(0xFFFFFF, 0.3f), 0.05f);
		}
		// heavy-lidded eyes with horizontal slit pupils, set in raised sockets
		for (const float F : { -1.0f, 1.0f })
		{
			const FV Eye(0.5f + F * 0.115f, 0.42f);
			P.Fill([Eye](FV Q) { return SdEllipse(Q, Eye, 0.085f, 0.076f); }, Tone(Skin, 0.85f));
			{
				FClip Clip(P, [Eye](FV Q) { return SdEllipse(Q, Eye, 0.07f, 0.062f); });
				P.Ball(Eye, 0.07f, Hex(0xFFD040), 0.4f);
				for (int32 k = 0; k < 18; ++k)
				{
					const FV Dir = Spin(FV(1.0f, 0.0f), k * 20.0f);
					P.MCapsule(Eye + Dir * 0.02f, Eye + Dir * 0.055f, 0.002f, Hex(0xC07A10, 0.5f));
				}
				P.MCapsule(Eye - FV(0.036f, -0.006f), Eye + FV(0.036f, 0.006f), 0.013f, Hex(0x08060C));
				// the upper lid scowls down at the inner corner
				P.Fill([Eye, F](FV Q) { const FV L = Q - Eye; return L.Y - (-0.045f - F * L.X * 0.6f); }, Tone(Skin, 0.75f));
				P.MCircle(Eye + FV(-0.02f, 0.012f), 0.008f, Hex(0xFFFFFF, 0.9f));
			}
		}
		// siphon on the side, and the hard beak peeking from the arm web
		P.Fill([](FV Q) { return SdPoly(Q, { FV(0.483f, 0.575f), FV(0.517f, 0.575f), FV(0.5f, 0.605f) }) - 0.004f; }, Hex(0x3A2A40));
		P.MLine({ FV(0.49f, 0.575f), FV(0.5f, 0.6f) }, 0.002f, Hex(0x8A7A90, 0.8f));
	}

	void HDSeaStar(FPainter& P)
	{
		const FLinearColor Orange = Hex(0xF07A3A), Deep = Hex(0xA8401E), Pale = Hex(0xFFD2A0), Spine = Hex(0xFFF0D8);
		const FV Mid(0.5f, 0.52f);
		// five arms, each gently curved and a little different, melted into the central disc
		TArray<TArray<FV>> Arms;
		for (int32 i = 0; i < 5; ++i)
		{
			const float A = -90.0f + i * 72.0f + (Rand01(701, i) - 0.5f) * 10.0f;
			const float Bend = (Rand01(702, i) - 0.5f) * 30.0f;
			const float Len = 0.4f + Rand01(703, i) * 0.05f;
			Arms.Add(Smooth({ Mid, Mid + Spin(FV(Len * 0.5f, 0.0f), A + Bend * 0.3f), Mid + Spin(FV(Len, 0.0f), A + Bend) }, false, 6));
		}
		const auto Body = [&Arms, Mid](FV Q)
		{
			float D = SdCircle(Q, Mid, 0.1f);
			for (const TArray<FV>& A : Arms)
			{
				D = SMin(D, SdRibbon(Q, A, 0.1f, 0.022f), 0.06f);
			}
			return D;
		};
		{
			FWith With(P);
			P.Look.Dome = 0.1f;
			P.Look.Spec = 0.35f;
			P.Look.Grain = 0.05f;
			P.Fill(Body, Orange);
		}
		FClip Clip(P, Body);
		// a darker reticulated net between the plates, and rows of white-tipped spines down every arm
		TArray<FV> Seeds;
		for (int32 a = 0; a < 5; ++a)
		{
			for (int32 k = 0; k < 22; ++k)
			{
				FV Pos, Tan;
				const float T = 0.12f + k * 0.04f;
				Along(Arms[a], T, Pos, Tan);
				const float W = FMath::Lerp(0.07f, 0.012f, T);
				Seeds.Add(Pos + FV(-Tan.Y, Tan.X) * W * ((k % 3) - 1.0f) * 0.75f);
			}
		}
		for (int32 k = 0; k < 10; ++k)
		{
			Seeds.Add(Mid + Spin(FV(0.06f, 0.0f), k * 36.0f));
		}
		P.MEllipse(Mid, 0.12f, 0.12f, Alpha(Deep, 0.25f), 0.08f);
		Plates(P, Seeds, 0.006f, Alpha(Deep, 0.75f), Alpha(Pale, 0.3f), 0, 0.01f);
		for (const FV& S : Seeds)
		{
			if (Body(S) > -0.012f)
			{
				continue;
			}
			P.MCircle(S + FV(0.003f, 0.004f), 0.009f, Alpha(Deep, 0.55f));
			P.MCircle(S, 0.0075f, Spine);
			P.MCircle(S - FV(0.002f, 0.0025f), 0.003f, Hex(0xFFFFFF));
		}
		// the edge of every arm is fringed with small spines, and the tips curl up showing the tube feet groove
		for (int32 a = 0; a < 5; ++a)
		{
			for (int32 k = 0; k < 18; ++k)
			{
				FV Pos, Tan;
				const float T = 0.15f + k * 0.047f;
				Along(Arms[a], T, Pos, Tan);
				const float W = FMath::Lerp(0.1f, 0.022f, T) * 0.92f;
				for (const float S : { -1.0f, 1.0f })
				{
					P.MCircle(Pos + FV(-Tan.Y, Tan.X) * W * S, 0.0045f, Alpha(Pale, 0.9f));
				}
			}
			FV Pos, Tan;
			Along(Arms[a], 0.97f, Pos, Tan);
			P.MCircle(Pos, 0.012f, Hex(0xFFB080, 0.9f));
		}
		Speckle(P, FV(0.05f, 0.08f), FV(0.95f, 0.98f), 160, 0.0015f, 0.0035f, Alpha(Deep, 0.5f), 704);
		// the central disc: a ring of plates and the yellow sieve plate (madreporite)
		P.Mark([Mid](FV Q) { return FMath::Abs(SdCircle(Q, Mid, 0.055f)) - 0.004f; }, Alpha(Deep, 0.5f));
		P.Ball(Mid + FV(0.04f, 0.045f), 0.017f, Hex(0xFFC830), 0.3f);
		for (int32 k = 0; k < 5; ++k)
		{
			P.MLine({ Mid + FV(0.028f, 0.04f + k * 0.005f), Mid + FV(0.052f, 0.038f + k * 0.006f) }, 0.0012f, Hex(0x8A5A10, 0.9f));
		}
		P.MEllipse(Mid + FV(-0.08f, -0.12f), 0.1f, 0.04f, Hex(0xFFFFFF, 0.18f), 0.05f);
	}

	void HDCuttlefish(FPainter& P)
	{
		const FLinearColor Mantle = Hex(0xC8945E), Stripe = Hex(0x4E2E16), Pale = Hex(0xF6E4C4), FinC = Hex(0xF0DCC0);
		// arms bunched forward: eight short tapering arms melted into the head, two curling slightly apart
		TArray<TArray<FV>> Arms;
		for (int32 i = 0; i < 6; ++i)
		{
			const float Y = 0.44f + i * 0.026f;
			const float Spread = (Y - 0.505f) * 1.4f;
			Arms.Add(Smooth({ FV(0.7f, 0.5f + Spread * 0.2f), FV(0.82f, Y + Spread * 0.4f), FV(0.9f, Y + Spread * 0.9f + (i % 2 ? 0.012f : -0.012f)), FV(0.96f, Y + Spread * 1.3f) }, false, 5));
		}
		const auto Head = [&Arms](FV Q)
		{
			float D = SdEllipse(Q, FV(0.71f, 0.5f), 0.08f, 0.075f);
			for (const TArray<FV>& A : Arms)
			{
				D = SMin(D, SdRibbon(Q, A, 0.024f, 0.006f), 0.025f);
			}
			return D;
		};
		// the rippling fin that skirts the whole mantle, see-through and lined
		const auto Fin = [](FV Q)
		{
			const float A = FMath::Atan2((Q.Y - 0.5f) / 0.25f, (Q.X - 0.42f) / 0.36f);
			return SdEllipse(Q, FV(0.42f, 0.5f), 0.36f, 0.25f) + FMath::Sin(A * 14.0f) * 0.008f;
		};
		{
			FWith With(P);
			P.Look.Dome = 0.03f;
			P.Look.Spec = 0.3f;
			P.Fill(Fin, Alpha(FinC, 0.92f));
		}
		{
			FClip Clip(P, Fin);
			for (int32 k = 0; k < 60; ++k)
			{
				const FV Dir = Spin(FV(1.0f, 0.0f), k * 6.0f);
				P.MLine({ FV(0.42f, 0.5f) + FV(Dir.X * 0.28f, Dir.Y * 0.18f), FV(0.42f, 0.5f) + FV(Dir.X * 0.37f, Dir.Y * 0.26f) }, 0.0016f, Hex(0xB89A70, 0.55f));
			}
			P.Mark([](FV Q) { return FMath::Abs(SdEllipse(Q, FV(0.42f, 0.5f), 0.345f, 0.235f)) - 0.004f; }, Hex(0x7AD0E8, 0.55f));
		}
		{
			FWith With(P);
			P.Look.Dome = 0.1f;
			P.Look.Spec = 0.4f;
			P.Fill(Head, Tone(Mantle, 1.05f));
		}
		{
			FClip Clip(P, Head);
			for (const TArray<FV>& A : Arms)
			{
				for (int32 k = 2; k < 9; ++k)
				{
					FV Pos, Tan;
					Along(A, k / 9.0f, Pos, Tan);
					P.MCircle(Pos + FV(-Tan.Y, Tan.X) * 0.006f, FMath::Lerp(0.006f, 0.0025f, k / 9.0f), Hex(0xFFEAD8, 0.85f));
				}
			}
			Speckle(P, FV(0.63f, 0.42f), FV(0.97f, 0.6f), 60, 0.0015f, 0.004f, Alpha(Stripe, 0.6f), 711);
		}
		// the mantle with its zebra display bands, a pale fringe and shifting chromatophores
		const auto Body = [](FV Q) { return SdEllipse(Q, FV(0.42f, 0.5f), 0.3f, 0.185f); };
		{
			FWith With(P);
			P.Look.Dome = 0.2f;
			P.Look.Spec = 0.45f;
			P.Fill(Body, Mantle);
		}
		{
			FClip Clip(P, Body);
			P.MEllipse(FV(0.42f, 0.66f), 0.3f, 0.08f, Alpha(Pale, 0.85f), 0.04f);
			for (int32 i = 0; i < 9; ++i)
			{
				const float X = 0.16f + i * 0.055f;
				const float W = 0.009f + (i % 2) * 0.004f;
				P.MLine(Smooth({ FV(X + 0.02f, 0.32f), FV(X - 0.004f, 0.38f), FV(X + 0.012f, 0.45f), FV(X - 0.006f, 0.53f) }), W, Alpha(Stripe, 0.9f));
			}
			Speckle(P, FV(0.12f, 0.32f), FV(0.72f, 0.66f), 160, 0.0015f, 0.005f, Alpha(Stripe, 0.5f), 712);
			Speckle(P, FV(0.12f, 0.5f), FV(0.72f, 0.66f), 40, 0.003f, 0.007f, Hex(0xFFFFFF, 0.45f), 713);
			P.MEllipse(FV(0.42f, 0.55f), 0.24f, 0.05f, Hex(0x8AD8E8, 0.16f), 0.04f);
			P.MEllipse(FV(0.36f, 0.37f), 0.16f, 0.03f, Hex(0xFFFFFF, 0.3f), 0.03f);
		}
		// the eye: a W-shaped pupil under a hooded lid
		const FV Eye(0.66f, 0.44f);
		P.Fill([Eye](FV Q) { return SdEllipse(Q, Eye, 0.05f, 0.045f); }, Tone(Mantle, 0.9f));
		{
			FClip Clip(P, [Eye](FV Q) { return SdEllipse(Q, Eye, 0.04f, 0.036f); });
			P.Ball(Eye, 0.04f, Hex(0xE8D8A8), 0.4f);
			Speckle(P, Eye - FV(0.04f, 0.04f), Eye + FV(0.04f, 0.04f), 16, 0.002f, 0.004f, Hex(0xA87A40, 0.7f), 714);
			P.MLine({ Eye + FV(-0.028f, -0.008f), Eye + FV(-0.014f, 0.012f), Eye + FV(0.0f, -0.004f), Eye + FV(0.014f, 0.012f), Eye + FV(0.028f, -0.008f) }, 0.0075f, Hex(0x08060A));
			P.MEllipse(Eye + FV(0.0f, -0.036f), 0.05f, 0.016f, Tone(Mantle, 0.8f));
			P.MCircle(Eye + FV(-0.014f, -0.012f), 0.006f, Hex(0xFFFFFF, 0.9f));
		}
	}

	void HDShockEel(FPainter& P)
	{
		const FLinearColor Body = Hex(0x2AA8A4), Dark = Hex(0x14605E), Belly = Hex(0xA8E8D8), Band = Hex(0xFFE24A);
		const TArray<FV> Path = Smooth({ FV(0.06f, 0.86f), FV(0.2f, 0.72f), FV(0.4f, 0.78f), FV(0.58f, 0.64f), FV(0.52f, 0.46f), FV(0.32f, 0.44f), FV(0.3f, 0.3f), FV(0.46f, 0.22f), FV(0.64f, 0.24f) }, false, 8);
		const float R0 = 0.035f, R1 = 0.075f;
		// the long rippling fin along the belly
		TArray<FV> FinEdge;
		for (int32 i = 0; i <= 60; ++i)
		{
			FV Pos, Tan;
			const float T = i / 60.0f;
			Along(Path, T, Pos, Tan);
			const FV N(-Tan.Y, Tan.X);
			FinEdge.Add(Pos + N * (FMath::Lerp(R0, R1, T) + 0.025f + FMath::Sin(i * 1.3f) * 0.006f) * (T < 0.85f ? 1.0f : 0.0f));
		}
		P.Glow([&Path, R0, R1](FV Q) { return SdRibbon(Q, Path, R0, R1); }, Hex(0x20B8C0), 0.07f, 0.35f);
		const auto Eel = [&Path, R0, R1](FV Q) { return SdRibbon(Q, Path, R0, R1); };
		{
			FWith With(P);
			P.Look.Dome = 10.0f;
			P.Look.Spec = 0.6f;
			P.Fill(Eel, Body);
		}
		{
			FClip Clip(P, Eel);
			TArray<FV> BellyLine, BackLine;
			for (int32 i = 0; i <= 50; ++i)
			{
				FV Pos, Tan;
				const float T = i / 50.0f;
				Along(Path, T, Pos, Tan);
				const FV N(-Tan.Y, Tan.X);
				const float R = FMath::Lerp(R0, R1, T);
				BellyLine.Add(Pos + N * R * 0.75f);
				BackLine.Add(Pos - N * R * 0.7f);
			}
			P.MLine(BellyLine, 0.016f, Alpha(Belly, 0.7f));
			P.MLine(BackLine, 0.014f, Alpha(Dark, 0.7f));
			// glowing electric organ bands: each band is a row of cells lit from within
			for (int32 i = 1; i < 14; ++i)
			{
				FV Pos, Tan;
				const float T = i / 14.0f;
				Along(Path, T, Pos, Tan);
				const FV N(-Tan.Y, Tan.X);
				const float R = FMath::Lerp(R0, R1, T);
				P.Glow([Pos, N, R](FV Q) { return SdCapsule(Q, Pos - N * R, Pos + N * R, 0.008f); }, Hex(0xE8C820), 0.03f, 0.7f);
				P.MCapsule(Pos - N * R, Pos + N * R, 0.009f, Band);
				for (int32 k = -3; k <= 3; ++k)
				{
					P.MCircle(Pos + N * (R * k / 3.5f), 0.004f, Hex(0xFFFFE8));
				}
			}
			Speckle(P, FV(0.04f, 0.18f), FV(0.66f, 0.9f), 140, 0.0015f, 0.004f, Alpha(Dark, 0.6f), 721);
			for (int32 i = 0; i < 40; ++i)
			{
				FV Pos, Tan;
				Along(Path, i / 40.0f, Pos, Tan);
				P.MCircle(Pos + FV(-Tan.Y, Tan.X) * 0.004f, 0.0022f, Hex(0xD8FFF8, 0.8f));
			}
		}
		// the broad flat head with a wide grin of small teeth and beady eyes
		FV HeadPos, HeadTan;
		Along(Path, 1.0f, HeadPos, HeadTan);
		{
			FNest Place(P, HeadPos + HeadTan * 0.07f, 1.45f, FMath::RadiansToDegrees(FMath::Atan2(HeadTan.Y, HeadTan.X)));
			const auto Head = [](FV Q) { return SMin(SdEllipse(Q, FV(-0.02f, 0.0f), 0.1f, 0.075f), SdEllipse(Q, FV(0.07f, 0.01f), 0.07f, 0.05f), 0.04f); };
			{
				FWith With(P);
				P.Look.Dome = 0.12f;
				P.Look.Spec = 0.6f;
				P.Fill(Head, Body);
			}
			FClip Clip(P, Head);
			P.MEllipse(FV(0.02f, 0.05f), 0.11f, 0.03f, Alpha(Belly, 0.8f), 0.02f);
			P.MEllipse(FV(0.0f, -0.05f), 0.1f, 0.03f, Alpha(Dark, 0.6f), 0.03f);
			// the mouth line with tiny teeth
			const TArray<FV> Mouth = Smooth({ FV(0.13f, 0.022f), FV(0.07f, 0.03f), FV(0.0f, 0.05f) });
			P.MLine(Mouth, 0.006f, Hex(0x0A2A2A));
			for (int32 k = 0; k < 6; ++k)
			{
				FV Pos, Tan;
				Along(Mouth, (k + 0.5f) / 6.0f, Pos, Tan);
				P.MPoly({ Pos + FV(-0.006f, -0.002f), Pos + FV(0.006f, -0.002f), Pos + FV(0.0f, 0.014f) }, Hex(0xF4F8F0));
			}
			Speckle(P, FV(-0.1f, -0.07f), FV(0.13f, 0.06f), 40, 0.0015f, 0.004f, Alpha(Dark, 0.6f), 722);
			for (int32 k = 0; k < 5; ++k)
			{
				P.MCircle(FV(-0.06f + k * 0.03f, -0.018f + FMath::Abs(k - 2) * 0.003f), 0.004f, Hex(0x0A3A3A, 0.8f));
			}
			HDEye(P, FV(0.05f, -0.03f), 0.02f, Band, FV(0.3f, 0.1f), 0.7f);
			HDAngryLid(P, FV(0.05f, -0.03f), 0.02f, 1.0f, Tone(Body, 0.7f), 0.8f, 0.0f);
		}
		// sparks crackling off the body
		HDLightning(P, FV(0.62f, 0.62f), FV(0.86f, 0.52f), 731);
		HDLightning(P, FV(0.2f, 0.66f), FV(0.08f, 0.5f), 732);
		HDLightning(P, FV(0.36f, 0.24f), FV(0.3f, 0.06f), 733, 0.004f);
	}

	/** A fang from Base to Tip, thick at the root */
	void HDFang(FPainter& P, FV Base, FV Tip, float R)
	{
		const FV N = FV(-(Tip - Base).Y, (Tip - Base).X).GetSafeNormal() * R;
		// painted flat, ivory with one shaded side: a shape this small is all bevel when it's lit, and looks like chrome
		const FV Rim = N.GetSafeNormal() * 0.006f, Over = (Tip - Base).GetSafeNormal() * 0.012f;
		P.MPoly({ Base - N - Rim, Base + N + Rim, Tip + Over }, Hex(0x3A1018, 0.85f));
		P.MPoly({ Base - N, Base + N, Tip }, Hex(0xFFFBEA));
		P.MPoly({ Base + N * 0.2f, Base + N, Tip }, Hex(0xD9CDB0));
	}

	void HDHorseshoeCrab(FPainter& P)
	{
		const FLinearColor Shell = Hex(0xA8823C), Deep = Hex(0x4E3818), Pale = Hex(0xE8C880);
		// seen from above, crawling down to the left: tail spike, toothed rear shield, then the great front shield over both
		const FV Dir = FV(-0.55f, 0.6f).GetSafeNormal(), Side(-Dir.Y, Dir.X);
		const FV Front(0.4f, 0.57f);
		auto At = [=](float Along, float Across) { return Front + Dir * Along + Side * Across; };
		{
			const TArray<FV> Tail = Smooth({ At(-0.38f, 0.0f), At(-0.55f, 0.012f), At(-0.74f, -0.01f) });
			P.Fill([&Tail](FV Q) { return SdRibbon(Q, Tail, 0.03f, 0.004f); }, Tone(Shell, 0.75f));
		}
		for (int32 k = 0; k < 5; ++k)
		{
			for (const float F : { -1.0f, 1.0f })
			{
				P.Capsule(At(-0.2f - k * 0.045f, F * (0.19f - k * 0.02f)), At(-0.27f - k * 0.045f, F * (0.245f - k * 0.022f)), 0.009f, Pale);
			}
		}
		const TArray<FV> RearPts = Smooth({ At(-0.08f, -0.2f), At(-0.24f, -0.21f), At(-0.4f, -0.09f), At(-0.43f, 0.0f), At(-0.4f, 0.09f), At(-0.24f, 0.21f), At(-0.08f, 0.2f) }, true, 5);
		const auto Rear = [&RearPts](FV Q) { return SdPoly(Q, RearPts); };
		const TArray<FV> ShieldPts = Smooth({ At(0.3f, 0.0f), At(0.25f, -0.18f), At(0.08f, -0.31f), At(-0.12f, -0.32f), At(-0.24f, -0.3f), At(-0.13f, -0.2f), At(-0.11f, 0.0f), At(-0.13f, 0.2f), At(-0.24f, 0.3f), At(-0.12f, 0.32f), At(0.08f, 0.31f), At(0.25f, 0.18f) }, true, 5);
		const auto Shield = [&ShieldPts](FV Q) { return SdPoly(Q, ShieldPts); };
		{
			FWith With(P);
			P.Look.Dome = 0.16f;
			P.Look.Spec = 0.5f;
			P.Look.Grain = 0.05f;
			P.Fill(Rear, Tone(Shell, 0.85f));
		}
		{
			FClip Clip(P, Rear);
			for (int32 k = 0; k < 4; ++k)
			{
				P.MEllipse(At(-0.17f - k * 0.06f, 0.0f), 0.016f - k * 0.002f, 0.016f - k * 0.002f, Alpha(Pale, 0.55f), 0.006f);	// blunt spines down the ridge
			}
			for (int32 k = 0; k < 5; ++k)
			{
				for (const float F : { -1.0f, 1.0f })
				{
					P.MCircle(At(-0.16f - k * 0.05f, F * 0.075f), 0.011f, Alpha(Deep, 0.8f));
				}
			}
			Speckle(P, FV(0.3f, 0.1f), FV(0.95f, 0.75f), 80, 0.002f, 0.005f, Alpha(Deep, 0.5f), 801);
		}
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.65f;
			P.Look.Grain = 0.05f;
			P.Fill(Shield, Shell);
		}
		{
			FClip Clip(P, Shield);
			P.Mark([&Shield](FV Q) { return FMath::Abs(Shield(Q) + 0.012f) - 0.009f; }, Alpha(Pale, 0.75f));
			P.Mark([&Shield](FV Q) { return FMath::Abs(Shield(Q) + 0.032f) - 0.005f; }, Alpha(Deep, 0.55f));
			// a ridge down the middle, tapering out towards the front, and a fold on each side behind the eye
			const TArray<FV> Ridge = { At(-0.1f, 0.0f), At(0.02f, 0.0f), At(0.14f, 0.0f) };
			P.Mark([&Ridge](FV Q) { return SdRibbon(Q, Ridge, 0.016f, 0.002f); }, Alpha(Deep, 0.45f), 0.008f);
			P.Mark([&Ridge](FV Q) { return SdRibbon(Q, Ridge, 0.007f, 0.001f); }, Alpha(Pale, 0.6f), 0.004f);
			for (const float F : { -1.0f, 1.0f })
			{
				const TArray<FV> Fold = Smooth({ At(-0.02f, F * 0.2f), At(-0.09f, F * 0.225f), At(-0.16f, F * 0.255f) });
				P.Mark([&Fold](FV Q) { return SdRibbon(Q, Fold, 0.012f, 0.002f); }, Alpha(Deep, 0.5f), 0.008f);
			}
			Speckle(P, FV(0.05f, 0.25f), FV(0.8f, 0.95f), 130, 0.002f, 0.006f, Alpha(Deep, 0.45f), 802);
			Speckle(P, FV(0.05f, 0.25f), FV(0.8f, 0.95f), 50, 0.003f, 0.006f, Alpha(Pale, 0.5f), 803);
		}
		for (const float F : { -1.0f, 1.0f })
		{
			const FV Eye = At(0.05f, F * 0.17f);
			HDEye(P, Eye, 0.042f, Hex(0xC8A030), Dir * 0.25f, 0.6f, Dir, F);
			HDAngryLid(P, Eye, 0.042f, F, Tone(Shell, 0.75f), 0.6f, 0.05f, Dir);
		}
	}

	void HDCleanerShrimp(FPainter& P)
	{
		const FLinearColor Red = Hex(0xE02A34), Deep = Hex(0x8E1420), Milk = Hex(0xFFF8EE), Amber = Hex(0xF6C07A);
		// long white feelers
		for (const TArray<FV>& Pts : { TArray<FV>{ FV(0.72f, 0.37f), FV(0.86f, 0.2f), FV(0.8f, 0.07f), FV(0.56f, 0.05f) }, TArray<FV>{ FV(0.74f, 0.4f), FV(0.93f, 0.32f), FV(0.96f, 0.16f), FV(0.86f, 0.06f) } })
		{
			const TArray<FV> Feeler = Smooth(Pts);
			P.Fill([&Feeler](FV Q) { return SdRibbon(Q, Feeler, 0.013f, 0.005f); }, Milk);
		}
		// walking legs and swimmerets
		for (int32 k = 0; k < 4; ++k)
		{
			// mid-stride: every other leg reaches forward, the rest push back
			const float X = 0.66f - k * 0.075f, Reach = (k % 2 ? 0.01f : -0.01f) - k * 0.015f;
			const TArray<FV> Leg = Smooth({ FV(X, 0.52f), FV(X + 0.045f + Reach * 0.5f, 0.68f), FV(X + 0.01f + Reach, 0.79f), FV(X + 0.02f + Reach * 1.5f, 0.89f) });
			P.Fill([&Leg](FV Q) { return SdRibbon(Q, Leg, 0.02f, 0.005f); }, k % 2 ? Tone(Amber, 0.85f) : Amber);
		}
		for (int32 k = 0; k < 4; ++k)
		{
			P.Ellipse(FV(0.36f - k * 0.05f, 0.58f + k * 0.035f), 0.019f, 0.05f, Tone(Amber, 0.9f));
		}
		// tail fan
		for (int32 k = 0; k < 4; ++k)
		{
			// broad leaves, white towards the rim
			const float A = 28.0f - k * 34.0f;
			const FV Root(0.175f, 0.665f), Mid = Root + Spin(FV(-0.075f, 0.0f), A), Tip = Root + Spin(FV(-0.15f, 0.0f), A);
			const auto Leaf = [=](FV Q) { return SdEllipse(Spin(Q - Mid, -A), FV(0.0f, 0.0f), 0.088f, 0.042f); };
			P.Fill(Leaf, Red);
			FClip Clip(P, Leaf);
			P.MEllipse(Tip, 0.05f, 0.05f, Milk, 0.03f);
			P.MLine({ Root, FMath::Lerp(Root, Tip, 0.8f) }, 0.004f, Alpha(Deep, 0.6f));
		}
		// the arched body, thick at the chest
		const TArray<FV> Spine = Smooth({ FV(0.76f, 0.42f), FV(0.62f, 0.42f), FV(0.45f, 0.4f), FV(0.29f, 0.5f), FV(0.16f, 0.68f) }, false, 8);
		const auto Body = [&Spine](FV Q) { return SMin(SdRibbon(Q, Spine, 0.11f, 0.045f), SdEllipse(Q, FV(0.63f, 0.43f), 0.17f, 0.125f), 0.05f); };
		{
			FWith With(P);
			P.Look.Dome = 0.14f;
			P.Look.Spec = 0.75f;
			P.Fill(Body, Red);
		}
		{
			FClip Clip(P, Body);
			TArray<FV> Back, Belly;
			for (int32 k = 0; k <= 12; ++k)
			{
				FV Pos, Tan;
				Along(Spine, k / 12.0f, Pos, Tan);
				const FV N(-Tan.Y, Tan.X);
				const float R = FMath::Lerp(0.115f, 0.045f, k / 12.0f);
				const float Up = N.Y < 0.0f ? 1.0f : -1.0f;
				Back.Add(Pos + N * Up * R * 0.72f);
				Belly.Add(Pos - N * Up * R * 0.8f);
			}
			P.MLine(Belly, 0.035f, Alpha(Amber, 0.95f));
			P.MLine(Back, 0.022f, Milk);
			for (int32 k = 6; k < 12; ++k)
			{
				// the plates of the tail, each rim bowed backwards
				FV Pos, Tan;
				Along(Spine, k / 12.0f, Pos, Tan);
				P.MLine(Smooth({ Back[k] * 1.3f - Belly[k] * 0.3f, Pos + Tan * 0.014f, Belly[k] * 1.3f - Back[k] * 0.3f }), 0.004f, Alpha(Deep, 0.6f));
			}
			P.MLine(Smooth({ FV(0.5f, 0.3f), FV(0.475f, 0.42f), FV(0.52f, 0.56f) }), 0.005f, Alpha(Deep, 0.6f));	// the rear edge of the head shield
		}
		// rostrum, white-gloved claws
		P.Poly({ FV(0.74f, 0.35f), FV(0.92f, 0.36f), FV(0.76f, 0.4f) }, Red);
		for (const float Y : { 0.0f, 0.1f })
		{
			const TArray<FV> Arm = Smooth({ FV(0.71f, 0.51f), FV(0.77f, 0.61f + Y), FV(0.87f, 0.56f + Y) });
			P.Fill([&Arm](FV Q) { return SdRibbon(Q, Arm, 0.018f, 0.014f); }, Red);
			// little pincers: a palm with two curved fingers
			const TArray<FV> Upper = Smooth({ FV(0.87f, 0.555f + Y), FV(0.915f, 0.52f + Y), FV(0.97f, 0.535f + Y) });
			const TArray<FV> Lower = Smooth({ FV(0.87f, 0.565f + Y), FV(0.92f, 0.585f + Y), FV(0.965f, 0.56f + Y) });
			P.Fill([&Lower](FV Q) { return SdRibbon(Q, Lower, 0.017f, 0.004f); }, Tone(Milk, 0.92f));
			P.Fill([&Upper](FV Q) { return SdRibbon(Q, Upper, 0.019f, 0.004f); }, Milk);
		}
		HDEye(P, FV(0.75f, 0.4f), 0.05f, Hex(0x304048), FV(0.2f, 0.1f), 0.66f);
	}

	void HDParrotfish(FPainter& P)
	{
		const FLinearColor Teal = Hex(0x1EC0B0), Blue = Hex(0x2C78DC), Pink = Hex(0xF4709A), Yellow = Hex(0xF8CC46), Ray = Hex(0x7A2050, 0.7f);
		HDFin(P, FV(0.24f, 0.5f), { FV(0.16f, 0.34f), FV(0.05f, 0.2f), FV(0.09f, 0.36f), FV(0.11f, 0.5f), FV(0.09f, 0.64f), FV(0.05f, 0.8f), FV(0.16f, 0.66f) }, Yellow, Ray);
		HDFin(P, FV(0.5f, 0.38f), { FV(0.27f, 0.36f), FV(0.3f, 0.2f), FV(0.42f, 0.13f), FV(0.56f, 0.14f), FV(0.68f, 0.28f) }, Pink, Ray);
		HDFin(P, FV(0.44f, 0.62f), { FV(0.28f, 0.64f), FV(0.29f, 0.79f), FV(0.42f, 0.82f), FV(0.52f, 0.72f) }, Pink, Ray);
		const TArray<FV> Outline = Smooth({ FV(0.2f, 0.44f), FV(0.36f, 0.3f), FV(0.55f, 0.22f), FV(0.72f, 0.24f), FV(0.85f, 0.35f), FV(0.9f, 0.49f), FV(0.85f, 0.63f), FV(0.7f, 0.74f), FV(0.52f, 0.75f), FV(0.35f, 0.68f), FV(0.2f, 0.56f) }, true, 6);
		const auto Body = [&Outline](FV Q) { return SdPoly(Q, Outline); };
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.7f;
			P.Fill(Body, Teal);
		}
		{
			FClip Clip(P, Body);
			P.MEllipse(FV(0.58f, 0.24f), 0.4f, 0.14f, Blue, 0.1f);
			P.MEllipse(FV(0.55f, 0.76f), 0.3f, 0.09f, Hex(0x9CF0C4, 0.9f), 0.06f);
			// pink-edged scales
			for (int32 Row = 0; Row < 8; ++Row)
			{
				for (int32 Col = 0; Col < 8; ++Col)
				{
					P.MArc(FV(0.25f + Col * 0.055f + (Row % 2) * 0.027f, 0.3f + Row * 0.055f), 0.034f, 0.005f, -70.0f, 70.0f, Alpha(Pink, 0.85f));
				}
			}
			P.MEllipse(FV(0.76f, 0.6f), 0.11f, 0.075f, Alpha(Yellow, 0.6f), 0.075f);	// a warm blush, not a spot
			P.MLine(Smooth({ FV(0.62f, 0.36f), FV(0.75f, 0.36f), FV(0.9f, 0.44f) }), 0.011f, Pink);
			P.MLine(Smooth({ FV(0.62f, 0.5f), FV(0.76f, 0.47f), FV(0.9f, 0.5f) }), 0.011f, Pink);
		}
		// the beak, in pink lips
		P.Ellipse(FV(0.865f, 0.55f), 0.045f, 0.1f, Pink);
		{
			const TArray<FV> Upper = Smooth({ FV(0.85f, 0.475f), FV(0.915f, 0.47f), FV(0.965f, 0.51f), FV(0.982f, 0.592f), FV(0.945f, 0.558f), FV(0.86f, 0.556f) }, true, 5);	// hooked over the lower one
			const TArray<FV> Lower = Smooth({ FV(0.86f, 0.568f), FV(0.95f, 0.575f), FV(0.925f, 0.62f), FV(0.85f, 0.635f) }, true, 5);
			P.Poly(Upper, Hex(0xF2FAF0));
			P.Poly(Lower, Hex(0xD8ECE0));
			for (int32 k = 0; k < 3; ++k)
			{
				P.MLine({ FV(0.885f + k * 0.025f, 0.5f), FV(0.89f + k * 0.025f, 0.548f) }, 0.002f, Hex(0x5A9A90, 0.7f));
			}
		}
		HDFin(P, FV(0.63f, 0.55f), { FV(0.55f, 0.48f), FV(0.44f, 0.52f), FV(0.42f, 0.62f), FV(0.52f, 0.67f) }, Yellow, Ray);
		HDEye(P, FV(0.77f, 0.41f), 0.052f, Hex(0xF08A20), FV(0.2f, 0.15f), 0.66f);
		HDAngryLid(P, FV(0.77f, 0.41f), 0.052f, 1.0f, Tone(Blue, 0.8f), 0.6f, 0.15f);
	}

	void HDNautilus(FPainter& P)
	{
		const FLinearColor Cream = Hex(0xFAEBD0), Rust = Hex(0xC8481C), Hood = Hex(0xA04E28), Skin = Hex(0xF0B890);
		const FV Eye(0.41f, 0.41f);	// the middle of the coil
		// arms first: they reach out of the opening to the right
		for (int32 k = 0; k < 8; ++k)
		{
			const float T = k / 7.0f, A = FMath::Lerp(-24.0f, 58.0f, T);
			const FV Root = FV(0.66f, 0.62f + T * 0.17f), Dir = Spin(FV(1.0f, 0.0f), A), N(-Dir.Y, Dir.X);
			const float L = 0.27f + 0.05f * FMath::Sin(k * 2.3f), Curl = k % 2 ? 0.05f : -0.045f;
			const TArray<FV> Arm = Smooth({ Root - Dir * 0.08f, Root + Dir * L * 0.4f, Root + Dir * L * 0.75f + N * Curl * 0.4f, Root + Dir * L + N * Curl * 1.5f }, false, 6);
			const auto Shape = [&Arm](FV Q) { return SdRibbon(Q, Arm, 0.03f, 0.009f); };
			P.Fill(Shape, k % 2 ? Tone(Skin, 0.88f) : Skin);
			FClip Clip(P, Shape);
			for (int32 j = 3; j < 14; ++j)
			{
				FV Pos, Tan;
				Along(Arm, j / 14.0f, Pos, Tan);
				P.MLine({ Pos + FV(-Tan.Y, Tan.X) * 0.03f, Pos - FV(-Tan.Y, Tan.X) * 0.03f }, 0.004f, Hex(0xB85A38, 0.75f));
			}
		}
		// the head, under its hood
		{
			FWith With(P);
			P.Look.Dome = 0.12f;
			P.Fill([](FV Q) { return SdEllipse(Spin(Q - FV(0.63f, 0.68f), -30.0f), FV(0.0f, 0.0f), 0.13f, 0.165f); }, Skin);
		}
		// the shell: a disc whose opening is cut away towards the head
		// the rim of the opening bows out over the head
		const auto RimAngle = [](float R) { return 62.0f - 12.0f * FMath::Sin(PI * FMath::Clamp((R - 0.2f) / 0.25f, 0.0f, 1.0f)); };
		const auto Shell = [Eye, RimAngle](FV Q)
		{
			const FV L = Q - Eye;
			// the radius grows round the coil, largest just above the opening
			const float A = FMath::Frac((FMath::RadiansToDegrees(FMath::Atan2(L.Y, L.X)) - RimAngle(L.Size())) / 360.0f);
			// towards the middle the radius evens out, or the jump at the rim would crease the lighting all the way in
			const float Out = 0.45f * FMath::Pow(2.0f, -A) * (1.0f - 0.07f * FMath::Exp(-A * 60.0f));
			return (L.Size() - FMath::Lerp(0.36f, Out, FMath::SmoothStep(0.1f, 0.21f, (float)L.Size()))) * 0.85f;	// (the lip's corner is rounded)
		};
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.8f;
			P.Fill(Shell, Cream);
		}
		{
			FClip Clip(P, Shell);
			for (int32 k = 0; k < 12; ++k)
			{
				const float A = 105.0f + k * 24.0f;
				const FV D = Spin(FV(1.0f, 0.0f), A), D2 = Spin(FV(1.0f, 0.0f), A - 14.0f);
				const TArray<FV> Flame = Smooth({ Eye + D * 0.5f, Eye + D2 * 0.28f, Eye + D2 * 0.13f }, false, 5);
				P.Mark([&Flame](FV Q) { return SdRibbon(Q, Flame, 0.036f, 0.007f); }, Alpha(Rust, 0.95f), 0.006f);
			}
			// the inner whorl's seam and the dark eye of the coil
			TArray<FV> Seam;
			for (int32 k = 0; k <= 48; ++k)
			{
				Seam.Add(Eye + Spin(FV(1.0f, 0.0f), 62.0f - k * 15.0f) * 0.225f * FMath::Pow(2.4f, -k / 24.0f));
			}
			P.MLine(Seam, 0.008f, Hex(0x5A2A18, 0.8f));
			P.MCircle(Eye, 0.05f, Hex(0x2A1814, 0.85f));
			TArray<FV> Rim;
			for (int32 k = 0; k <= 10; ++k)
			{
				const float R = 0.2f + 0.024f * k;
				Rim.Add(Eye + Spin(FV(1.0f, 0.0f), RimAngle(R)) * R);
			}
			P.Mark([&Rim](FV Q) { return SdRibbon(Q, Rim, 0.022f, 0.022f); }, Hex(0xFFF8E6, 0.9f), 0.012f);	// a thick pale lip
			P.MEllipse(FV(0.3f, 0.18f), 0.16f, 0.05f, Hex(0xFFFFFF, 0.35f), 0.05f);
		}
		{
			const TArray<FV> Cap = Smooth({ FV(0.57f, 0.55f), FV(0.68f, 0.45f), FV(0.82f, 0.48f), FV(0.88f, 0.6f), FV(0.8f, 0.63f), FV(0.68f, 0.6f) }, true, 6);
			const auto HoodD = [&Cap](FV Q) { return SdPoly(Q, Cap); };
			FWith With(P);
			P.Look.Dome = 0.1f;
			P.Fill(HoodD, Hood);
			FClip Clip(P, HoodD);
			Speckle(P, FV(0.55f, 0.42f), FV(0.9f, 0.66f), 45, 0.005f, 0.012f, Alpha(Cream, 0.8f), 821);
			Speckle(P, FV(0.55f, 0.42f), FV(0.9f, 0.66f), 45, 0.004f, 0.01f, Hex(0x5A2410, 0.7f), 822);
		}
		HDEye(P, FV(0.67f, 0.68f), 0.07f, Hex(0xE8BE48), FV(0.15f, 0.1f), 0.7f);
		HDAngryLid(P, FV(0.67f, 0.68f), 0.07f, 1.0f, Tone(Hood, 0.9f), 0.5f, 0.2f);
	}

	void HDAnglerfish(FPainter& P)
	{
		const FLinearColor Skin = Hex(0x6E4A78), Deep = Hex(0x35204A), Pale = Hex(0xB88CA0), Lure = Hex(0x9CFFD8), Ray = Hex(0x1E1028, 0.85f);
		HDFin(P, FV(0.2f, 0.55f), { FV(0.1f, 0.4f), FV(0.04f, 0.36f), FV(0.05f, 0.55f), FV(0.04f, 0.74f), FV(0.1f, 0.7f) }, Deep, Ray);
		HDFin(P, FV(0.4f, 0.38f), { FV(0.24f, 0.38f), FV(0.24f, 0.22f), FV(0.34f, 0.17f), FV(0.46f, 0.27f) }, Deep, Ray);
		const TArray<FV> Outline = Smooth({ FV(0.17f, 0.5f), FV(0.3f, 0.34f), FV(0.5f, 0.26f), FV(0.7f, 0.29f), FV(0.86f, 0.4f), FV(0.945f, 0.53f), FV(0.95f, 0.575f), FV(0.915f, 0.635f), FV(0.95f, 0.7f), FV(0.935f, 0.765f), FV(0.85f, 0.86f), FV(0.62f, 0.92f), FV(0.4f, 0.84f), FV(0.24f, 0.68f) }, true, 6);
		// the mouth: a wide grim crescent, its corners turned down
		const TArray<FV> Gape = Smooth({ FV(0.42f, 0.76f), FV(0.55f, 0.61f), FV(0.74f, 0.55f), FV(0.97f, 0.57f), FV(0.98f, 0.7f), FV(0.76f, 0.72f), FV(0.58f, 0.75f) }, true, 6);
		const auto Body = [&Outline](FV Q) { return SdPoly(Q, Outline); };
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.45f;
			P.Look.Grain = 0.06f;
			P.Fill(Body, Skin);
		}
		{
			FClip Clip(P, Body);
			P.MEllipse(FV(0.45f, 0.3f), 0.4f, 0.12f, Alpha(Deep, 0.75f), 0.1f);
			P.MEllipse(FV(0.66f, 0.92f), 0.32f, 0.09f, Alpha(Pale, 0.7f), 0.06f);
			Granules(P, Body, FV(0.18f, 0.3f), FV(0.9f, 0.9f), 60, 0.006f, 0.014f, Alpha(Deep, 0.7f), Pale, 831);
			P.MPoly(Gape, Hex(0x4A0C1E));
			P.MEllipse(FV(0.78f, 0.7f), 0.14f, 0.035f, Hex(0xB02A48), 0.02f);
			P.Mark([&Gape](FV Q) { return FMath::Abs(SdPoly(Q, Gape)) - 0.009f; }, Pale);
		}
		for (int32 k = 0; k < 6; ++k)
		{
			const float X = 0.54f + k * 0.075f;
			HDFang(P, FV(X, 0.612f - FMath::Min(k, 3) * 0.02f), FV(X + 0.008f, 0.612f - FMath::Min(k, 3) * 0.02f + (k % 2 ? 0.1f : 0.07f)), 0.014f);
			HDFang(P, FV(X - 0.02f, 0.75f - k * 0.008f), FV(X - 0.012f, 0.75f - k * 0.008f - (k % 2 ? 0.075f : 0.115f)), 0.015f);
		}
		HDFin(P, FV(0.36f, 0.66f), { FV(0.27f, 0.6f), FV(0.17f, 0.68f), FV(0.19f, 0.79f), FV(0.31f, 0.8f) }, Tone(Skin, 0.75f), Ray);
		HDEye(P, FV(0.69f, 0.42f), 0.062f, Hex(0x5CE8B4), FV(0.15f, 0.12f), 0.5f);
		HDAngryLid(P, FV(0.69f, 0.42f), 0.062f, 1.0f, Tone(Skin, 0.7f), 0.6f, 0.1f);
		// the rod and its light
		const TArray<FV> Rod = Smooth({ FV(0.54f, 0.29f), FV(0.55f, 0.13f), FV(0.7f, 0.05f), FV(0.86f, 0.09f), FV(0.89f, 0.19f) }, false, 6);
		P.Fill([&Rod](FV Q) { return SdRibbon(Q, Rod, 0.02f, 0.011f); }, Tone(Skin, 1.15f));
		const FV Bulb(0.89f, 0.23f);
		P.Glow([Bulb](FV Q) { return SdCircle(Q, Bulb, 0.055f); }, Lure, 0.12f, 0.9f);
		P.Ball(Bulb, 0.06f, Lure, 0.9f);
		P.MCircle(Bulb, 0.03f, Hex(0xF4FFF8));
	}

	void HDMegalodon(FPainter& P)
	{
		const FLinearColor Back = Hex(0x5A7896), Deep = Hex(0x2C4058), Belly = Hex(0xF0F0EA), Ray = Hex(0x1A2838, 0.5f);
		// lunging up out of the lower left, jaws wide
		HDFin(P, FV(0.16f, 0.72f), { FV(0.13f, 0.6f), FV(0.03f, 0.44f), FV(0.05f, 0.62f), FV(0.05f, 0.76f), FV(0.06f, 0.95f), FV(0.17f, 0.82f) }, Deep, Ray);
		HDFin(P, FV(0.4f, 0.4f), { FV(0.27f, 0.44f), FV(0.22f, 0.15f), FV(0.29f, 0.12f), FV(0.38f, 0.2f), FV(0.5f, 0.32f) }, Deep, Ray);
		HDFin(P, FV(0.5f, 0.72f), { FV(0.42f, 0.74f), FV(0.27f, 0.95f), FV(0.33f, 0.96f), FV(0.48f, 0.88f), FV(0.58f, 0.76f) }, Deep, Ray);
		const TArray<FV> Outline = Smooth({ FV(0.13f, 0.68f), FV(0.26f, 0.5f), FV(0.45f, 0.33f), FV(0.66f, 0.22f), FV(0.85f, 0.19f), FV(0.965f, 0.26f), FV(0.955f, 0.345f), FV(0.9f, 0.42f), FV(0.875f, 0.53f), FV(0.9f, 0.63f), FV(0.95f, 0.68f), FV(0.915f, 0.755f), FV(0.76f, 0.795f), FV(0.56f, 0.78f), FV(0.34f, 0.77f), FV(0.17f, 0.76f) }, true, 6);
		const TArray<FV> Gape = Smooth({ FV(0.61f, 0.6f), FV(0.68f, 0.44f), FV(0.82f, 0.355f), FV(0.95f, 0.355f), FV(1.02f, 0.5f), FV(0.95f, 0.66f), FV(0.86f, 0.7f), FV(0.71f, 0.68f) }, true, 6);
		const auto Whole = [&Outline](FV Q) { return SdPoly(Q, Outline); };
		{
			FWith With(P);
			P.Look.Dome = 0.24f;
			P.Look.Spec = 0.6f;
			P.Fill(Whole, Back);
		}
		{
			FClip Clip(P, Whole);
			const TArray<FV> Under = Smooth({ FV(0.05f, 0.74f), FV(0.3f, 0.66f), FV(0.5f, 0.6f), FV(0.62f, 0.44f), FV(0.8f, 0.31f), FV(1.0f, 0.3f), FV(1.0f, 0.9f), FV(0.5f, 0.95f), FV(0.05f, 0.9f) }, true, 5);
			P.MPoly(Under, Belly);
			P.MEllipse(FV(0.45f, 0.32f), 0.34f, 0.08f, Alpha(Deep, 0.6f), 0.08f);
			// gills and old scars
			for (int32 k = 0; k < 4; ++k)
			{
				P.MLine(Smooth({ FV(0.42f + k * 0.036f, 0.5f - k * 0.012f), FV(0.405f + k * 0.036f, 0.58f - k * 0.008f), FV(0.42f + k * 0.036f, 0.66f) }), 0.006f, Hex(0x1C2A3A, 0.9f));
			}
			P.MLine({ FV(0.56f, 0.31f), FV(0.66f, 0.38f) }, 0.006f, Hex(0xD8D0CC, 0.85f));
			P.MLine({ FV(0.59f, 0.28f), FV(0.69f, 0.35f) }, 0.005f, Hex(0xD8D0CC, 0.85f));
			P.MLine({ FV(0.27f, 0.56f), FV(0.36f, 0.52f) }, 0.005f, Hex(0xD8D0CC, 0.7f));
			P.MPoly(Gape, Hex(0x5A0E1A));
			P.MEllipse(FV(0.83f, 0.62f), 0.12f, 0.06f, Hex(0xD0485A), 0.03f);
			P.Mark([&Gape](FV Q) { return FMath::Abs(SdPoly(Q, Gape)) - 0.012f; }, Hex(0xD87A84));
		}
		// two rows of teeth round the gape
		const TArray<FV> Upper = Smooth({ FV(0.65f, 0.5f), FV(0.7f, 0.42f), FV(0.82f, 0.355f), FV(0.95f, 0.355f) }, false, 6);
		const TArray<FV> Lower = Smooth({ FV(0.66f, 0.65f), FV(0.72f, 0.68f), FV(0.86f, 0.7f), FV(0.935f, 0.665f) }, false, 6);
		for (int32 k = 0; k < 8; ++k)
		{
			FV Pos, Tan;
			Along(Upper, (k + 0.5f) / 8.0f, Pos, Tan);
			const FV In = (FV(0.83f, 0.53f) - Pos).GetSafeNormal();
			HDFang(P, Pos - In * 0.004f, Pos + In * (0.05f + 0.022f * (k / 7.0f)), 0.019f);
			if (k < 7)
			{
				Along(Lower, (k + 0.5f) / 7.0f, Pos, Tan);
				const FV Up = (FV(0.83f, 0.5f) - Pos).GetSafeNormal();
				HDFang(P, Pos - Up * 0.004f, Pos + Up * (0.045f + 0.018f * (k / 6.0f)), 0.018f);
			}
		}
		// a small black eye
		const FV EyeC(0.77f, 0.275f);
		P.Ball(EyeC, 0.03f, Hex(0x12141A), 0.9f);
		P.MCircle(EyeC + FV(-0.009f, -0.01f), 0.007f, Hex(0xFFFFFF, 0.95f));
		HDAngryLid(P, EyeC, 0.032f, 1.0f, Tone(Back, 0.7f), 0.5f, 0.35f);
		P.MCircle(FV(0.92f, 0.265f), 0.007f, Hex(0x1A2430));
	}

	bool PaintEnemyHD(FPainter& P, ETDEnemyType Type)
	{
		switch (Type)
		{
		case ETDEnemyType::Crab:	HDCrab(P); return true;
		case ETDEnemyType::Piranha:	HDPiranha(P); return true;
		case ETDEnemyType::Turtle:	HDTurtle(P); return true;
		case ETDEnemyType::Manta:	HDManta(P); return true;
		case ETDEnemyType::Kraken:	HDKraken(P); return true;
		case ETDEnemyType::SeaStar:	HDSeaStar(P); return true;
		case ETDEnemyType::Cuttlefish:	HDCuttlefish(P); return true;
		case ETDEnemyType::ShockEel:	HDShockEel(P); return true;
		case ETDEnemyType::HorseshoeCrab:	HDHorseshoeCrab(P); return true;
		case ETDEnemyType::CleanerShrimp:	HDCleanerShrimp(P); return true;
		case ETDEnemyType::Parrotfish:	HDParrotfish(P); return true;
		case ETDEnemyType::Nautilus:	HDNautilus(P); return true;
		case ETDEnemyType::Anglerfish:	HDAnglerfish(P); return true;
		case ETDEnemyType::Megalodon:	HDMegalodon(P); return true;
		default:					return false;
		}
	}
