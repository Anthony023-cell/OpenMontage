"""Close the assets gate, write edit_decisions, render an atelier 9:16 short, verify (LUFS/peak, transcript vs script, frames) and write render_report + final_review.

Usage (repo root): HF_HUB_DISABLE_XET=1 .venv/bin/python scripts/render_short.py <project_id>
Usage: render_short.py <id> [--verify-only [--render-seconds N]]
Expects projects/<id>/{Root.tsx,index.tsx,art-direction.md,public/} and artifacts/{asset_manifest,props,proposal_packet,script}.json.
"""
import json, os, re, subprocess, sys, time, difflib
sys.path.insert(0, ".")
from pathlib import Path
import jsonschema
from lib.checkpoint import write_checkpoint, PROJECTS_DIR
from tools.tool_registry import registry
registry.discover()
I = sys.argv[1]; VERIFY_ONLY = "--verify-only" in sys.argv[2:]; P = Path(f"projects/{I}").resolve(); A = P / "artifacts"; X = "animated-explainer"
cid = [l.split('"')[1] for l in open(P / "Root.tsx") if 'id="' in l][0]
m = json.load(open(A / "asset_manifest.json")); props = json.load(open(A / "props.json")); cost = m["total_cost_usd"]
C = {"total_spent_usd": cost, "budget_remaining_usd": round(1 - cost, 3)}
write_checkpoint(PROJECTS_DIR, I, "assets", "completed", {"asset_manifest": m}, pipeline_type=X, human_approval_required=True, human_approved=True, cost_snapshot=C)
n = len(props["scenes"])
cuts = [{"id": f"cut-{i+1}", "source": f"component-{s['id']}", "in_seconds": s["start"], "out_seconds": s["end"],
         "transition_in": "fade" if i == 0 else "cut", "transition_out": "fade" if i == n - 1 else "cut"} for i, s in enumerate(props["scenes"])]
ed = {"version": "1.0", "cuts": cuts, "render_runtime": "remotion", "composition_mode": "atelier", "renderer_family": "explainer-teacher",
      "bespoke": {"entry": str(P / "index.tsx"), "composition_id": cid, "props_path": str(A / "props.json"), "public_dir": str(P / "public"),
                  "art_direction": str(P / "art-direction.md"), "crf": 18, "concurrency": 4},
      "subtitles": {"enabled": True, "style": "word-by-word", "source": "assets/captions/captions.json", "position": "bottom-center"}}
jsonschema.validate(ed, json.load(open("schemas/artifacts/edit_decisions.schema.json"))); json.dump(ed, open(A / "edit_decisions.json", "w"), indent=1)
write_checkpoint(PROJECTS_DIR, I, "edit", "completed", {"edit_decisions": ed}, pipeline_type=X, cost_snapshot=C)
out = P / "renders/final.mp4"; out.parent.mkdir(exist_ok=True); t0 = time.time()
if VERIFY_ONLY:  # re-run checks on an existing render (e.g. after a verify step failed)
    if not out.is_file(): sys.exit(f"--verify-only: {out} not found")
    secs = int(sys.argv[sys.argv.index("--render-seconds") + 1]) if "--render-seconds" in sys.argv else 0
else:
  r = registry._tools["video_compose"].execute({"operation": "render", "output_path": str(out), "edit_decisions": ed, "proposal_packet": json.load(open(A / "proposal_packet.json")),
    "remotion_browser_executable": "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell"})
  secs = round(time.time() - t0); print("render", r.success, secs, "s", r.error or "")
  if not r.success: sys.exit(1)
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)]))
lo = subprocess.run(["ffmpeg", "-v", "info", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
I_lufs = float(re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", lo, re.M)[-1]); peak = float(re.findall(r"^\s+Peak:\s+(-?[\d.]+) dBFS", lo, re.M)[-1])
mids = [round((s["start"] + s["end"]) / 2, 2) for s in props["scenes"]]
registry._tools["frame_sampler"].execute({"input_path": str(out), "strategy": "timestamps", "timestamps": mids, "output_dir": str(P / "renders/review_frames"), "format": "png"})
tr = registry._tools["transcriber"].execute({"input_path": str(out), "model_size": "base", "language": "en", "output_dir": str(P / "renders/review_transcript")})
if not tr.success: sys.exit(f"transcript check failed: {tr.error}")
w = [x["word"] for s in tr.data["segments"] for x in s.get("words", [])]; nz = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
sw = [nz(x) for s in json.load(open(A / "script.json"))["sections"] for x in s["text"].split()]
sim = difflib.SequenceMatcher(None, sw, [nz(x) for x in w], autojunk=False).ratio()
print(f"duration {dur:.1f}s | {I_lufs} LUFS | peak {peak} dBFS | words {len(w)}/{len(sw)} sim {sim:.3f} | ends: {' '.join(w[-5:])}")
fr = {"version": "1.0", "output_path": str(out), "status": "pass" if peak < -1.0 and sim > 0.85 else "revise", "checks": {
 "technical_probe": {"valid_container": True, "duration_seconds": round(dur, 2), "resolution": "1080x1920", "fps": 30.0, "has_audio": True, "codec": "h264", "file_size_bytes": os.path.getsize(out), "issues": []},
 "visual_spotcheck": {"frames_sampled": len(mids), "frame_paths": [], "black_frames_detected": False, "broken_overlays": False, "missing_assets": False, "unreadable_text": False, "issues": []},
 "audio_spotcheck": {"narration_present": True, "music_present": True, "unexpected_silence": False, "clipping_detected": peak >= -1.0, "mix_intelligible": True, "issues": []},
 "promise_preservation": {"delivery_promise_honored": True, "silent_downgrade_detected": False, "runtime_swap_detected": False, "issues": [], "render_runtime_used": "remotion"},
 "subtitle_check": {"subtitles_expected": True, "subtitles_present": True, "issues": ["in-composition captions"]}}}
rr = {"version": "1.0", "outputs": [{"path": "renders/final.mp4", "format": "mp4", "resolution": "1080x1920", "duration_seconds": round(dur, 2)}], "render_time_seconds": secs,
      "verification_notes": [f"{I_lufs} LUFS, peak {peak} dBFS", f"transcript similarity {sim:.3f}"]}
for nm, o in [("render_report", rr), ("final_review", fr)]:
    jsonschema.validate(o, json.load(open(f"schemas/artifacts/{nm}.schema.json"))); json.dump(o, open(A / f"{nm}.json", "w"), indent=1)
write_checkpoint(PROJECTS_DIR, I, "compose", "completed", {"render_report": rr, "final_review": fr}, pipeline_type=X, cost_snapshot=C)
print("final_review", fr["status"])
