"""Play ARKit weights (from export_arkit.py) on a Humanoit "animation rig" GLB and render a clean grey reference.

  blender -b --factory-startup --python scripts/humanoit_perf.py -- rig.glb sA_arkit.json out_prefix still|anim
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Quaternion

GLB, DATA, OUT, MODE = sys.argv[sys.argv.index("--") + 1:][:4]
DATA, OUT = os.path.abspath(DATA), os.path.abspath(OUT)
perf = json.load(open(DATA))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.name.startswith("Icosphere"):   # importer's bone display shape
        o.hide_render = True
arm.hide_render = True


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m


skin, dark, white, iris, pupil, teeth, mouth, cloth = (
    mat("G_skin", (.8, .8, .8)), mat("G_hair", (.10, .10, .10)), mat("G_sclera", (.85, .85, .85)),
    mat("G_iris", (.16, .16, .16)), mat("G_pupil", (.01, .01, .01)), mat("G_teeth", (.80, .78, .75)), mat("G_mouth", (.22, .05, .04)),
    mat("G_cloth", (.35, .35, .35)))
for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]:
    me, n = o.data, o.name.lower()
    if n.endswith(" eye"):
        me.materials.clear()
        for m in (white, iris, pupil):
            me.materials.append(m)
        co = [o.matrix_world @ v.co for v in me.vertices]
        lo = [min(c[i] for c in co) for i in range(3)]
        hi = [max(c[i] for c in co) for i in range(3)]
        cx, cy, cz = [(a + b) / 2 for a, b in zip(lo, hi)]
        for p in me.polygons:
            c = o.matrix_world @ p.center
            r = ((c.x - cx) ** 2 + (c.z - cz) ** 2) ** .5
            p.material_index = 0 if c.y > cy or r > .0062 else (2 if r < .0024 else 1)
        continue
    if n == "teeth":                     # one mesh: split gums / tongue from enamel by vertex colour
        me.materials.clear()
        me.materials.append(teeth); me.materials.append(mouth)
        col = np.empty(len(me.loops) * 4, np.float32)
        me.color_attributes["Color"].data.foreach_get("color", col)
        col = col.reshape(-1, 4)
        red = 0
        for p in me.polygons:
            r, g, b = col[p.loop_start:p.loop_start + p.loop_total, :3].mean(0)
            p.material_index = int(r > 1.7 * max(g, b))
            red += p.material_index
        print("teeth: mouth faces", red, "of", len(me.polygons))
        continue
    m = (dark if "lash" in n or "brow" in n else skin if "body" in n else cloth)
    for i in range(len(me.materials)):
        me.materials[i] = m

# --- performance -------------------------------------------------------------
keyed = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]
names = set(perf["frames"][0]["w"])
have = set(keyed[0].data.shape_keys.key_blocks.keys())
missing = {k for k in names - have if any(abs(f["w"][k]) > 1e-3 for f in perf["frames"])}
print("shapes matched", len(names & have), "unmatched", sorted(names - have), "unmatched but used", sorted(missing))
used = [k for k in names & have if any(abs(f["w"][k]) > 1e-4 for f in perf["frames"])]
for o in keyed:
    kb = o.data.shape_keys.key_blocks
    for i, f in enumerate(perf["frames"], 1):
        for k in used:
            kb[k].value = f["w"][k]
            kb[k].keyframe_insert("value", frame=i)

CHAIN = [("neck_01", .25), ("neck_02", .5), ("head", 1.0)]   # cumulative share of the head turn
A = arm.matrix_world.to_quaternion()
prev = {}
for i, f in enumerate(perf["frames"], 1):
    D = A.inverted() @ Quaternion(f["head"]) @ A
    parent = Quaternion()
    for name, share in CHAIN:
        pb = arm.pose.bones[name]
        pb.rotation_mode = "QUATERNION"
        R = pb.bone.matrix_local.to_quaternion()
        cur = Quaternion().slerp(D, share)
        q = R.inverted() @ parent.inverted() @ cur @ R
        if name in prev:
            q.make_compatible(prev[name])
        prev[name] = q.copy()
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=i)
        parent = cur

# --- same camera and shading as perf_steps.blend ------------------------------
eye_z = sum((arm.matrix_world @ arm.data.bones[b].head_local).z for b in ("FACIAL_L_Eye", "FACIAL_R_Eye")) / 2
cam = bpy.data.objects.new("FaceCam", bpy.data.cameras.new("FaceCam"))
sc.collection.objects.link(cam)
cam.data.lens = 85
cam.location = (0, -.86, eye_z - .025)
cam.rotation_euler = (1.5707963, 0, 0)
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, len(perf["frames"])
sc.view_settings.view_transform = "Standard"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity = "STUDIO", "MATERIAL", True
sc.world = bpy.data.worlds.new("W")
sc.world.color = (.33, .33, .335)   # matches the DA Rig clips
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
im = sc.render.image_settings
if MODE == "still":
    im.media_type = "IMAGE"; im.file_format = "PNG"
    for f in (1, 22, 56, 89, 104, 120):
        sc.frame_set(f)
        sc.render.filepath = f"{OUT}_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
else:
    im.media_type = "VIDEO"
    sc.render.ffmpeg.format = "MPEG4"; sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.filepath = OUT + "_ref_"
    bpy.ops.render.render(animation=True)
