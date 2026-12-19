"""Headless 3 s blink test with the DA Rig asset. Usage:
blender -b --factory-startup --python blink_test.py -- <asset.blend> <outdir> [still|anim]
"""
import bpy, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
asset, outdir = argv[0], argv[1]
mode = argv[2] if len(argv) > 2 else "still"
os.makedirs(outdir, exist_ok=True)

FPS, FRAMES = 24, int(argv[3]) if len(argv) > 3 else 72

# empty scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

with bpy.data.libraries.load(asset, link=False) as (src, dst):
    dst.collections = ["DA_Rig"]
col = dst.collections[0]
scene = bpy.context.scene
scene.collection.children.link(col)
rig = next(o for o in col.all_objects if o.type == 'ARMATURE')
body = next(o for o in col.all_objects if o.type == 'MESH' and o.data.shape_keys)

scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = 100

# --- blink: Lid.L / Lid.R local Y drives eyeBlink (‑0.008 = closed) ---
CLOSED = -0.008
keys = [(1, 0.0), (30, 0.0), (33, CLOSED), (35, CLOSED), (40, 0.0), (FRAMES, 0.0)]
for name in ("Lid.L", "Lid.R"):
    pb = rig.pose.bones[name]
    for f, y in keys:
        pb.location = (0.0, y, 0.0)
        pb.keyframe_insert("location", frame=f)

# --- camera: eye level, head and shoulders ---
dg = bpy.context.evaluated_depsgraph_get()
head = rig.pose.bones["head"]
head_base = rig.matrix_world @ head.head
head_top = rig.matrix_world @ head.tail
print("HEAD base", tuple(head_base), "top", tuple(head_top))
bb = [body.matrix_world @ Vector(c) for c in body.bound_box]
top_z = max(v.z for v in bb)
print("BODY top z", top_z)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 85
cam_data.sensor_fit = 'VERTICAL'
cam_data.sensor_height = 36
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
# frame from just above the hair line down to the upper chest
z_hi = top_z + 0.047          # matched to char_a.png: eyes ~37 % from top, eye-to-chin ~29 % of height
z_lo = z_hi - 0.396
span = z_hi - z_lo
dist = span * cam_data.lens / cam_data.sensor_height
cz = (z_hi + z_lo) / 2
cam.location = (0.0, -dist + head_base.y, cz)
cam.rotation_euler = (1.5707963, 0.0, 0.0)
print("CAM", tuple(cam.location), "dist", dist)

# --- look: flat gray workbench, like the reference clips ---
engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
print("ENGINES", engines)
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'MATERIAL'
sh.show_cavity = True
sh.show_shadows = False
scene.display.render_aa = '16'
world = bpy.data.worlds.new("W")
scene.world = world
world.color = (0.32, 0.32, 0.33)
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'

def check(frame):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    kb = body.evaluated_get(dg).data.shape_keys.key_blocks
    print("FRAME", frame, "eyeBlinkLeft", round(kb["eyeBlinkLeft"].value, 3), "eyeBlinkRight", round(kb["eyeBlinkRight"].value, 3))

for f in (1, 31, 34, 40):
    check(f)

if mode == "still":
    scene.render.image_settings.file_format = 'PNG'
    for f in (1, 32, 34):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(outdir, "still_%03d.png" % f)
        bpy.ops.render.render(write_still=True)
else:
    ims = scene.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = 'VIDEO'
    ims.file_format = 'FFMPEG'
    ff = scene.render.ffmpeg
    ff.format = 'MPEG4'
    ff.codec = 'H264'
    ff.constant_rate_factor = 'HIGH'
    ff.audio_codec = 'NONE'
    scene.render.filepath = os.path.join(outdir, "blink_ref_%d_" % FRAMES)
    bpy.ops.render.render(animation=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, "blink_test.blend"))
print("DONE")
