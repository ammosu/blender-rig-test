"""Step-by-step "puppeteering" performances for DA Rig: one control is dragged at a time
and the pose accumulates. Run inside a live Blender session:

    SEG = "A"; exec(open(this_file).read())

Each step is (frame_start, frame_end, {channel: target}); values stay until changed again.
STEP_BONES (set by apply) maps frame -> control bones being dragged, for viewport highlighting.
"""
import bpy
from math import radians

CH = {
    "lidL": ("Lid.L", "location", 1), "lidR": ("Lid.R", "location", 1),
    "browInL": ("BrowInner.L", "location", 1), "browInR": ("BrowInner.R", "location", 1),
    "browOutL": ("BrowOuter.L", "location", 1), "browOutR": ("BrowOuter.R", "location", 1),
    "cheekL": ("Cheek.L", "location", 1), "cheekR": ("Cheek.R", "location", 1),
    "noseL": ("Nose.L", "location", 1), "noseR": ("Nose.R", "location", 1),
    "cornerL": ("MouthCorner.L", "location", 1), "cornerR": ("MouthCorner.R", "location", 1),
    "upLipL": ("UpperLip.L", "location", 1), "upLipR": ("UpperLip.R", "location", 1),
    "loLipL": ("LowerLip.L", "location", 1), "loLipR": ("LowerLip.R", "location", 1),
    "mouthX": ("Mouth", "location", 0), "pucker": ("Mouth", "location", 2),
    "jaw": ("Jaw", "location", 1), "jawX": ("Jaw", "location", 0),
    "tongue": ("Tongue", "location", 2),
    "pitch": ("head", "rotation_euler", 0), "yaw": ("head", "rotation_euler", 1), "roll": ("head", "rotation_euler", 2),
}
DEG = {"pitch", "yaw", "roll"}

SEGMENTS = {
    # A: build a crooked smirk, then turn it into a snarl, one control at a time
    "A": [
        (8, 22, {"cornerL": 0.010}),                       # pull one mouth corner up
        (26, 38, {"browOutR": 0.008}),                     # raise the opposite brow
        (42, 56, {"roll": 8, "yaw": 8}),                   # tilt and turn the head
        (60, 73, {"jaw": -0.014}),                         # open the jaw
        (77, 89, {"upLipL": 0.008, "upLipR": 0.008}),      # lift the upper lip, teeth show
        (93, 104, {"noseL": 0.006, "noseR": 0.006}),       # wrinkle the nose
        (108, 120, {"browInL": -0.005, "browInR": -0.005, "browOutR": -0.002}),  # pull the brows down
    ],
    # B: jaw drops, tongue comes out, eyes widen, jaw swings, one eye closes, head tilts
    "B": [
        (6, 22, {"jaw": -0.028}),                          # drag the jaw all the way down
        (26, 40, {"tongue": 0.046}),                       # pull the tongue out
        (44, 55, {"lidL": 0.005, "lidR": 0.005}),          # open the eyes wide
        (59, 70, {"browInL": 0.008, "browInR": 0.008, "browOutL": 0.008, "browOutR": 0.008}),  # brows up
        (74, 86, {"jawX": 0.012}),                         # swing the jaw sideways
        (90, 100, {"lidL": -0.008}),                       # close one eye
        (104, 118, {"roll": -9, "yaw": -6}),               # tilt the head the other way
    ],
}


def apply(seg):
    arm = bpy.data.objects["DA_Rig"]
    ad = arm.animation_data
    if ad and ad.action:
        old = ad.action
        ad.action = None
        bpy.data.actions.remove(old)
    for b in arm.pose.bones:
        b.location = (0, 0, 0)
        if b.rotation_mode == "QUATERNION":
            b.rotation_quaternion = (1, 0, 0, 0)
        else:
            b.rotation_euler = (0, 0, 0)

    def key(name, v, f):
        bone, prop, idx = CH[name]
        pb = arm.pose.bones[bone]
        getattr(pb, prop)[idx] = radians(v) if name in DEG else v
        pb.keyframe_insert(prop, index=idx, frame=f)

    cur = {n: 0.0 for n in CH}
    for n in CH:
        key(n, 0.0, 1)
    step_bones = {}
    for f0, f1, tgt in SEGMENTS[seg]:
        for n, v in tgt.items():
            key(n, cur[n], f0)
            key(n, v, f1)
            cur[n] = v
        for f in range(f0, f1 + 1):
            step_bones[f] = sorted({CH[n][0] for n in tgt})
    for n in CH:
        key(n, cur[n], 124)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 124
    sc.frame_set(1)
    print("applied", seg, len(SEGMENTS[seg]), "steps")
    return step_bones


STEP_BONES = apply(SEG)
