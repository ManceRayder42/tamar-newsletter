#!/usr/bin/env python3
"""Build a newsletter issue from its JSON content.

Usage:
    python3 build.py issues/2026-12/issue.json

Writes:
    docs/issues/<slug>/index.html   - the newsletter page (email-safe HTML, RTL)
    docs/issues/<slug>/poster.html  - the WhatsApp poster source (1080x1350)
    docs/issues/<slug>/poster.png   - the poster image, if Chrome is available
    docs/issues/<slug>/whatsapp.txt - the caption to post with the poster
    docs/index.html                 - redirect to the latest issue
"""
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

RED = "#E30613"
INK = "#1A1A1A"
MUTED = "#5F6368"
PAPER = "#FFFFFF"
BG = "#F4F1EE"
SOFT = "#FDF0EF"

FLAG_LABELS = {
    "lower_tier_journal": "ג'ורנל פחות מבוסס",
    "white_paper": "White paper – לא מאמר אקדמי שעבר ביקורת עמיתים",
    "industry_funded": "מחקר במימון יצרן",
    "preprint": "Preprint – טרם עבר ביקורת עמיתים",
    "small_sample": "מדגם קטן",
}

SIG_STYLES = {
    "significant": ("ממצאים מובהקים", "#1E7D45", "#E6F4EA"),
    "not_significant": ("ממצאים לא מובהקים", "#8A5A00", "#FFF4DC"),
    "mixed": ("ממצאים מעורבים", "#3B5BA9", "#E8EEFB"),
    "qualitative": ("מחקר איכותני / סקירה", MUTED, "#EFEFEF"),
}

FONT = "Heebo, 'Segoe UI', Arial, Helvetica, sans-serif"


def e(s):
    return html.escape(str(s or ""), quote=True)


def badge(text, fg, bg):
    return (
        f'<span style="display:inline-block;background:{bg};color:{fg};'
        f'font-size:12px;font-weight:600;line-height:18px;padding:2px 10px;'
        f'border-radius:999px;margin:0 0 4px 6px;">{e(text)}</span>'
    )


def article_html(a):
    sig = SIG_STYLES.get(a.get("significance"), None)
    badges = ""
    if a.get("study_type"):
        badges += badge(a["study_type"], INK, "#EDEDED")
    if sig:
        badges += badge(*sig)
    for f in a.get("flags", []):
        badges += badge("⚠ " + FLAG_LABELS.get(f, f), "#9A3412", "#FFEDD5")

    link_label = "למאמר המלא" if a.get("link_type") == "full_text" else "לתקציר המאמר"
    meta = " · ".join(x for x in [a.get("journal"), a.get("date")] if x)
    return f"""
<tr><td style="padding:0 0 18px 0;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="background:{PAPER};border-radius:14px;border:1px solid #ECE7E2;">
    <tr><td style="padding:20px 22px 18px 22px;">
      <div style="font-size:12px;color:{MUTED};margin:0 0 6px 0;direction:ltr;text-align:right;">{e(meta)}</div>
      <div style="font-size:18px;line-height:26px;font-weight:700;color:{INK};margin:0 0 4px 0;">{e(a.get("title_he"))}</div>
      <div style="font-size:13px;line-height:19px;color:{MUTED};margin:0 0 10px 0;direction:ltr;text-align:left;">{e(a.get("title_en"))}</div>
      <div style="margin:0 0 8px 0;">{badges}</div>
      <div style="font-size:15px;line-height:25px;color:{INK};margin:0 0 14px 0;">{e(a.get("summary"))}</div>
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="background:{SOFT};border-radius:10px;border-right:4px solid {RED};">
        <tr><td style="padding:12px 14px;font-size:14px;line-height:22px;color:{INK};">
          <strong style="color:{RED};">מה זה אומר לקליניקה: </strong>{e(a.get("clinic"))}
        </td></tr>
      </table>
      <div style="margin:14px 0 0 0;">
        <a href="{e(a.get("url"))}" target="_blank"
           style="color:{RED};font-weight:700;font-size:14px;text-decoration:none;">{link_label} ←</a>
      </div>
    </td></tr>
  </table>
</td></tr>"""


def section_html(s):
    arts = "".join(article_html(a) for a in s["articles"])
    return f"""
<tr><td style="padding:26px 0 12px 0;">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
    <td style="width:6px;background:{RED};border-radius:3px;">&nbsp;</td>
    <td style="padding:0 12px 0 0;font-size:21px;font-weight:800;color:{INK};">{e(s["title"])}</td>
  </tr></table>
</td></tr>
{arts}"""


