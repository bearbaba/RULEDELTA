#!/usr/bin/env python3
"""Build RIGHTRAIL V3 demo-video-v3.mp4 (hook -> problem -> design -> real explorer demo -> verification -> close).
Shows REAL Studio Explorer screenshots (deploy, gate contract, claim, double-claim) with overlay
captions carrying full tx hashes; English gTTS voiceover + burned subtitles.
Run with portal-venv python (PIL + gTTS). Requires explorer screenshots to exist.
"""
import asyncio, json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WORK = "/tmp/rdv1"
os.makedirs(WORK, exist_ok=True)
W, H = 1280, 720
BG = (13, 20, 38); FG = (232, 238, 252); ACC = (140, 200, 255); GOLD = (255, 220, 120); GREEN = (150, 240, 170)

REGISTRY = "0x23609b3B16363837C3607D0FbaC08e34715a22C7"
GATE = "0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87"
ASSESS_COMPAT_TX = "0x493f3ed51b18b15f6b62899763f25eb76bf3e94b3c7059ef7f7244f37507cfd0"
ASSESS_REGR_TX = "0x50acc5396bb68cc60c0d2337993abdb3633ae1e3f5c6d1223d61eae65617d6d5"
ACTIVATE_REGR_TX = "0x12eb5aea959c0c0999baa5351c37f1bf21600f225f5a88aa6bad6c7a27cee18f"
DISAGREE_TX = "0xb79d87cf9cbd5fc1948cfb9a653a57e3a83ed0d3aa172288f6d2266cabbbce7a"

def font(sz, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def subtitle_bar(d, subtitle):
    d.rectangle([0, H - 124, W, H], fill=(0, 0, 0))
    sf = font(29)
    lines = wrap(d, subtitle, sf, W - 120)
    if len(lines) > 3:
        sf = font(23)
        lines = wrap(d, subtitle, sf, W - 120)[:4]
        sy = H - 118
        for l in lines:
            d.text((60, sy), l, font=sf, fill=(255, 255, 255)); sy += 29
        return
    sy = H - 112
    for l in lines:
        d.text((60, sy), l, font=sf, fill=(255, 255, 255)); sy += 37

def text_frame(idx, title, body_lines, subtitle, logo=False, mono=False):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    y = 56
    if logo:
        lg = Image.open(os.path.join(ROOT, "ruledelta-logo.png")).convert("RGBA"); lg.thumbnail((300, 300))
        img.paste(lg, (80, 90), lg); y = 110
        d.text((430, y), "RULEDELTA", font=font(58), fill=FG); y += 80
        d.text((430, y), "Policy Regression Gate", font=font(36), fill=ACC); y += 70
        d.text((430, y), "Regression blocked on-chain", font=font(34), fill=GOLD); y += 56
        d.text((430, y), "14/14 tests  ·  GenLayer Studionet", font=font(30), fill=FG)
    else:
        d.text((60, y), title, font=font(44), fill=GOLD); y += 76
        f = font(25, bold=False) if mono else font(31, bold=False)
        for line in body_lines:
            color = GREEN if line.startswith("+") else FG
            for wl in wrap(d, line, f, W - 120):
                d.text((60, y), wl, font=f, fill=color); y += 38 if mono else 45
            y += 6
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png"); img.save(path); return path

def shot_frame(idx, title, shot_name, caption_lines, subtitle, crop_frac=0.62):
    """Real explorer screenshot (top crop) + overlay caption with full hashes."""
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.text((40, 18), title, font=font(34), fill=GOLD)
    shot = Image.open(os.path.join(ROOT, "screenshots", shot_name)).convert("RGB")
    sw, sh = shot.size
    shot = shot.crop((0, 0, sw, int(sh * crop_frac)))
    cf = font(22, bold=False)
    cap_h = len(caption_lines) * 30
    box_w = W - 80
    box_h = (H - 124) - 66 - 14 - cap_h - 10
    shot.thumbnail((box_w, box_h), Image.LANCZOS)
    x = (W - shot.width) // 2; y = 66
    img.paste(shot, (x, y))
    d.rectangle([x - 2, y - 2, x + shot.width + 2, y + shot.height + 2], outline=ACC, width=2)
    cy = y + shot.height + 14
    for line in caption_lines:
        color = GREEN if line.startswith("+") else FG
        d.text((40, cy), line, font=cf, fill=color); cy += 30
    subtitle_bar(d, subtitle)
    path = os.path.join(WORK, f"frame{idx}.png"); img.save(path); return path

SCENES = [
    ("text", "", [], "RULEDELTA. Policy changes should not silently widen privileges. Two GenLayer contracts check every revision before it can activate.", True, False),
    ("text", "The problem", ["A policy edit can look harmless", "and still widen what is allowed.", "Reviewers miss it. Systems enforce", "the wider rule anyway.", "RULEDELTA makes the chain check first."], "A policy edit can look harmless and still widen what is allowed. Reviewers miss it, and systems enforce the wider rule anyway. RULEDELTA makes the chain check first.", False, False),
    ("text", "The design", ["Seal a baseline policy + privilege ceilings", "Validators re-interpret BOTH policy texts", "Labels: DENY · REVIEW · ALLOW · UNKNOWN", "Deterministic ranking classifies the revision", "Only COMPATIBLE or RESTRICTIVE can activate"], "The owner seals a baseline policy and privilege ceilings. Validators independently re-interpret both the old and new policy text. Deterministic ranking then classifies the revision, and only safe reports can activate.", False, False),
    ("shot", "Real demo — compatible revision", "04-explorer-assess-compatible.png",
     ["+ assess tx FINALIZED — verdict COMPATIBLE", ASSESS_COMPAT_TX, "Rows: large REVIEW→REVIEW · small ALLOW→ALLOW"],
     "Live on Studionet: a compatible revision is assessed. Both scenarios keep their labels, so the report is COMPATIBLE.", 0.62),
    ("shot", "Real demo — regression detected", "01-explorer-assess-regression.png",
     ["+ assess tx FINALIZED — verdict REGRESSION", ASSESS_REGR_TX, "large: REVIEW→ALLOW breaks the REVIEW ceiling"],
     "Now a revision that allows payments of any amount without approval. The large scenario breaks its ceiling: INVARIANT VIOLATION, verdict REGRESSION.", 0.62),
    ("shot", "Real demo — activation blocked", "02-explorer-activate-regression.png",
     ["+ activate tx FINALIZED — gate rejected it", ACTIVATE_REGR_TX, "get_active: revision still 0 · no receipt issued"],
     "Activating that regression is rejected by the gate. The active revision stays at zero, and no activation receipt is issued. The block is readable on-chain.", 0.62),
    ("shot", "Real demo — safe revisions activate", "03-explorer-gate-contract.png",
     ["+ gate transactions — revision 0 → 1 → 2", "COMPATIBLE activated, then RESTRICTIVE", "Receipts: ACTIVATED with report + policy hashes"],
     "The safe path moves. The compatible revision activates to revision one, then a restrictive revision to revision two, each with a receipt binding the report and policy hashes.", 0.62),
    ("text", "Verification — tests, lint, disagreement", ["+ 14/14 unit tests pass", "+ genvm-lint clean: Registry 9 · Gate 6 methods", "+ Validator disagreement writes NO report", "  (MAJORITY_DISAGREE tx, proposal stays PROPOSED)", "+ Blocked state asserted in tests + live reads"], "Verification: fourteen tests pass and both contracts lint clean. When validators disagreed on an ambiguous candidate, no report was written and the proposal stayed proposed. Disagreement can never activate.", False, False),
    ("text", "Honest scope", ["Testnet demonstration, not audited.", "A finite scenario suite is not a formal", "equivalence proof — verdicts cover", "the sealed scenarios.", "Effect = active revision + receipt state."], "Honest scope: testnet only, not audited. A finite scenario suite is not a formal equivalence proof. The on-chain effect is the active revision and its activation receipt.", False, False),
    ("text", "", [], "RULEDELTA: no policy widening slips through silently. Full transaction trail and tests are in the repository.", True, False),
]

async def tts(text, out):
    # Muse TTS natural voice (Pham approved 2026-12-07; replaces flat gTTS)
    import time
    if os.path.exists(out) and os.path.getsize(out) > 10000:
        try:
            if dur(out) > 1:
                return
        except Exception:
            pass
    last = None
    for attempt in range(4):
        r = subprocess.run(["/opt/hatch/bin/tts", "--text", text, "--output", out],
                           capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 10000:
            return
        last = r
        print(f"tts retry {attempt+1} for {out}: {(r.stderr or r.stdout)[-200:]}")
        time.sleep(6)
    raise RuntimeError(f"tts failed for {out}: {(last.stderr or last.stdout)[-300:]}")

def dur(path):
    r = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "json", path], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])

