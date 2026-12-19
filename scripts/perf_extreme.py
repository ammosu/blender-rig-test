"""Extreme facial performances for DA Rig, applied inside a live Blender session.

Usage (in Blender):  SEG = "A" or "B"; exec(open(this_file).read())
Each pose is (frame_in, frame_out, {channel: value}); channels not listed are 0.
Location values are metres on the control bone, head values are degrees.
"""
import bpy
from math import radians

# channel name -> (bone, property, index)
CH = {
    "lidL": ("Lid.L", "location", 1), "lidR": ("Lid.R", "location", 1),
    "browInL": ("BrowInner.L", "location", 1), "browInR": ("BrowInner.R", "location", 1),
    "browOutL": ("BrowOuter.L", "location", 1), "browOutR": ("BrowOuter.R", "location", 1),
    "cheekL": ("Cheek.L", "location", 1), "cheekR": ("Cheek.R", "location", 1),
    "noseL": ("Nose.L", "location", 1), "noseR": ("Nose.R", "location", 1),
    "cornerL": ("MouthCorner.L", "location", 1), "cornerR": ("MouthCorner.R", "location", 1),
    "stretchL": ("MouthCorner.L", "location", 0), "stretchR": ("MouthCorner.R", "location", 0),
    "upLipL": ("UpperLip.L", "location", 1), "upLipR": ("UpperLip.R", "location", 1),
    "loLipL": ("LowerLip.L", "location", 1), "loLipR": ("LowerLip.R", "location", 1),
    "mouthX": ("Mouth", "location", 0), "mouthY": ("Mouth", "location", 1), "pucker": ("Mouth", "location", 2),
    "jaw": ("Jaw", "location", 1), "jawX": ("Jaw", "location", 0), "jawFwd": ("Jaw", "location", 2),
    "tongue": ("Tongue", "location", 2),
    "eyeX": ("EyeTarget", "location", 0), "eyeY": ("EyeTarget", "location", 1),
    "pitch": ("head", "rotation_euler", 0), "yaw": ("head", "rotation_euler", 1), "roll": ("head", "rotation_euler", 2),
}
DEG = {"pitch", "yaw", "roll"}


def both(name, v):
    return {name + "L": v, name + "R": v}


def merge(*ds):
    out = {}
    for d in ds:
        out.update(d)
    return out


SNEER = merge(both("nose", 0.006), both("upLip", 0.008), both("browIn", -0.004), both("browOut", -0.003))

SEGMENTS = {
    # A: smirk -> other-side smirk -> big laugh -> disgust -> snarl
    "A": [
        (1, 4, {}),
        (7, 9, both("lid", -0.008)),
        (12, 12, {}),
        (18, 34, {"cornerL": 0.010, "cheekL": 0.007, "mouthX": 0.007, "browOutR": 0.008,
                  "lidL": -0.003, "lidR": -0.001, "roll": 7, "yaw": 9, "pitch": 2}),
        (41, 56, {"cornerR": 0.010, "cheekR": 0.007, "mouthX": -0.007, "browOutL": 0.008, "upLipR": 0.007,
                  "jaw": -0.006, "lidR": -0.003, "roll": -7, "yaw": -10, "pitch": 2}),
        (62, 80, merge(both("corner", 0.010), both("cheek", 0.008), both("upLip", 0.006), both("browIn", 0.004),
                       both("lid", -0.003), {"jaw": -0.019, "pitch": -7, "roll": 3})),
        (87, 99, merge(SNEER, both("corner", -0.004), both("loLip", -0.006), both("cheek", 0.006),
                       {"jaw": -0.008, "pitch": 5, "yaw": 5})),
        (105, 124, merge(SNEER, both("loLip", -0.008), both("cheek", 0.007),
                         {"stretchL": 0.007, "stretchR": -0.007, "jaw": -0.013, "jawX": 0.006,
                          "pitch": 3, "yaw": -4, "roll": 5, "lidL": 0.002, "lidR": 0.002})),
    ],
    # B: growl -> scream -> tongue out -> tongue + jaw swing + wink -> pucker -> smirk
    "B": [
        (1, 5, {}),
        (11, 26, merge(SNEER, both("loLip", -0.008), both("cheek", 0.006),
                       {"stretchL": 0.006, "stretchR": -0.006, "jaw": -0.006, "pitch": 7,
                        "lidL": 0.001, "lidR": 0.001})),
        (32, 48, merge(SNEER, both("loLip", -0.006), both("lid", 0.004),
                       {"stretchL": 0.005, "stretchR": -0.005, "jaw": -0.030, "pitch": -6})),
        (54, 72, merge(both("browIn", 0.008), both("browOut", 0.008), both("lid", 0.005), both("loLip", -0.005),
                       {"jaw": -0.027, "tongue": 0.046, "roll": 7, "pitch": 2})),
        (77, 83, merge(both("browOut", 0.006), {"jaw": -0.024, "tongue": 0.046, "jawX": 0.012, "mouthX": 0.006,
                                                  "yaw": 9, "roll": 4, "lidL": -0.008, "cheekL": 0.007})),
        (88, 93, merge(both("browOut", 0.006), {"jaw": -0.024, "tongue": 0.046, "jawX": -0.012, "mouthX": -0.006,
                                                  "yaw": -9, "roll": -4, "lidR": 0.003, "lidL": 0.003})),
        (99, 106, merge(both("browIn", 0.005), {"pucker": 0.008, "eyeX": 0.05, "roll": -3, "pitch": 3})),
        (113, 124, {"cornerL": 0.010, "cheekL": 0.006, "mouthX": 0.006, "browOutR": 0.008,
                    "lidL": -0.002, "roll": 5, "yaw": 5}),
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
    for f_in, f_out, pose in SEGMENTS[seg]:
        unknown = set(pose) - set(CH)
        assert not unknown, unknown
        for f in sorted({f_in, f_out}):
            for name, (bone, prop, idx) in CH.items():
                v = pose.get(name, 0.0)
                if name in DEG:
                    v = radians(v)
                pb = arm.pose.bones[bone]
                getattr(pb, prop)[idx] = v
                pb.keyframe_insert(prop, index=idx, frame=f)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 124
    sc.frame_set(1)
    print("applied", seg, len(SEGMENTS[seg]), "poses")


apply(SEG)
