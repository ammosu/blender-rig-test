import bpy, sys, os

argv = sys.argv[sys.argv.index("--") + 1:]
asset, outdir = argv[0], argv[1]
os.makedirs(outdir, exist_ok=True)
print("BLENDER", bpy.app.version_string)

with bpy.data.libraries.load(asset, link=False) as (src, dst):
    print("COLLECTIONS", list(src.collections))
    print("TEXTS", list(src.texts))
    print("OBJECTS", len(src.objects), "ACTIONS", list(src.actions))
    dst.collections = ["DA_Rig"]
    dst.texts = list(src.texts)

col = dst.collections[0]
bpy.context.scene.collection.children.link(col)
for t in dst.texts:
    if t is None:
        continue
    p = os.path.join(outdir, t.name.replace("/", "_") + ".txt")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(t.as_string())
    print("TEXT", t.name, len(t.as_string()), "use_module", t.use_module)

for o in col.all_objects:
    print("OBJ", o.name, o.type, "parent", o.parent.name if o.parent else None,
          "dims", tuple(round(v, 3) for v in o.dimensions), "loc", tuple(round(v, 3) for v in o.matrix_world.translation))
    if o.type == 'MESH':
        sk = o.data.shape_keys
        print("   verts", len(o.data.vertices), "mats", [m.name if m else None for m in o.data.materials],
              "mods", [(m.type, m.name) for m in o.modifiers])
        if sk:
            print("   SHAPEKEYS", [k.name for k in sk.key_blocks])
            ad = sk.animation_data
            if ad:
                for fc in ad.drivers:
                    d = fc.driver
                    print("   DRV", fc.data_path, d.type, repr(d.expression),
                          [(v.name, v.type, [(t.id.name if t.id else None, t.bone_target, t.transform_type, t.data_path) for t in v.targets]) for v in d.variables])
    if o.type == 'ARMATURE':
        print("   BONECOLS", [(c.name, c.is_visible, len(c.bones)) for c in o.data.collections_all])
        for c in o.data.collections_all:
            if c.name.startswith("DA") or c.name.startswith("Face"):
                print("   COL", c.name, [b.name for b in c.bones])
        print("   PROPS", {k: (o[k] if not hasattr(o[k], "to_dict") else "dict") for k in o.keys()})
        ad = o.animation_data
        if ad:
            exprs = set()
            for fc in ad.drivers:
                if fc.driver.type == 'SCRIPTED':
                    exprs.add(fc.driver.expression)
            print("   ARM DRIVERS", len(ad.drivers), "scripted exprs", sorted(exprs)[:40])
        for name in ("head", "neck", "JawFollow", "shoulder.L", "shoulder.R"):
            pb = o.pose.bones.get(name)
            if pb:
                print("   PB", name, pb.rotation_mode, "head", tuple(round(v, 3) for v in (o.matrix_world @ pb.head)))
print("CAMERAS", [o.name for o in bpy.data.objects if o.type == 'CAMERA'])
print("DONE")
