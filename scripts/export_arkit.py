"""Sample a perf_steps segment on DA Rig as ARKit weights + head rotation, per frame.

  blender -b perf_steps.blend --enable-autoexec --python scripts/export_arkit.py -- A out/humanoit/sA_arkit.json
"""
import bpy, json, os, sys

SEG, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
ROOT = bpy.path.abspath("//").rstrip("\\/")
exec(open(os.path.join(ROOT, "scripts", "perf_steps.py")).read())
apply(SEG)
sc = bpy.context.scene
arm = bpy.data.objects["DA_Rig"]
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys
          and "jawOpen" in o.data.shape_keys.key_blocks]
print("KEYED", [(o.name, len(o.data.shape_keys.key_blocks)) for o in meshes])
src = max(meshes, key=lambda o: len(o.data.shape_keys.key_blocks))
rest = None
frames = []
for f in range(1, 125):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    keys = src.evaluated_get(dg).data.shape_keys or src.data.shape_keys
    m = (arm.matrix_world @ arm.evaluated_get(dg).pose.bones["head"].matrix).to_3x3().normalized()
    if rest is None:
        rest = m.inverted()
    # world-space delta: Blender axes, character faces -Y, Z up
    q = (m @ rest).to_quaternion()
    frames.append({"w": {k.name: round(k.value, 5) for k in list(keys.key_blocks)[1:]}, "head": [round(x, 6) for x in q]})
json.dump({"segment": SEG, "fps": 24, "source": src.name, "frames": frames}, open(os.path.join(ROOT, OUT), "w"))
for f in (1, 22, 38, 56, 73, 89, 104, 120):
    fr = frames[f - 1]
    print("F", f, {k: round(v, 2) for k, v in fr["w"].items() if abs(v) > .01}, [round(x, 3) for x in fr["head"]])
cam = sc.camera
print("CAM", cam.name, cam.data.lens, tuple(cam.matrix_world.translation), tuple(cam.matrix_world.to_euler()),
      "head", tuple((arm.matrix_world @ arm.pose.bones["head"].head)), sc.render.engine, sc.render.resolution_x, sc.render.resolution_y)
sh = sc.display.shading
print("SHADE", sh.light, sh.studio_light, sh.color_type, tuple(sh.single_color), sh.show_cavity, sh.show_shadows, sc.view_settings.view_transform)
