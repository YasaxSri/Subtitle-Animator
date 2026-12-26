#YasaxSri
import argparse
from pathlib import Path
import cv2
import numpy as np

CHAR = "❚"

def parse_args():
    p = argparse.ArgumentParser(description="Video -> coloured text-art subtitles")
    p.add_argument("video")
    p.add_argument("-o", "--output", help=".ass or .srt (default: <video>.ass)")
    p.add_argument("--cols", type=int, default=48, help="characters per row")
    p.add_argument("--rows", type=int, help="rows per frame (default: from aspect ratio)")
    p.add_argument("--fps", type=float, default=5, help="animation frames per second")
    p.add_argument("--start", type=float, default=0, help="start time, seconds")
    p.add_argument("--end", type=float, help="end time, seconds")
    p.add_argument("--threshold", type=int, default=40,
                   help="cells darker than this (0-255) are hidden")
    p.add_argument("--levels", type=int, default=8,
                   help="shades per colour channel; lower = smaller file")
    p.add_argument("--invert", action="store_true",
                   help="hide BRIGHT cells instead (dark subject, light background)")
    p.add_argument("--mono", metavar="RRGGBB", help="single colour, e.g. FFFFFF")
    p.add_argument("--font", default="DejaVu Sans", help="ASS font name")
    a = p.parse_args()
    if a.cols < 1 or a.fps <= 0 or not 2 <= a.levels <= 256:
        p.error("need --cols >= 1, --fps > 0, --levels 2..256")
    return a


def read_frames(cap, fps, start, end):
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = 1 / fps
    index, slot = 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = index / src_fps
        index += 1
        if end is not None and t >= end:
            break
        due = start + slot * step
        if t + 1e-6 < due:
            continue
        first = slot
        while start + slot * step <= t + 1e-6:
            slot += 1
        t0, t1 = start + first * step, start + slot * step
        if end is not None:
            t1 = min(t1, end)
        yield t0, t1, frame


def to_grid(frame, a):
    small = cv2.resize(frame, (a.cols, a.rows), interpolation=cv2.INTER_AREA)
    gray = small.max(axis=2)  
    visible = gray <= 255 - a.threshold if a.invert else gray >= a.threshold
    step = 255 / (a.levels - 1)
    q = np.rint(np.rint(small / step) * step).astype(int)
    grid = []
    for y in range(a.rows):
        row = []
        for x in range(a.cols):
            b, g, r = q[y, x]
            row.append((a.mono or f"{r:02X}{g:02X}{b:02X}") if visible[y, x] else None)
        grid.append(row)
    return grid


def runs(row):
    """Group neighbouring cells of the same colour: [(colour, count), ...]."""
    out = []
    for c in row:
        if out and out[-1][0] == c:
            out[-1][1] += 1
        else:
            out.append([c, 1])
    return out


def ass_row(row):
    parts = []
    for colour, n in runs(row):
        if colour is None:   
            parts.append(r"{\alpha&HFF&}" + CHAR * n)
        else:                
            bgr = colour[4:] + colour[2:4] + colour[:2]
            parts.append(rf"{{\alpha&H00&\c&H{bgr}&}}" + CHAR * n)
    return "".join(parts)


def srt_frame(grid):
    lines = []
    for row in grid:
        lit = [i for i, c in enumerate(row) if c]
        if not lit:
            lines.append("\u00a0")   
            continue
        
        trim = min(lit[0], len(row) - 1 - lit[-1])
        row = row[trim:len(row) - trim]
        
        cells = [c or "000000" for c in row]
        lines.append("".join(f'<font color="#{c}">{CHAR * n}</font>'
                             for c, n in runs(cells)))
    return "\n".join(lines)


def timestamp(t, ass):
    unit = 100 if ass else 1000
    n = round(t * unit)
    h, n = divmod(n, 3600 * unit)
    m, n = divmod(n, 60 * unit)
    s, f = divmod(n, unit)
    return f"{h}:{m:02}:{s:02}.{f:02}" if ass else f"{h:02}:{m:02}:{s:02},{f:03}"


def ass_header(a, width, height):
    size = height / a.rows
    scale_x = round((width / a.cols) / (size * 0.715) * 100)
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Art,{a.font},{size:.2f},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,{scale_x},100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def main():
    a = parse_args()
    out = Path(a.output) if a.output else Path(a.video).with_suffix(".ass")
    ass = out.suffix.lower() == ".ass"
    if not ass and out.suffix.lower() != ".srt":
        raise SystemExit("Output must end in .ass or .srt")
    if a.mono:
        a.mono = a.mono.lstrip("#").upper()

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open video: {a.video}")

    count = 0
    with out.open("w", encoding="utf-8") as f:
        for t0, t1, frame in read_frames(cap, a.fps, a.start, a.end):
            h, w = frame.shape[:2]
            if count == 0:
                a.rows = a.rows or max(1, round(a.cols * h / w * 0.715))
                if ass:
                    f.write(ass_header(a, w, h))
            grid = to_grid(frame, a)
            count += 1
            if ass:
                text = r"\N".join(ass_row(r) for r in grid)
                f.write(f"Dialogue: 0,{timestamp(t0, True)},{timestamp(t1, True)},"
                        f"Art,,0,0,0,,{text}\n")
            else:
                f.write(f"{count}\n{timestamp(t0, False)} --> {timestamp(t1, False)}\n"
                        f"{srt_frame(grid)}\n\n")
    cap.release()
    if not count:
        raise SystemExit("No frames in that time range.")
    print(f"Wrote {count} frames ({a.cols}x{a.rows}) to {out}")


if __name__ == "__main__":
    main()
