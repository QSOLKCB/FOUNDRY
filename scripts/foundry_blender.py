# SPDX-License-Identifier: Apache-2.0
"""Optional local Blender worker, invoked by asset_foundry.js after GLB admission.
Static triangle reduction and texture resizing only; no rigging or legal approval.
"""
import sys
from pathlib import Path
import bpy

source, destination, target, dimension = sys.argv[sys.argv.index("--") + 1:]
target, dimension = int(target), int(dimension)
if not (1 <= target <= 30000 and 1 <= dimension <= 2048):
    raise ValueError("invalid optimisation budget")
if Path(destination).exists() or Path(source).resolve() == Path(destination).resolve():
    raise ValueError("destination must be new")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
if not meshes or any(obj.animation_data or obj.data.shape_keys for obj in meshes):
    raise ValueError("static mesh required")
for obj in meshes:
    obj.data.calc_loop_triangles()
total = sum(len(obj.data.loop_triangles) for obj in meshes)
if not total:
    raise ValueError("empty geometry")
# Leave margin for rounding, triangulation and UV seam preservation.
ratio = min(1.0, 0.94 * target / total)
for obj in meshes:
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if ratio < 1:
        # glTF nodes may instance one mesh datablock. Modifier application
        # must not mutate another instance or fail on multi-user mesh data.
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        mod = obj.modifiers.new("Foundry collapse", "DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.calc_loop_triangles()
for image in bpy.data.images:
    width, height = image.size
    if max(width, height) > dimension:
        scale = dimension / max(width, height)
        image.scale(max(1, round(width * scale)), max(1, round(height * scale)))
        image.update()
        image.pack()
bpy.ops.export_scene.gltf(filepath=destination, export_format="GLB", export_animations=False,
                          export_cameras=False, export_lights=False)