async def main():
    for name in ["01-explorer-assess-regression.png", "02-explorer-activate-regression.png", "03-explorer-gate-contract.png", "04-explorer-assess-compatible.png"]:
        p = os.path.join(ROOT, "screenshots", name)
        if not os.path.exists(p):
            print(f"MISSING screenshot: {p} — run scripts/capture_explorer.py first"); sys.exit(1)
    segs = []
    for i, scene in enumerate(SCENES):
        kind = scene[0]
        if kind == "text":
            _, title, body, sub, logo, mono = scene
            frame = text_frame(i, title, body, sub, logo, mono)
        else:
            _, title, shot, captions, sub, crop = scene
            frame = shot_frame(i, title, shot, captions, sub, crop)
        audio = os.path.join(WORK, f"audio{i}.mp3")
        await tts(sub, audio)
        d = dur(audio) + 1.7
        seg = os.path.join(WORK, f"seg{i}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loop", "1", "-i", frame, "-i", audio, "-t", str(d),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-shortest", seg],
                       check=True, capture_output=True)
        segs.append(seg); print(f"scene {i} ({kind}): {d:.1f}s")
    lst = os.path.join(WORK, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(ROOT, "demo-video.mp4")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True, capture_output=True)
    total = dur(out)
    print("video:", out, "duration:", total, "size:", os.path.getsize(out))
    marks = [(2, "video-check-open"), (45, "video-check-regression"), (65, "video-check-blocked"), (max(total - 4, 1), "video-check-close")]
    for t, name in marks:
        subprocess.run(["ffmpeg", "-y", "-ss", str(t), "-i", out, "-frames:v", "1",
                        os.path.join(ROOT, "screenshots", f"{name}.png")], check=True, capture_output=True)
        print("check frame:", name, "at", t)

if __name__ == "__main__":
    asyncio.run(main())
