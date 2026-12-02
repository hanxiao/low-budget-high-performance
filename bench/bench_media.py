#!/usr/bin/env python3
"""Standardized GPU benchmark for Image, Video, TTS, and Music generation models."""
import argparse, gc, json, os, statistics, subprocess, sys, time, traceback
os.environ["HF_HOME"] = "/opt/hf_cache"
os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "0"
import torch

PROMPT_IMG = "A minimal studio product photograph of a brushed aluminum mechanical watch resting on warm limestone, soft directional daylight, sharp focus"
PROMPT_VID = "Slow cinematic tracking shot of ocean waves breaking against black volcanic cliffs at golden hour, mist rising in warm sunlight, film grain"
PROMPT_TTS = "The cheapest GPU per million tokens is rarely the card with the highest peak bandwidth. In practice, memory bandwidth per dollar and speculative decoding depth determine the real serving frontier."
PROMPT_MUSIC_TAGS = "indie electronic, warm analog synth, crisp drums, upbeat, 120 bpm, studio mix"
PROMPT_MUSIC_LYRICS = "[verse]\nNeon lines across the evening rain\nQuiet hum inside the midnight train\n[chorus]\nKeep the signal clear until the dawn\nEvery light is glowing on and on"

def gpu_meta():
    name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    total_gb = round(torch.cuda.get_device_properties(0).total_memory / 2**30, 2) if torch.cuda.is_available() else 0
    return {"gpu": name, "vram_gib": total_gb, "torch": torch.__version__}

def reset_mem():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

def peak_vram_gib():
    if not torch.cuda.is_available():
        return 0.0
    return round(torch.cuda.max_memory_allocated() / 2**30, 2)

def pick_dtype():
    # T4 (SM75) does not have native bf16 tensor cores; use fp16 on SM<80, bf16 on SM>=80
    if torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 8:
        return torch.bfloat16
    return torch.float16

