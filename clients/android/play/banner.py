#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The store's banner (banner.png, 1024 x 500) as a page: the spool and the name, with the app's steps in a phone before the FM-1. Open
it in a browser with a window of that size, and save what it shows.

  python3 clients/android/play/banner.py OUT.html        from the repository's top
"""
import base64
import sys
from pathlib import Path

PLAY = Path(__file__).resolve().parent
ROOT = PLAY.parents[2]
sys.path.insert(0, str(ROOT / "tools" / "installer_page"))
import drawings as draw  # noqa: E402

FONTS = (ROOT / "base" / "web" / "fonts").as_uri()
SHOT = base64.b64encode((PLAY / "phone-1-steps.png").read_bytes()).decode()

Path(sys.argv[1]).write_text(f"""<!doctype html><meta charset=utf-8><style>
@font-face{{font-family:C;font-weight:700;src:url({FONTS}/BarlowSemiCondensed-700.woff2)}}
@font-face{{font-family:C;font-weight:600;src:url({FONTS}/BarlowSemiCondensed-600.woff2)}}
*{{margin:0;box-sizing:border-box}} body{{width:1024px;height:500px;overflow:hidden;position:relative;background:#101014;color:#ebebee;font-family:C}}
.t{{position:absolute;left:64px;top:96px;width:330px}}
.t svg{{width:96px;height:auto;display:block;margin-bottom:28px}}
h1{{font:700 78px/1 C;letter-spacing:-.5px}}
p{{font:600 27px/1.25 C;margin-top:18px;color:#a2a2aa}}
.f{{position:absolute;left:452px;top:24px;width:500px;opacity:.95}} .f svg{{width:100%;height:auto;display:block}}
.p{{position:absolute;left:410px;top:182px;width:566px;padding:13px 19px;border-radius:34px;background:#000;border:3px solid #55555f;box-shadow:0 22px 60px #000c,0 0 0 9px #101014}}
.p img{{display:block;width:100%;border-radius:12px}}
</style><div class=f>{draw.alone(draw.fm1, draw.FM1_W, draw.FM1_H, 500)}</div><div class=p><img src="data:image/png;base64,{SHOT}"></div>
<div class=t>{draw.mark()}<h1>SPOOL-8</h1><p>Your FM-1<br>on a bigger screen</p></div>""", encoding="utf-8")
