"""Render one step-by-step segment two ways, inside a live Blender session:
  - clean Workbench video for the video model:  out/s<SEG>_ref_0001-0124.mp4
  - viewport capture with wireframe + control handles (PNG frames): out/s<SEG>_ov/####.png

    SEG = "A"; OV_FRAMES = None; CLEAN = True; exec(open(this_file).read())
"""
import bpy, os

ROOT = bpy.path.abspath("//").rstrip("\\/")  # folder of the open .blend = project root
exec(open(os.path.join(ROOT, "scripts", "perf_steps.py")).read())  # defines STEP_BONES, applies SEG

sc = bpy.context.scene
im = sc.render.image_settings
arm = bpy.data.objects["DA_Rig"]


def v3d():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                return w, a, next(r for r in a.regions if r.type == "WINDOW")


def select(names):
    for pb in arm.pose.bones:
        try:
            pb.select = pb.name in names
        except AttributeError:
            pb.bone.select = pb.name in names
        try:
            pb.custom_shape_wire_width = 4.0 if pb.name in names else 1.0
        except AttributeError:
            pass


def setup_view():
    for c in arm.data.collections_all:
        c.is_visible = c.name in {"DA Face", "Torso"}
    w, a, r = v3d()
    sp = a.spaces.active
    sp.region_3d.view_perspective = "CAMERA"
    sp.shading.type = "SOLID"
    sp.show_gizmo = False
    ov = sp.overlay
    ov.show_overlays = True
    ov.show_bones = True
    for k, v in dict(show_floor=False, show_axis_x=False, show_axis_y=False, show_axis_z=False, show_cursor=False,
                     show_extras=False, show_relationship_lines=False, show_text=False, show_stats=False,
                     show_object_origins=False, show_outline_selected=False, show_ortho_grid=False,
                     show_wireframes=True, wireframe_threshold=1.0, wireframe_opacity=0.3).items():
        try:
            setattr(ov, k, v)
        except Exception as e:
            print("skip", k, e)
    return w, a, r


def render_overlay(frames):
    outdir = os.path.join(ROOT, "out", f"s{SEG}_ov")
    os.makedirs(outdir, exist_ok=True)
    w, a, r = setup_view()
    old_path = sc.render.filepath
    im.media_type = "IMAGE"
    im.file_format = "PNG"
    try:
        for f in frames:
            sc.frame_set(f)
            select(STEP_BONES.get(f, []))
            sc.render.filepath = os.path.join(outdir, f"{f:04d}.png")
            with bpy.context.temp_override(window=w, area=a, region=r):
                bpy.ops.render.opengl(view_context=True, write_still=True)
    finally:
        im.media_type = "VIDEO"
        sc.render.filepath = old_path
    print("overlay frames:", len(frames), "format back to", im.file_format)


if CLEAN:
    sc.render.filepath = os.path.join(ROOT, "out", f"s{SEG}_ref_")
    bpy.ops.render.render(animation=True)
    print("clean render done")
render_overlay(list(OV_FRAMES or range(1, 125)))
select([])
sc.frame_set(1)