def save_res(out_dir, tag, payload):
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, f"{tag}.json")
    payload["tag"] = tag
    payload["hardware"] = gpu_meta()
    payload["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    json.dump(payload, open(p, "w"), indent=2)
    print(f"[DONE] {tag}: {json.dumps({k:v for k,v in payload.items() if k in ('status','sec_median','rtf_median','peak_vram_gib','error')})}", flush=True)

def bench_image(out_dir, tier, model_id, short_tag, steps, guidance, size=1024, offload=False):
    tag = f"{tier}-img-{short_tag}"
    print(f"[START] {tag} ({model_id}, steps={steps}, offload={offload})", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        from diffusers import DiffusionPipeline
        dtype = pick_dtype()
        pipe = DiffusionPipeline.from_pretrained(model_id, torch_dtype=dtype)
        if offload:
            pipe.enable_model_cpu_offload()
        else:
            pipe.to("cuda")
        load_s = round(time.time() - t0, 1)

        def run_once():
            kw = dict(prompt=PROMPT_IMG, width=size, height=size, num_inference_steps=steps)
            if guidance is not None:
                kw["guidance_scale"] = guidance
            gen = torch.Generator("cuda" if not offload else "cpu").manual_seed(42)
            kw["generator"] = gen
            torch.cuda.synchronize()
            s = time.time()
            _ = pipe(**kw).images[0]
            torch.cuda.synchronize()
            return time.time() - s

        # Warmup
        _ = run_once()
        times = [run_once() for _ in range(3)]
        med = round(statistics.median(times), 3)
        save_res(out_dir, tag, {
            "category": "image", "model": model_id, "status": "ok",
            "resolution": f"{size}x{size}", "steps": steps, "offload": offload,
            "dtype": str(dtype), "load_s": load_s,
            "sec_runs": [round(x, 3) for x in times], "sec_median": med,
            "imgs_per_hr": round(3600.0 / med, 1),
            "peak_vram_gib": peak_vram_gib(),
        })
        del pipe
    except Exception as e:
        save_res(out_dir, tag, {"category": "image", "model": model_id, "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def bench_video(out_dir, tier, model_id, short_tag, width, height, frames, fps, steps, offload=False):
    tag = f"{tier}-vid-{short_tag}"
    print(f"[START] {tag} ({model_id}, {width}x{height}x{frames}f, steps={steps}, offload={offload})", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        from diffusers import DiffusionPipeline
        dtype = pick_dtype()
        pipe = DiffusionPipeline.from_pretrained(model_id, torch_dtype=dtype)
        if hasattr(pipe, "vae") and hasattr(pipe.vae, "enable_tiling"):
            pipe.vae.enable_tiling()
        if offload:
            pipe.enable_model_cpu_offload()
        else:
            pipe.to("cuda")
        load_s = round(time.time() - t0, 1)

        def run_once():
            kw = dict(prompt=PROMPT_VID, width=width, height=height, num_frames=frames, num_inference_steps=steps)
            torch.cuda.synchronize()
            s = time.time()
            _ = pipe(**kw)
            torch.cuda.synchronize()
            return time.time() - s

        # 1 warmup + 2 timed runs (video clips are 15-120s each)
        w = run_once()
        times = [run_once(), run_once()]
        med = round(statistics.median(times), 2)
        clip_sec = round(frames / float(fps), 2)
        save_res(out_dir, tag, {
            "category": "video", "model": model_id, "status": "ok",
            "resolution": f"{width}x{height}", "frames": frames, "fps": fps, "clip_sec": clip_sec,
            "steps": steps, "offload": offload, "dtype": str(dtype), "load_s": load_s,
            "warmup_s": round(w, 2), "sec_runs": [round(x, 2) for x in times], "sec_median": med,
            "clips_per_hr": round(3600.0 / med, 2),
            "peak_vram_gib": peak_vram_gib(),
        })
        del pipe
    except Exception as e:
        save_res(out_dir, tag, {"category": "video", "model": model_id, "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def bench_kokoro(out_dir, tier):
    tag = f"{tier}-tts-kokoro-82m"
    print(f"[START] {tag}", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        from kokoro import KPipeline
        import numpy as np
        pipe = KPipeline(lang_code="a", device="cuda")
        load_s = round(time.time() - t0, 1)
        def run_once():
            torch.cuda.synchronize()
            s = time.time()
            chunks = [audio for _, _, audio in pipe(PROMPT_TTS, voice="af_heart")]
            torch.cuda.synchronize()
            wall = time.time() - s
            samples = sum(len(c) for c in chunks)
            return wall, samples / 24000.0
        _ = run_once()
        runs = [run_once() for _ in range(5)]
        wall_med = round(statistics.median([x[0] for x in runs]), 4)
        aud_sec = round(runs[0][1], 2)
        rtf = round(aud_sec / wall_med, 1)
        chars_per_sec = round(len(PROMPT_TTS) / wall_med, 1)
        save_res(out_dir, tag, {
            "category": "audio", "sub": "tts", "model": "hexgrad/Kokoro-82M", "status": "ok",
            "load_s": load_s, "prompt_chars": len(PROMPT_TTS), "audio_sec": aud_sec,
            "sec_median": wall_med, "rtf_median": rtf, "chars_per_sec": chars_per_sec,
            "peak_vram_gib": peak_vram_gib(),
        })
        del pipe
    except Exception as e:
        save_res(out_dir, tag, {"category": "audio", "sub": "tts", "model": "hexgrad/Kokoro-82M", "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def bench_chatterbox(out_dir, tier):
    tag = f"{tier}-tts-chatterbox"
    print(f"[START] {tag}", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        from chatterbox.tts import ChatterboxTTS
        model = ChatterboxTTS.from_pretrained(device="cuda")
        load_s = round(time.time() - t0, 1)
        def run_once():
            torch.cuda.synchronize()
            s = time.time()
            wav = model.generate(PROMPT_TTS)
            torch.cuda.synchronize()
            wall = time.time() - s
            aud_sec = wav.shape[-1] / float(model.sr)
            return wall, aud_sec
        _ = run_once()
        runs = [run_once() for _ in range(3)]
        wall_med = round(statistics.median([x[0] for x in runs]), 3)
        aud_sec = round(statistics.median([x[1] for x in runs]), 2)
        rtf = round(aud_sec / wall_med, 2)
        chars_per_sec = round(len(PROMPT_TTS) / wall_med, 1)
        save_res(out_dir, tag, {
            "category": "audio", "sub": "tts", "model": "ResembleAI/chatterbox", "status": "ok",
            "load_s": load_s, "prompt_chars": len(PROMPT_TTS), "audio_sec": aud_sec,
            "sec_median": wall_med, "rtf_median": rtf, "chars_per_sec": chars_per_sec,
            "peak_vram_gib": peak_vram_gib(),
        })
        del model
    except Exception as e:
        save_res(out_dir, tag, {"category": "audio", "sub": "tts", "model": "ResembleAI/chatterbox", "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def bench_qwen3_tts(out_dir, tier):
    tag = f"{tier}-tts-qwen3-1.7b"
    print(f"[START] {tag}", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        from qwen_tts import Qwen3TTSModel
        dtype = pick_dtype()
        model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", device_map="cuda:0", dtype=dtype)
        load_s = round(time.time() - t0, 1)
        def run_once():
            torch.cuda.synchronize()
            s = time.time()
            wavs, sr = model.generate_custom_voice(text=PROMPT_TTS, language="English", speaker="Ryan")
            torch.cuda.synchronize()
            wall = time.time() - s
            aud_sec = len(wavs[0]) / float(sr)
            return wall, aud_sec
        _ = run_once()
        runs = [run_once() for _ in range(3)]
        wall_med = round(statistics.median([x[0] for x in runs]), 3)
        aud_sec = round(statistics.median([x[1] for x in runs]), 2)
        rtf = round(aud_sec / wall_med, 2)
        chars_per_sec = round(len(PROMPT_TTS) / wall_med, 1)
        save_res(out_dir, tag, {
            "category": "audio", "sub": "tts", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", "status": "ok",
            "load_s": load_s, "prompt_chars": len(PROMPT_TTS), "audio_sec": aud_sec,
            "sec_median": wall_med, "rtf_median": rtf, "chars_per_sec": chars_per_sec,
            "peak_vram_gib": peak_vram_gib(),
        })
        del model
    except Exception as e:
        save_res(out_dir, tag, {"category": "audio", "sub": "tts", "model": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def bench_acestep(out_dir, tier):
    tag = f"{tier}-music-acestep"
    print(f"[START] {tag}", flush=True)
    reset_mem()
    t0 = time.time()
    try:
        # Try ACE-Step 1.5 handler or ACE-Step v1 pipeline
        try:
            from acestep.pipeline_ace_step import ACEStepPipeline
            dtype = "bfloat16" if pick_dtype() == torch.bfloat16 else "float16"
            pipe = ACEStepPipeline(checkpoint_dir=None, dtype=dtype, cpu_offload=False)
            pipe.load_checkpoint()
            load_s = round(time.time() - t0, 1)
            def run_once():
                torch.cuda.synchronize()
                s = time.time()
                pipe(audio_duration=60.0, prompt=PROMPT_MUSIC_TAGS, lyrics=PROMPT_MUSIC_LYRICS, infer_step=27, save_path="/tmp/acestep_out.wav")
                torch.cuda.synchronize()
                return time.time() - s, 60.0
            model_name = "ACE-Step/ACE-Step-v1-3.5B"
        except Exception:
            from acestep.handler import AceStepHandler
            h = AceStepHandler()
            h.initialize_service(project_root="/opt/hf_cache", config_path="acestep-v15-turbo", device="cuda")
            load_s = round(time.time() - t0, 1)
            def run_once():
                torch.cuda.synchronize()
                s = time.time()
                h.generate_music(captions=PROMPT_MUSIC_TAGS, lyrics=PROMPT_MUSIC_LYRICS, audio_duration=60.0, inference_steps=8)
                torch.cuda.synchronize()
                return time.time() - s, 60.0
            model_name = "ACE-Step/Ace-Step1.5"
        _ = run_once()
        runs = [run_once() for _ in range(3)]
        wall_med = round(statistics.median([x[0] for x in runs]), 3)
        aud_sec = runs[0][1]
        rtf = round(aud_sec / wall_med, 2)
        save_res(out_dir, tag, {
            "category": "audio", "sub": "music", "model": model_name, "status": "ok",
            "load_s": load_s, "audio_sec": aud_sec,
            "sec_median": wall_med, "rtf_median": rtf,
            "peak_vram_gib": peak_vram_gib(),
        })
    except Exception as e:
        save_res(out_dir, tag, {"category": "audio", "sub": "music", "model": "ACE-Step", "status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}"})
    reset_mem()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", required=True)
    ap.add_argument("--out", default="/opt/results")
    ap.add_argument("--suite", default="small", choices=["t4", "mid24", "full96"])
    a = ap.parse_args()

    # 1. Audio & TTS (fast, runs on every GPU!)
    bench_kokoro(a.out, a.tier)
    bench_qwen3_tts(a.out, a.tier)
    bench_chatterbox(a.out, a.tier)
    bench_acestep(a.out, a.tier)

    # 2. Image Generation (1024x1024)
    if a.suite == "t4":
        bench_image(a.out, a.tier, "black-forest-labs/FLUX.2-klein-4B", "flux2-klein-4b", steps=4, guidance=1.0, offload=False)
        bench_image(a.out, a.tier, "Tongyi-MAI/Z-Image-Turbo", "z-image-turbo", steps=8, guidance=0.0, offload=True)
    elif a.suite == "mid24":
        bench_image(a.out, a.tier, "black-forest-labs/FLUX.2-klein-4B", "flux2-klein-4b", steps=4, guidance=1.0, offload=False)
        bench_image(a.out, a.tier, "Tongyi-MAI/Z-Image-Turbo", "z-image-turbo", steps=8, guidance=0.0, offload=False)
        bench_image(a.out, a.tier, "Qwen/Qwen-Image-2.1-Turbo", "qwen-image-2.1-turbo", steps=8, guidance=None, offload=True)
        # Video on 24 GB
        bench_video(a.out, a.tier, "Wan-AI/Wan2.2-TI2V-5B-Diffusers", "wan22-ti2v-5b-720p", width=1280, height=704, frames=121, fps=24, steps=30, offload=True)
    elif a.suite == "full96":
        bench_image(a.out, a.tier, "black-forest-labs/FLUX.2-klein-4B", "flux2-klein-4b", steps=4, guidance=1.0, offload=False)
        bench_image(a.out, a.tier, "Tongyi-MAI/Z-Image-Turbo", "z-image-turbo", steps=8, guidance=0.0, offload=False)
        bench_image(a.out, a.tier, "Qwen/Qwen-Image-2.1-Turbo", "qwen-image-2.1-turbo", steps=8, guidance=None, offload=False)
        bench_image(a.out, a.tier, "Qwen/Qwen-Image-2.1", "qwen-image-2.1", steps=40, guidance=None, offload=False)
        # Video on 96 GB
        bench_video(a.out, a.tier, "Wan-AI/Wan2.2-TI2V-5B-Diffusers", "wan22-ti2v-5b-720p", width=1280, height=704, frames=121, fps=24, steps=30, offload=False)
        bench_video(a.out, a.tier, "Wan-AI/Wan2.2-T2V-A14B-Diffusers", "wan22-t2v-a14b-480p", width=832, height=480, frames=81, fps=16, steps=30, offload=False)
        bench_video(a.out, a.tier, "hunyuanvideo-community/HunyuanVideo-1.5-Diffusers-480p_t2v", "hunyuanvideo-1.5-480p", width=832, height=480, frames=81, fps=16, steps=30, offload=False)

    open(os.path.join(a.out, "media_done"), "w").write("ok\n")
    print("[SUITE] ALL DONE!", flush=True)

if __name__ == "__main__":
    main()
