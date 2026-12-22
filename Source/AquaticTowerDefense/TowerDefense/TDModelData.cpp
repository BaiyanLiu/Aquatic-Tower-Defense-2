// Aquatic Tower Defense - isometric underwater tower defense with mazing.
// GENERATED from the model previews (tower, monster and world redesigns). Edit the preview builders and regenerate.
// The part tables are split over TDModelData<Group>.cpp so a change to one group, or to any other game file
// compiled next to it, does not recompile all 600 KB of tables.

#include "TDModelData.h"

const FTDModel& TD::GetModel(ETDModel Id)
{
	static const TArray<FTDModel> Models = []()
	{
		TArray<FTDModel> All;
		All.Append(TDModelData::Towers1());
		All.Append(TDModelData::Towers2());
		All.Append(TDModelData::Monsters());
		All.Append(TDModelData::World());
		All.Append(TDModelData::Forms1());
		All.Append(TDModelData::Forms2());
		// advanced forms share their form's pivots and shapes; only their baked sculpt differs
		for (int32 Id = (int32)ETDModel::ArcherfishSchool; Id < (int32)ETDModel::Count; ++Id)
		{
			const FTDModel Form = All[(int32)TD::FormModelOfAdvanced((ETDModel)Id)];
			All.Add(Form);
		}
		checkf(All.Num() == (int32)ETDModel::Count, TEXT("one table per model: %d tables for %d models"), All.Num(), (int32)ETDModel::Count);

		// A few advanced forms move their fish from where their form keeps them (the Archer School's two fish make room for a
		// third, the Crossfire Pair's fish spread apart, the Sniper's fish is longer). Their tails, fins and mouths turn about
		// pivots moved with the fish, and their baked meshes are written relative to these moved pivots (anim-fix/fixmodels.py).
		struct FPivotShift { ETDModel Model; int32 Pivot; float D[3]; };
		static const FPivotShift Shifts[] =
		{
			{ ETDModel::ArcherfishSchool, 2, { -6.0f, -8.0f, -2.0f } }, { ETDModel::ArcherfishSchool, 4, { -6.0f, -8.0f, -2.0f } },
			{ ETDModel::ArcherfishSchool, 6, { -6.0f, -8.0f, -2.0f } }, { ETDModel::ArcherfishSchool, 7, { -6.0f, -8.0f, -2.0f } },
			{ ETDModel::ArcherfishSchool, 3, { -14.0f, 12.0f, 6.0f } }, { ETDModel::ArcherfishSchool, 5, { -14.0f, 12.0f, 6.0f } },
			{ ETDModel::ArcherfishSchool, 8, { -14.0f, 12.0f, 6.0f } }, { ETDModel::ArcherfishSchool, 9, { -14.0f, 12.0f, 6.0f } },
			{ ETDModel::ArcherfishCrossfire, 4, { 0.1f, -10.0f, 0.0f } }, { ETDModel::ArcherfishCrossfire, 5, { 0.3f, 11.3f, 0.0f } },
			{ ETDModel::ArcherfishSniper, 3, { -11.0f, 0.0f, 0.0f } },
		};
		static TArray<TArray<FTDModelPivot>> MovedPivots;
		MovedPivots.Reserve(3);
		for (const ETDModel Id : { ETDModel::ArcherfishSchool, ETDModel::ArcherfishCrossfire, ETDModel::ArcherfishSniper })
		{
			FTDModel& Model = All[(int32)Id];
			TArray<FTDModelPivot>& Pivots = MovedPivots.Emplace_GetRef(Model.Pivots, Model.NumPivots);
			for (const FPivotShift& Shift : Shifts)
			{
				if (Shift.Model == Id && Pivots.IsValidIndex(Shift.Pivot))
				{
					for (int32 Axis = 0; Axis < 3; ++Axis)
					{
						Pivots[Shift.Pivot].L[Axis] += Shift.D[Axis];
					}
				}
			}
			Model.Pivots = Pivots.GetData();
		}
		return All;
	}();
	return Models[FMath::Clamp((int32)Id, 0, (int32)ETDModel::Count - 1)];
}
