#!/usr/bin/env python3
"""뎃레디(dadready) 사이트 이미지: 앱 레포 docs/screenshots의 시뮬레이터 캡처(1206x2622) -> 카드 PNG·히어로·밴드 WebP·아이콘.
앱이 한국어 전용이라 en/ko 같은 그림. 스토어 스크린샷이 바뀌면 다시 실행한다.
  python3 tools/make-dadready-images.py
"""
import subprocess
from pathlib import Path
from PIL import Image

APP = Path.home() / "Projects/mobile-apps/dad-prep"
SHOTS = APP / "docs/screenshots"
SITE = Path(__file__).resolve().parent.parent
W, H = 560, 1216

# 밴드 그림(600px 폭, 높이 = page.json의 h)
BANDS = {
    "dr-today": "03-today-pregnant",
    "dr-deadlines": "06-deadlines",
    "dr-roadmap": "37-roadmap",
}


def fit(src, w=W, h=H):
    im = Image.open(src).convert("RGB")
    return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).crop((0, 0, w, h))


def webp(im, name):
    tmp = SITE / "assets/features/_tmp.png"
    im.save(tmp)
    for l in ("en", "ko"):
        subprocess.run(["cwebp", "-quiet", "-q", "86", str(tmp), "-o", str(SITE / f"assets/features/{name}-{l}.webp")], check=True)
    tmp.unlink()


def main():
    card = fit(SHOTS / "03-today-pregnant.png")
    for l in ("en", "ko"):
        card.save(SITE / f"assets/shots/dr-today-{l}.png", optimize=True)
    webp(fit(SHOTS / "80-home-widgets-character.png"), "hero-dr-widgets")
    for name, src in BANDS.items():
        webp(fit(SHOTS / f"{src}.png", 600, 1304), name)
    Image.open(APP / "src/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png").convert("RGB").resize((256, 256), Image.LANCZOS) \
        .save(SITE / "assets/apps/dadready.png", optimize=True)
    print("ok")


if __name__ == "__main__":
    main()
