#!/usr/bin/env python3
"""Found-tape diary lyric video for 'amy learns to hold herself'."""

from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path("/home/fredrick-sunculture/Music/amy learns to hold herself/master")
BUILD = ROOT / "video_build"
CARDS = BUILD / "cards"
SEGS = BUILD / "segments"
OUT = BUILD / "out"
FONTS = BUILD / "fonts"

MASTER = ROOT / "amy_draft_master_v2.wav"
CAT = ROOT / "video_2026-11-23_21-34-05.mp4"
FINAL = OUT / "amy_learns_to_hold_herself_found_tape.mp4"

W, H = 1280, 1024
FPS = 24
DURATION = 88.0

CAVEAT = str(FONTS / "Caveat.ttf")
VT323 = str(FONTS / "VT323.ttf")


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def tape_grain(img: Image.Image, amount: float = 0.08, seed: int = 0) -> Image.Image:
    rng = random.Random(seed)
    noise = Image.new("L", img.size, 0)
    px = noise.load()
    for y in range(0, img.size[1], 2):
        for x in range(0, img.size[0], 2):
            v = rng.randint(0, 255)
            px[x, y] = v
            if x + 1 < img.size[0]:
                px[x + 1, y] = v
            if y + 1 < img.size[1]:
                px[x, y + 1] = v
                if x + 1 < img.size[0]:
                    px[x + 1, y + 1] = v
    noise = noise.filter(ImageFilter.GaussianBlur(0.6))
    noise_rgb = Image.merge("RGB", (noise, noise, noise))
    return Image.blend(img.convert("RGB"), noise_rgb, amount)


def soft_vignette(img: Image.Image, strength: float = 0.45) -> Image.Image:
    img = img.convert("RGB")
    overlay = Image.new("RGB", img.size, (0, 0, 0))
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    margin = int(min(img.size) * 0.08)
    draw.ellipse(
        (-margin, -margin, img.size[0] + margin, img.size[1] + margin),
        fill=int(255 * (1 - strength)),
    )
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    # invert so edges are dark
    inv = Image.eval(mask, lambda p: 255 - p)
    return Image.composite(overlay, img, inv)


