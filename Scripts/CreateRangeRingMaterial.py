# Aquatic Tower Defense - creates /Game/AquaticTowerDefense/M_ATD_RangeRing, the range circle and the frame around the selected tower's
# base, each drawn on one flat square.
# Run once from the editor (Python plugin): UnrealEditor-Cmd.exe <project>.uproject -run=pythonscript -script="<this file>" -AllowCommandletRendering -RenderOffscreen
#
# Unlit, translucent. A crisp border at Radius with a soft dark edge around it (so it reads on bright sand and dark water alike) and a glow
# that fades inwards. Everything is in unreal units and smoothed by its size on screen, so the border stays clean at every zoom.
# Corner rounds the shape: a Corner smaller than Radius makes a square with rounded corners, anything else the circle.
# ATDGrid makes an instance per range and one for the frame, and ATDGrid::Tick drives them.

import unreal

PATH = '/Game/AquaticTowerDefense'
NAME = 'M_ATD_RangeRing'
MEL = unreal.MaterialEditingLibrary

RING_HLSL = r'''
float2 p = (UV - 0.5) * 2.0 * Extent;
float corner = min(Corner, Radius);
float2 q = abs(p) - (Radius - corner);
float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
float px = max(fwidth(d), 0.001);                              // uu per pixel across the border

// the border: LineWidth wide, but never thinner than about two pixels
float hw = max(LineWidth * 0.5, px);
float border = 1.0 - smoothstep(hw - px * 0.6, hw + px * 0.6, abs(d));
float edge = exp(-pow(d / (hw + 5.0), 2.0)) * 0.45 * Strength;

// inside: a faint even fill and a glow hugging the border
float inside = 1.0 - smoothstep(-px, px, d);
float glow = inside * (Fill + Glow * exp(min(d, 0.0) / (18.0 + 0.09 * Radius)));

float light = saturate(border * Strength);
float under = saturate(glow + edge * (1.0 - glow));
float alpha = light + under * (1.0 - light);
float3 soft = lerp(Color, Color * 0.12, saturate(edge / max(glow + edge, 0.001)));
float3 bright = lerp(Color, float3(1.0, 1.0, 1.0), Whiten) * 1.5;
Alpha = alpha;
return (bright * light + soft * under * (1.0 - light)) / max(alpha, 0.001);
'''


def main():
    full = PATH + '/' + NAME
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        unreal.EditorAssetLibrary.delete_asset(full)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, PATH, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)

    color = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, -200)
    color.set_editor_property('parameter_name', 'Color')
    color.set_editor_property('default_value', unreal.LinearColor(1, 0.7, 0.1, 1))
    sources = [('UV', MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -700, -350)), ('Color', color)]
    for i, (name, value) in enumerate((('Extent', 330.0), ('Radius', 300.0), ('LineWidth', 5.0), ('Strength', 1.0), ('Fill', 0.04),
                                       ('Glow', 0.25), ('Whiten', 0.2),
                                       ('Corner', 100000.0))):
        e = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -700, 100 * i)
        e.set_editor_property('parameter_name', name)
        e.set_editor_property('default_value', value)
        sources.append((name, e))

    ring = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -300, 0)
    ring.set_editor_property('description', 'Ring')
    ring.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    ring.set_editor_property('code', RING_HLSL)
    alpha = unreal.CustomOutput()
    alpha.set_editor_property('output_name', 'Alpha')
    alpha.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    ring.set_editor_property('additional_outputs', [alpha])
    pins = []
    for name, _ in sources:
        pin = unreal.CustomInput()
        pin.set_editor_property('input_name', name)
        pins.append(pin)
    ring.set_editor_property('inputs', pins)
    for name, e in sources:
        if not MEL.connect_material_expressions(e, '', ring, name):
            raise RuntimeError('could not connect ' + name)

    # (with a second output, the main one is called 'return')
    if not MEL.connect_material_property(ring, 'return', unreal.MaterialProperty.MP_EMISSIVE_COLOR) \
            or not MEL.connect_material_property(ring, 'Alpha', unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError('could not connect the outputs')
    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(full, only_if_is_dirty=False)
    unreal.log('Created ' + full)


main()