def toc_html(sections):
    items = "".join(
        f'<li style="margin:0 0 4px 0;">{e(s["title"])} <span style="color:{MUTED};">({len(s["articles"])})</span></li>'
        for s in sections
    )
    return f'<ul style="margin:8px 0 0 0;padding:0 20px 0 0;font-size:14px;line-height:22px;color:{INK};">{items}</ul>'


def build_page(issue, slug):
    brand = CONFIG["brand"]
    total = sum(len(s["articles"]) for s in issue["sections"])
    sections = "".join(section_html(s) for s in issue["sections"])
    og_desc = e(issue.get("teaser") or brand["tagline"])
    page_url = brand.get("site_url", "").rstrip("/") + f"/issues/{slug}/"
    return f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(brand["name"])} · גיליון {e(issue["issue_number"])}</title>
<meta property="og:title" content="{e(brand["name"])} · גיליון {e(issue["issue_number"])} · {e(issue["date_label"])}">
<meta property="og:description" content="{og_desc}">
<meta property="og:image" content="{e(page_url)}poster.png">
<meta property="og:url" content="{e(page_url)}">
<meta property="og:type" content="article">
<link href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
  body {{ margin:0; padding:0; background:{BG}; }}
  a:hover {{ text-decoration:underline !important; }}
  @media (max-width:640px) {{ .wrap {{ width:100% !important; }} .pad {{ padding-left:16px !important; padding-right:16px !important; }} }}
</style>
</head>
<body style="margin:0;padding:0;background:{BG};font-family:{FONT};direction:rtl;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{BG};">
<tr><td align="center" style="padding:24px 0;">
<table role="presentation" class="wrap" width="640" cellpadding="0" cellspacing="0" border="0" style="width:640px;max-width:640px;direction:rtl;text-align:right;font-family:{FONT};">

  <!-- Header -->
  <tr><td class="pad" style="background:{PAPER};border-radius:18px 18px 0 0;padding:26px 28px 22px 28px;border-bottom:4px solid {RED};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>
      <td style="vertical-align:middle;">
        <div style="font-size:13px;font-weight:600;color:{RED};letter-spacing:0.5px;">גיליון {e(issue["issue_number"])} · {e(issue["date_label"])}</div>
        <div style="font-size:30px;line-height:38px;font-weight:800;color:{INK};margin:4px 0 4px 0;">{e(brand["name"])}</div>
        <div style="font-size:15px;color:{MUTED};">{e(brand["tagline"])}</div>
      </td>
      <td width="84" style="vertical-align:middle;text-align:left;">
        <img src="../../assets/logo.png" width="72" alt="Optical Center ראייה ושמיעה" style="display:block;border:0;width:72px;height:auto;">
      </td>
    </tr></table>
  </td></tr>

  <!-- Intro -->
  <tr><td class="pad" style="background:{PAPER};padding:20px 28px 22px 28px;border-radius:0 0 18px 18px;">
    <div style="font-size:15px;line-height:25px;color:{INK};">{e(issue["intro"])}</div>
    <div style="font-size:13px;color:{MUTED};margin:12px 0 0 0;">תקופת הסקירה: {e(issue["period"])} · {total} מאמרים נבחרים</div>
    {toc_html(issue["sections"])}
  </td></tr>

  <tr><td class="pad" style="padding:4px 12px 0 12px;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
      {sections}
    </table>
  </td></tr>

  <!-- Footer -->
  <tr><td class="pad" style="padding:18px 28px 8px 28px;text-align:center;">
    <img src="../../assets/logo.png" width="56" alt="Optical Center" style="border:0;width:56px;height:auto;opacity:0.9;">
    <div style="font-size:12px;line-height:19px;color:{MUTED};margin:8px 0 0 0;">{e(brand["name"])} · סקירת מחקר תקופתית לצוותי השמיעה של Optical Center</div>
  </td></tr>

