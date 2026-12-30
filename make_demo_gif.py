"""Builds a real animated GIF demo walkthrough from the live captured v2 UI screenshots (PIL only)."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "report_assets"
OUT_GIF = ROOT / "DRIVE_UPLOAD_FOLDER" / "TraceLock_v2_Demo_Walkthrough.gif"

STEPS = [
    ("v2_01_empty_state.png", "Step 1 — Honest Empty State & Live Assessment Progress Timeline", 2800),
    ("v2_03_py_ast_security.png", "Step 2 — Python AST Analysis + 4/4 Live Sandbox Security Probes", 3200),
    ("v2_04_js_ast.png", "Step 3 — Multi-Language Support: JavaScript Checkout (cartguard_js)", 3000),
    ("v2_05_fault_sandbox.png", "Step 4 — Subtle Bug Injection: Baseline PASS -> Real FAIL Traceback", 3200),
    ("v2_06_trace_editor_feedback.png", "Step 5 — Q1-Q5 Reasoning Defense + Prominent Live Patch Editor (PASS 6/6)", 3400),
    ("v2_07_ed25519_receipt.png", "Step 6 — Ed25519 Signed Receipt + 100-pt Rubric + Evidence Confidence", 3400),
    ("v2_08_public_verify_tamper.png", "Step 7 — Public Verify: 1-Byte Score Edit Triggers TAMPER DETECTED", 2800),
    ("v2_09_public_verify_valid.png", "Step 8 — Public Verify: Original JSON Matches Ed25519 Public Key", 3000),
]

W, H = 1280, 760
BAR_H = 54


def load_font(size: int):
    for name in ("arialbd.ttf", "segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main() -> None:
    font = load_font(22)
    frames = []
    durations = []

    for fname, caption, dur in STEPS:
        p = ASSETS / fname
        if not p.exists():
            continue
        src = Image.open(p).convert("RGB")
        # Fit screenshot cleanly inside (W, H - BAR_H) preserving aspect ratio on soft background
        canvas = Image.new("RGB", (W, H), (243, 247, 246))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, W, BAR_H], fill=(0, 51, 53))
        draw.rectangle([0, BAR_H - 4, W, BAR_H], fill=(140, 214, 0))
        draw.text((22, 14), caption, fill=(255, 255, 255), font=font)

        max_w, max_h = W - 24, H - BAR_H - 18
        ratio = min(max_w / src.width, max_h / src.height)
        nw, nh = max(1, int(src.width * ratio)), max(1, int(src.height * ratio))
        resized = src.resize((nw, nh), Image.Resampling.LANCZOS)
        ox = (W - nw) // 2
        oy = BAR_H + 9 + (max_h - nh) // 2
        canvas.paste(resized, (ox, oy))
        frames.append(canvas.quantize(colors=128))
        durations.append(dur)

    OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUT_GIF,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"Created {OUT_GIF} ({OUT_GIF.stat().st_size} bytes, {len(frames)} frames)")


if __name__ == "__main__":
    main()