def draw_osd(draw: ImageDraw.ImageDraw, t: float, rec: bool = True) -> None:
    osd = font(VT323, 36)
    small = font(VT323, 28)
    # REC blink ~1.2s cycle
    if rec and (int(t * 1.6) % 2 == 0):
        draw.ellipse((48, 42, 68, 62), fill=(220, 40, 40))
        draw.text((78, 34), "REC", font=osd, fill=(220, 40, 40))
    else:
        draw.text((78, 34), "REC", font=osd, fill=(90, 90, 90))

    mm = int(t // 60)
    ss = int(t % 60)
    ff = int((t % 1) * FPS)
    draw.text((W - 260, 34), f"{mm:02d}:{ss:02d}:{ff:02d}", font=osd, fill=(230, 230, 210))
    draw.text((48, H - 70), "NOV.23.2026", font=small, fill=(200, 200, 180))
    draw.text((W - 220, H - 70), "SIDE A  ·  SP", font=small, fill=(200, 200, 180))


def wrap_lines(text: str, fnt: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    dummy = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for w in words:
        trial = (cur + " " + w).strip()
        if dummy.textlength(trial, font=fnt) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [text]


def make_black_card(
    lines: list[str],
    path: Path,
    *,
    subtitle: str | None = None,
    t_stamp: float = 0.0,
    emphasize: int | None = None,
    title_mode: bool = False,
) -> None:
    img = Image.new("RGB", (W, H), (8, 8, 10))
    # faint paper scrap
    paper = Image.new("RGB", (920, 520), (28, 26, 22))
    paper = ImageEnhance.Brightness(paper).enhance(0.95)
    paper = tape_grain(paper, 0.12, seed=hash(str(path)) % 10_000)
    img.paste(paper, ((W - 920) // 2, (H - 520) // 2 - 20))

    draw = ImageDraw.Draw(img)
    if title_mode:
        big = font(CAVEAT, 78)
        mid = font(CAVEAT, 44)
        tiny = font(VT323, 30)
        y = H // 2 - 140
        for i, line in enumerate(lines):
            f = big if i == 0 else mid
            bbox = draw.textbbox((0, 0), line, font=f)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) // 2, y), line, font=f, fill=(236, 228, 210))
            y += (bbox[3] - bbox[1]) + 18
        if subtitle:
            bbox = draw.textbbox((0, 0), subtitle, font=tiny)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) // 2, y + 30), subtitle, font=tiny, fill=(160, 150, 120))
    else:
        body = font(CAVEAT, 64)
        note = font(VT323, 26)
        y = (H - 520) // 2 + 70
        max_w = 820
        for i, raw in enumerate(lines):
            color = (245, 236, 214) if emphasize is None or i == emphasize else (120, 115, 100)
            size = 70 if emphasize is not None and i == emphasize else 58
            f = font(CAVEAT, size)
            for wrapped in wrap_lines(raw, f, max_w):
                bbox = draw.textbbox((0, 0), wrapped, font=f)
                tw = bbox[2] - bbox[0]
                draw.text(((W - tw) // 2, y), wrapped, font=f, fill=color)
                y += (bbox[3] - bbox[1]) + 10
            y += 18
        if subtitle:
            bbox = draw.textbbox((0, 0), subtitle, font=note)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) // 2, H - 140), subtitle, font=note, fill=(140, 130, 100))

    img = soft_vignette(img, 0.35)
    img = tape_grain(img, 0.06, seed=hash(str(path)) % 10_000)
    draw = ImageDraw.Draw(img)
    draw_osd(draw, t_stamp, rec=True)
    # rounded CRT-ish border hint
    draw.rounded_rectangle((18, 18, W - 19, H - 19), radius=28, outline=(30, 30, 28), width=3)
    img.save(path, "PNG")


def run(cmd: list[str]) -> None:
    print("+", " ".join(str(c) for c in cmd[:8]), "...")
    subprocess.run(cmd, check=True)


def extract_cat_segment(
    out: Path,
    start: float,
    dur: float,
    *,
    reverse: bool = False,
    speed: float = 1.0,
    fade: float = 0.35,
) -> None:
    """Extract a treated cat segment to exact duration `dur`."""
    vf_parts = [
        f"scale={W}:{H}:force_original_aspect_ratio=decrease",
        f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
        "eq=saturation=0.85:contrast=1.05:brightness=-0.02",
        "noise=alls=6:allf=t",
    ]
    if reverse:
        vf_parts.insert(0, "reverse")
    if abs(speed - 1.0) > 0.01:
        # setpts for video speed; duration adjusted by caller source length
        vf_parts.append(f"setpts=PTS/{speed}")
    if fade > 0:
        vf_parts.append(f"fade=t=in:st=0:d={fade}")
        vf_parts.append(f"fade=t=out:st={max(0.0, dur - fade)}:d={fade}")

    # Need enough source: cat is ~12.84s
    # If reverse, still use start on original before reverse is awkward —
    # simpler: trim first then reverse.
    filt = []
    filt.append(f"trim=start={start}:duration={max(dur * speed + 0.15, dur)}")
    filt.append("setpts=PTS-STARTPTS")
    if reverse:
        filt.append("reverse")
    if abs(speed - 1.0) > 0.01:
        filt.append(f"setpts=PTS/{speed}")
    filt.extend(
        [
            f"scale={W}:{H}:force_original_aspect_ratio=decrease",
            f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
            "eq=saturation=0.82:contrast=1.08:brightness=-0.03",
            "noise=alls=5:allf=t",
            f"fade=t=in:st=0:d={fade}",
            f"fade=t=out:st={max(0.0, dur - fade)}:d={fade}",
            f"fps={FPS}",
            f"trim=duration={dur}",
            "setpts=PTS-STARTPTS",
        ]
    )
    vf = ",".join(filt)
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(CAT),
            "-an",
            "-vf",
            vf,
            "-t",
            f"{dur:.3f}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            str(out),
        ]
    )


def card_to_video(png: Path, out: Path, dur: float, t0: float) -> None:
    """Hold a card, with blinking REC via regenerating is heavy — use ffmpeg overlay drawtext blink instead.
    Simpler: static card already has REC state baked for t0; add subtle zoom + grain flicker via noise.
    """
    vf = (
        f"scale={W}:{H},fps={FPS},"
        f"zoompan=z='1.0+0.012*on/{max(1, int(dur * FPS))}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(dur * FPS)}:s={W}x{H}:fps={FPS},"
        f"fade=t=in:st=0:d=0.25,fade=t=out:st={max(0.0, dur - 0.3)}:d=0.3,"
        f"noise=alls=3:allf=t,trim=duration={dur},setpts=PTS-STARTPTS"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-i",
            str(png),
            "-an",
            "-vf",
            vf,
            "-t",
            f"{dur:.3f}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            str(out),
        ]
    )


