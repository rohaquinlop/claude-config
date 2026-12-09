import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, sync_playwright
from playwright.sync_api import TimeoutError as PlaywrightTimeout

HERE = Path(__file__).parent
OUT = HERE / "video.mp4"
FPS = 30
WIDTH, HEIGHT = 1080, 1350
RETRIES = 5
STILLS = (14, 52, 67, 72, 95)
ELEVEN_URL = "https://api.elevenlabs.io/v1/text-to-speech"
ELEVEN_MODEL = "eleven_multilingual_v2"
ELEVEN_SPEED = 0.9


def frame(page: Page) -> bytes:
    """Retry on timeout: a sleeping laptop stalls Chromium mid-render."""
    for _ in range(RETRIES - 1):
        try:
            return page.screenshot(type="png")
        except PlaywrightTimeout:
            continue
    return page.screenshot(type="png")


def run(*args: str) -> str:
    return subprocess.run(
        args, check=True, capture_output=True, text=True
    ).stdout


def duration(path: Path) -> float:
    return float(
        run(
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "csv=p=0", str(path),
        )
    )  # fmt: skip


def synth(texts: list[str], voice: str, rate: int, work: Path) -> list[Path]:
    clips = []
    for i, text in enumerate(texts):
        clip = work / f"vo-{i:02d}.aiff"
        run("say", "-v", voice, "-r", str(rate), "-o", str(clip), text)
        clips.append(clip)
    return clips


def eleven(texts: list[str], voice_id: str, work: Path) -> list[Path]:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        sys.exit("ELEVENLABS_API_KEY is not set")
    clips = []
    for i, text in enumerate(texts):
        request = urllib.request.Request(
            f"{ELEVEN_URL}/{voice_id}?output_format=mp3_44100_128",
            data=json.dumps(
                {
                    "text": text,
                    "model_id": ELEVEN_MODEL,
                    "voice_settings": {"speed": ELEVEN_SPEED},
                }
            ).encode(),
            headers={"xi-api-key": key, "Content-Type": "application/json"},
        )
        clip = work / f"vo-{i:02d}.mp3"
        with urllib.request.urlopen(request, timeout=60) as response:
            clip.write_bytes(response.read())
        clips.append(clip)
    return clips


def encode_frames(page: Page, total: float, video: Path) -> None:
    ffmpeg = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            "-preset", "slow", "-movflags", "+faststart", str(video),
        ],
        stdin=subprocess.PIPE,
    )  # fmt: skip
    assert ffmpeg.stdin is not None
    for i in range(int(total * FPS)):
        page.evaluate(f"render({i / FPS})")
        ffmpeg.stdin.write(frame(page))
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        sys.exit("ffmpeg failed")


def mux(video: Path, clips: list[Path], cues: list[float], out: Path) -> None:
    inputs = [arg for clip in clips for arg in ("-i", str(clip))]
    delays = "".join(
        f"[{i + 1}:a]adelay={round(cue * 1000)}:all=1[a{i}];"
        for i, cue in enumerate(cues)
    )
    mixed = "".join(f"[a{i}]" for i in range(len(clips)))
    graph = (
        f"{delays}{mixed}amix=inputs={len(clips)}:normalize=0,"
        "loudnorm=I=-16:TP=-1.5,aresample=48000[a]"
    )
    run(
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(video), *inputs,
        "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart", str(out),
    )  # fmt: skip


def stills(page: Page) -> None:
    for t in STILLS:
        page.evaluate(f"render({t})")
        page.screenshot(path=str(HERE / f"still-{t:02d}.png"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stills", action="store_true")
    parser.add_argument("--voice", help="Voice name or ID; omit for no audio.")
    parser.add_argument("--tts", choices=("say", "elevenlabs"), default="say")
    parser.add_argument("--rate", type=int, default=175, help="Words/min.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        work = Path(tmp)
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto((HERE / "index.html").as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        clips: list[Path] = []
        cues: list[float] = []
        if args.voice:
            texts = page.evaluate("window.SEGS.map(g => g.say)")
            if args.tts == "elevenlabs":
                clips = eleven(texts, args.voice, work)
            else:
                clips = synth(texts, args.voice, args.rate, work)
            durs = [duration(c) for c in clips]
            cues = page.evaluate(f"setNarration({durs})")
        if args.stills:
            stills(page)
            return
        video = work / "video.mp4"
        encode_frames(page, float(page.evaluate("window.TOTAL")), video)
        browser.close()
        tmp_out = work / OUT.name
        if clips:
            mux(video, clips, cues, tmp_out)
        else:
            video.replace(tmp_out)
        tmp_out.replace(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
