import subprocess
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
SRC = SITE / "footage/lab_game_long.mp4"
START, END, SPEED = 36.0, 132.0, 8.0


def main():
    out = SITE / "media/hero_full_game_8x.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(START), "-t", str(END - START), "-i", str(SRC),
                    "-vf", f"setpts=(PTS-STARTPTS)/{SPEED},fps=30,format=yuv420p", "-an",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-movflags", "+faststart", str(out)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.0", "-i", str(out), "-frames:v", "1", "-q:v", "3",
                    str(SITE / "media/hero_poster.jpg")], check=True)
    print(f"{END - START:.0f} s real time -> {(END - START) / SPEED:.1f} s at {SPEED:g}x: {out}")


if __name__ == "__main__":
    main()