</table>
</td></tr>
</table>
</body>
</html>
"""


def build_poster(issue):
    brand = CONFIG["brand"]
    total = sum(len(s["articles"]) for s in issue["sections"])
    highlights = "".join(
        f'<li><span class="dot"></span><span>{e(h)}</span></li>' for h in issue.get("highlights", [])[:3]
    )
    return f"""<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;600;700;800;900&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  html, body {{ width:1080px; height:1350px; overflow:hidden; }}
  body {{ font-family:Heebo, Arial, sans-serif; background:{BG}; color:{INK}; }}
  .canvas {{ position:relative; width:1080px; height:1350px; overflow:hidden; }}
  .diamond {{ position:absolute; width:900px; height:900px; background:{RED}; transform:rotate(45deg);
             top:-560px; left:-450px; border-radius:60px; }}
  .waves {{ position:absolute; top:110px; left:60px; transform:scale(.8); transform-origin:top left; }}
  .logo {{ position:absolute; top:70px; right:80px; width:150px; background:#fff; padding:18px; border-radius:24px;
           box-shadow:0 10px 30px rgba(0,0,0,.08); }}
  .logo img {{ width:100%; display:block; }}
  .main {{ position:absolute; top:370px; right:80px; left:80px; }}
  .kicker {{ font-size:34px; font-weight:700; color:{RED}; }}
  h1 {{ font-size:96px; line-height:1.05; font-weight:900; letter-spacing:-2px; margin:10px 0 18px; }}
  h1 .en {{ color:{RED}; }}
  .tag {{ font-size:38px; font-weight:600; color:{MUTED}; }}
  ul {{ list-style:none; margin-top:48px; }}
  li {{ display:flex; gap:22px; align-items:flex-start; font-size:38px; line-height:1.3; font-weight:600; margin-bottom:26px; }}
  .dot {{ flex:none; width:22px; height:22px; background:{RED}; transform:rotate(45deg); margin-top:16px; border-radius:3px; }}
  .cta {{ position:absolute; bottom:80px; right:80px; left:80px; background:{INK}; color:#fff; border-radius:28px;
          padding:34px 44px; display:flex; justify-content:space-between; align-items:center; }}
  .cta b {{ font-size:44px; font-weight:800; }}
  .cta span {{ font-size:30px; color:#ddd; }}
  .arrow {{ width:84px; height:84px; border-radius:50%; background:{RED}; display:flex; align-items:center; justify-content:center;
            font-size:52px; font-weight:800; color:#fff; }}
</style></head>
<body><div class="canvas">
  <div class="diamond"></div>
  <svg class="waves" width="260" height="140" viewBox="0 0 260 140" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round">
    <path d="M10 70 Q 40 10 70 70 T 130 70 T 190 70 T 250 70" opacity=".95"/>
    <path d="M10 110 Q 40 60 70 110 T 130 110 T 190 110 T 250 110" opacity=".55"/>
  </svg>
  <div class="logo"><img src="../../assets/logo.png" alt=""></div>
  <div class="main">
    <div class="kicker">גיליון {e(issue["issue_number"])} · {e(issue["date_label"])}</div>
    <h1>Newsletter<br>צוות שמיעה<br><span class="en">Optical Center</span></h1>
    <div class="tag">{e(brand["tagline"])}</div>
    <ul>{highlights}</ul>
  </div>
  <div class="cta">
    <div><b>{total} מחקרים חדשים, בעברית</b><br><span>עם שורה לקליניקה לכל מאמר</span></div>
    <div class="arrow">←</div>
  </div>
</div></body></html>
"""


def render_png(html_path, png_path):
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    for cand in [chrome, shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")]:
        if cand and os.path.exists(cand):
            subprocess.run(
                [cand, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                 "--virtual-time-budget=8000", "--window-size=1080,1350",
                 f"--screenshot={png_path}", html_path.as_uri()],
                check=False, capture_output=True,
            )
            return png_path.exists()
    return False


def main():
    src = Path(sys.argv[1]).resolve()
    issue = json.loads(src.read_text(encoding="utf-8"))
    slug = issue["slug"]
    out = ROOT / "docs" / "issues" / slug
    out.mkdir(parents=True, exist_ok=True)
    assets = ROOT / "docs" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "assets" / "logo.png", assets / "logo.png")

    (out / "index.html").write_text(build_page(issue, slug), encoding="utf-8")
    poster = out / "poster.html"
    poster.write_text(build_poster(issue), encoding="utf-8")
    ok = render_png(poster, out / "poster.png")

    url = CONFIG["brand"].get("site_url", "").rstrip("/") + f"/issues/{slug}/"
    caption = issue.get("whatsapp_caption", "").strip() + f"\n\n👈 לקריאה: {url}\n"
    (out / "whatsapp.txt").write_text(caption, encoding="utf-8")

    (ROOT / "docs" / "index.html").write_text(
        f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=issues/{slug}/">'
        f'<a href="issues/{slug}/">לגיליון האחרון</a>', encoding="utf-8")
    print(f"Built {out}/index.html" + (" + poster.png" if ok else " (poster.png NOT rendered: no Chrome)"))


if __name__ == "__main__":
    main()