def make_line_cards(stanza_id: int, lines: list[str], t_base: float) -> list[Path]:
    paths = []
    for i, line in enumerate(lines):
        # show all lines dim, current emphasized — builds a diary note
        shown = lines[: i + 1]
        # pad previous as context: pass full list with emphasize
        p = CARDS / f"s{stanza_id}_l{i}.png"
        make_black_card(lines, p, t_stamp=t_base + i * 2.2, emphasize=i, subtitle="— tape diary —")
        # Actually rewrite so only revealed lines show
        make_black_card(shown, p, t_stamp=t_base + i * 2.2, emphasize=len(shown) - 1, subtitle="— tape diary —")
        paths.append(p)
    return paths


def concat_segments(paths: list[Path], out: Path) -> None:
    lst = SEGS / "concat.txt"
    with lst.open("w") as f:
        for p in paths:
            f.write(f"file '{p}'\n")
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(FPS),
            str(out),
        ]
    )


def mux_audio(video: Path, audio: Path, out: Path) -> None:
    run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out),
        ]
    )


def main() -> None:
    for d in (CARDS, SEGS, OUT):
        d.mkdir(parents=True, exist_ok=True)

    # --- Timeline (aligned to energy / silence map) ---
    # 0-4 title | 4-8 cat | 8-16 s1 | 16-19 cat | 19-27 s2 | 27-31 cat
    # 31-39 s3 | 39-43 cat/break | 43-52 s4 | 52-56 cat | 56-66 s5
    # 66-70 cat | 70-82 s6 | 82-88 end

    stanzas = [
        ["is it worth it?", "hear me now, is she worthy?", "we are changing"],
        ["is it working?", "you love your lover, is she worthy?", "are you trusted"],
        ["are you working", "your blood is capital for living", "is it working"],
        ["are we worthy", "10,000 years, i guess not worthy of seeing you", "is that working"],
        ["are you worthy", "10,000 years, i guess not worthy of seeing us", "its not working for us"],
        ["is it worth it?", "hear me now, am I worthy?", "i am changing"],
    ]

    # Title
    title_png = CARDS / "title.png"
    make_black_card(
        ["amy learns to hold herself"],
        title_png,
        subtitle="FOUND TAPE  ·  PLAYBACK 01",
        t_stamp=0.0,
        title_mode=True,
    )
    end_png = CARDS / "end.png"
    make_black_card(
        ["i am changing"],
        end_png,
        subtitle="END OF TAPE  ·  NOV.23.2026",
        t_stamp=85.0,
        title_mode=True,
    )

    pieces: list[Path] = []

    def add_card_vid(png: Path, name: str, dur: float, t0: float) -> None:
        # refresh OSD timestamp on card
        # (cards already stamped; regenerate with t0 if needed)
        vp = SEGS / f"{name}.mp4"
        card_to_video(png, vp, dur, t0)
        pieces.append(vp)

    def add_cat(name: str, start: float, dur: float, reverse: bool = False, speed: float = 1.0) -> None:
        vp = SEGS / f"{name}.mp4"
        extract_cat_segment(vp, start, dur, reverse=reverse, speed=speed)
        # burn OSD on cat segment
        osd_out = SEGS / f"{name}_osd.mp4"
        # blinking REC via drawtext enable
        # Use VT323 if drawtext can load it
        fontfile = VT323.replace("\\", "/").replace(":", "\\:")
        vf = (
            f"drawtext=fontfile='{fontfile}':text='REC':x=78:y=34:fontsize=36:"
            f"fontcolor=0xDC2828:enable='lt(mod(t*1.6\\,2)\\,1)',"
            f"drawtext=fontfile='{fontfile}':text='%{{pts\\:gmtime\\:0\\:%M\\:%S}}':x=w-260:y=34:fontsize=36:fontcolor=0xE6E6D2,"
            f"drawtext=fontfile='{fontfile}':text='NOV.23.2026':x=48:y=h-70:fontsize=28:fontcolor=0xC8C8B4,"
            f"drawtext=fontfile='{fontfile}':text='SIDE A  ·  SP':x=w-220:y=h-70:fontsize=28:fontcolor=0xC8C8B4"
        )
        # Also red REC dot via geq is hard; skip ellipse, text is enough
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(vp),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-an",
                str(osd_out),
            ]
        )
        pieces.append(osd_out)

    # Opening
    add_card_vid(title_png, "00_title", 4.0, 0.0)
    add_cat("01_cat", 0.4, 4.0, speed=0.85)

    # Stanza timings (start, total dur for 3 lines)
    stanza_blocks = [
        (8.0, 8.0),   # 8-16
        (19.0, 8.0),  # 19-27
        (31.0, 8.0),  # 31-39
        (43.0, 9.0),  # 43-52
        (56.0, 10.0), # 56-66
        (70.0, 12.0), # 70-82
    ]
    cat_between = [
        ("02_cat", 3.0, 3.0, False, 0.9),   # before s2: 16-19
        ("03_cat", 6.0, 4.0, True, 0.8),    # before s3: 27-31
        ("04_cat", 1.0, 4.0, False, 0.75),  # before s4: 39-43
        ("05_cat", 8.0, 4.0, False, 1.0),   # before s5: 52-56
        ("06_cat", 4.5, 4.0, True, 0.85),   # before s6: 66-70
    ]

    for si, ((t0, total), stanza) in enumerate(zip(stanza_blocks, stanzas)):
        if si > 0:
            name, start, dur, rev, spd = cat_between[si - 1]
            add_cat(name, start, dur, reverse=rev, speed=spd)

        # three line cards share the stanza duration
        line_durs = []
        # weight last line slightly longer
        if len(stanza) == 3:
            line_durs = [total * 0.28, total * 0.36, total * 0.36]
        else:
            line_durs = [total / len(stanza)] * len(stanza)

        revealed: list[str] = []
        t_cursor = t0
        for li, line in enumerate(stanza):
            revealed.append(line)
            png = CARDS / f"s{si}_l{li}.png"
            make_black_card(
                revealed,
                png,
                t_stamp=t_cursor,
                emphasize=li,
                subtitle="— tape diary —",
            )
            add_card_vid(png, f"s{si}_l{li}", line_durs[li], t_cursor)
            t_cursor += line_durs[li]

    # Final cat flash + end card
    add_cat("07_cat", 9.5, 3.0, reverse=False, speed=0.7)
    add_card_vid(end_png, "99_end", 3.0, 85.0)

    # Build concat
    silent = SEGS / "picture_only.mp4"
    concat_segments(pieces, silent)

    # Ensure length ~88 by padding/trimming against audio
    # Get duration
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(silent),
        ],
        text=True,
    ).strip()
    pic_dur = float(probe)
    print(f"picture duration: {pic_dur:.3f}s (target {DURATION})")

    adjusted = SEGS / "picture_adjusted.mp4"
    if pic_dur < DURATION - 0.05:
        pad = DURATION - pic_dur
        # freeze last frame
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(silent),
                "-vf",
                f"tpad=stop_mode=clone:stop_duration={pad}",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(adjusted),
            ]
        )
    elif pic_dur > DURATION + 0.05:
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(silent),
                "-t",
                str(DURATION),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(adjusted),
            ]
        )
    else:
        adjusted = silent

    mux_audio(adjusted, MASTER, FINAL)
    print(f"DONE → {FINAL}")


if __name__ == "__main__":
    main()
