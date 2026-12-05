#!/usr/bin/env python3
"""내일근무(shiftcal) 사이트 이미지: 앱 레포 docs/screenshots의 시뮬레이터 캡처(1206x2622) -> 카드 PNG·히어로 WebP·아이콘.
앱이 한국어 전용이라 en/ko 같은 그림. 스토어 스크린샷이 나오면 그것으로 바꾼다.
  python3 tools/make-shiftcal-images.py
"""
import subprocess
from pathlib import Path
from PIL import Image

APP = Path.home() / "Projects/mobile-apps/shift-calendar"
SHOTS = APP / "docs/screenshots"
SITE = Path(__file__).resolve().parent.parent
W, H = 560, 1216


def fit(src):
    im = Image.open(src).convert("RGB")
    return im.resize((W, round(im.height * W / im.width)), Image.LANCZOS).crop((0, 0, W, H))


def main():
    card = fit(SHOTS / "01-calendar-jybh.png")
    for l in ("en", "ko"):
        card.save(SITE / f"assets/shots/sc-calendar-{l}.png", optimize=True)
    hero = fit(SHOTS / "11-widgets-home.png")
    tmp = SITE / "assets/features/_tmp.png"
    hero.save(tmp)
    for l in ("en", "ko"):
        subprocess.run(["cwebp", "-quiet", "-q", "86", str(tmp), "-o", str(SITE / f"assets/features/hero-sc-widgets-{l}.webp")], check=True)
    tmp.unlink()
    Image.open(APP / "src/Assets.xcassets/AppIcon.appiconset/icon-1024.png").convert("RGB").resize((256, 256), Image.LANCZOS) \
        .save(SITE / "assets/apps/shiftcal.png", optimize=True)
    print("ok")


if __name__ == "__main__":
    main()
