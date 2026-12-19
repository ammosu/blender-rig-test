"""MiniMax H3 reference-to-video: one appearance image + one motion-reference clip.

  python r2v_gen.py --image char.png --video ref.mp4 -f prompt.txt [--size 480x864] [--frames 124]
                    [--steps 4] [--no-lora] [--seed N] [--name r2v_blink]

Needs ComfyUI at 127.0.0.1:8188 (start it with D:\\ComfyUI\\h3.bat or start-comfyui.bat).
In the prompt use <Picture 1> for the image and <Video 1> for the clip.
"""
import argparse, json, os, random, shutil, sys, time, urllib.request, urllib.error

ROOT = r"D:\ComfyUI"
URL = "http://127.0.0.1:8188"
UNET = "minimax_h3_ref2va_pruned_int8_convrot.safetensors"
LORA = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"


def api(path, data=None, timeout=30):
    req = urllib.request.Request(URL + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def stage(path):
    """Copy an input into ComfyUI/input and return its name there."""
    name = "rigref_" + os.path.basename(path)
    shutil.copyfile(path, os.path.join(ROOT, "input", name))
    return name


def build(a, prompt, seed, image_name, video_name):
    w, h = (int(x) for x in a.size.lower().split("x"))
    model = ["unet", 0]
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "vvae": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_int8_convrot.safetensors"}},
        "avae": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "img": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "vid": {"class_type": "LoadVideo", "inputs": {"file": video_name}},
        "vidc": {"class_type": "GetVideoComponents", "inputs": {"video": ["vid", 0]}},
        "cond": {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": {
            "clip": ["clip", 0], "vae": ["vvae", 0], "audio_vae": ["avae", 0], "prompt": prompt,
            "width": w, "height": h, "length": a.frames, "ref_image_size": a.ref_size,
            "ref_images.ref_image_0": ["img", 0], "ref_videos.ref_video_0": ["vidc", 0]}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "res_multistep"}},
        "run": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0], "sigmas": ["sched", 0], "latent_image": ["cond", 1]}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["run", 0], "vae": ["vvae", 0]}},
        "video": {"class_type": "CreateVideo", "inputs": {"images": ["dec", 0], "fps": 24}},
        "save": {"class_type": "SaveVideo", "inputs": {"video": ["video", 0], "filename_prefix": "video/" + a.name, "format": "auto", "codec": "auto"}},
    }
    if not a.no_lora:
        g["lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": model, "lora_name": LORA, "strength_model": 1.0}}
        model = ["lora", 0]
    steps = a.steps or (20 if a.no_lora else 4)
    g["sched"] = {"class_type": "BasicScheduler", "inputs": {"model": model, "scheduler": "simple", "steps": steps, "denoise": 1.0}}
    g["guider"] = {"class_type": "BasicGuider", "inputs": {"model": model, "conditioning": ["cond", 0]}}
    return g, steps


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", required=True)
    p.add_argument("--video", required=True)
    p.add_argument("-f", "--prompt-file", required=True)
    p.add_argument("--size", default="480x864")
    p.add_argument("--frames", type=int, default=124, help="17k+5 grid: 73, 90, 107, 124 ...")
    p.add_argument("--steps", type=int)
    p.add_argument("--no-lora", action="store_true", help="full 20-step sampling without the 4-step LoRA")
    p.add_argument("--ref-size", default="match", choices=["match", "max"])
    p.add_argument("--seed", type=int)
    p.add_argument("--name", default="r2v")
    a = p.parse_args()

    prompt = open(a.prompt_file, encoding="utf-8").read().strip()
    seed = a.seed if a.seed is not None else random.randrange(2**48)
    g, steps = build(a, prompt, seed, stage(a.image), stage(a.video))
    try:
        pid = api("/prompt", json.dumps({"prompt": g}).encode())["prompt_id"]
    except urllib.error.HTTPError as e:
        sys.exit("submit failed: " + e.read().decode()[:3000])
    print(f"queued seed={seed} {a.size} frames={a.frames} steps={steps}", flush=True)
    t0 = time.time()
    while True:
        time.sleep(5)
        h = api(f"/history/{pid}")
        if pid in h:
            break
    st = h[pid]["status"]
    if st.get("status_str") != "success":
        errs = [m[1] for m in st.get("messages", []) if m[0] == "execution_error"]
        sys.exit("failed: " + json.dumps(errs, ensure_ascii=False)[:3000])
    for out in h[pid]["outputs"].values():
        for f in out.get("images", []) + out.get("videos", []) + out.get("gifs", []):
            print(f"done in {time.time()-t0:.0f}s: " + os.path.join(ROOT, "output", f.get("subfolder", ""), f["filename"]), flush=True)


if __name__ == "__main__":
    main()
