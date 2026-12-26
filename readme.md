# Subtitle Animator
![Dancing kitten drawn with coloured ❚ characters](assets/demo.gif)

Turn any video into a coloured text-art animation made of subtitles. Each frame
becomes a grid of `❚` characters that plays in your video player.

![Source frame on the left, subtitle rendering on the right](assets/demoxd.png)

## Features

- Coloured output in **ASS** (recommended) or **SRT**
- Adjustable detail, frame rate and time range
- Hides dark backgrounds, or bright ones with `--invert`
- Single-colour mode

## Installation

Requires Python 3.8 or newer.

```bash
git clone https://github.com/YasaxSri/Subtitle-Animator.git
cd Subtitle-Animator
pip install -r requirements.txt
```

## Usage

```bash
python video2subs.py input.mp4                # writes input.ass next to the video
python video2subs.py input.mp4 -o out.srt     # writes SRT instead
python video2subs.py input.mp4 --start 27 --end 29 --fps 5 --cols 40
```

## Options

| Option | Default | Description |
|---|---|---|
| `-o`, `--output` | `<video>.ass` | Output file, ending in `.ass` or `.srt` |
| `--cols` | `48` | Characters per row |
| `--rows` | from aspect ratio | Rows per frame |
| `--fps` | `5` | Animation frames per second |
| `--start` | `0` | Start time in seconds |
| `--end` | end of video | End time in seconds |
| `--threshold` | `40` | Hide cells darker than this (0-255) |
| `--invert` | off | Hide bright cells instead |
| `--levels` | `8` | Shades per colour channel (2-256). Lower gives smaller files |
| `--mono` | off | Use one colour, for example `FFFFFF` |
| `--font` | `DejaVu Sans` | Font name for ASS output |

## Playing the result

Open the video in VLC or mpv and load the subtitle file:

```bash
mpv input.mp4 --sub-file=input.ass
```

To burn the animation over the video (needs FFmpeg with libass):

```bash
ffmpeg -i input.mp4 -vf ass=input.ass output.mp4
```

To render the animation alone on a black background, set `s` to the video's
size and `d` to its length in seconds:

```bash
ffmpeg -f lavfi -i color=black:s=1280x720:d=10 -vf ass=input.ass art.mp4
```

## ASS or SRT?

| | ASS | SRT |
|---|---|---|
| Colour | Yes | Depends on the player |
| Hidden cells | Transparent | Black inside a row |
| Alignment | Scaled to the video size | Depends on the player's font and size |

## Tips

- The layout is tuned for the DejaVu Sans font. With another font, the grid may
  not fill the frame exactly.
- Large `--cols` or `--fps` values make big files that some players struggle with.
- For a clearer silhouette, raise `--threshold` or use a video with a plain background.
