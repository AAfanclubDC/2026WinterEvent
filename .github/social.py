"""Generate social cards using only the public gallery and local avatars."""
import hashlib
import html
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE = os.getenv("SITE_URL", "https://aafanclubdc.github.io/2026WinterEvent").rstrip("/")
SITE = "AA 同好會｜2026 聖夜祭"
HOME = "聖誕競猜"
CARDS = Path("social")
BLOCK = re.compile(r"<!-- social:start -->.*?<!-- social:end -->\r?\n?", re.S)
HEAD = re.compile(r"<head\b[^>]*>", re.I)
META = re.compile(r"""<meta\b[^>]*\b(?:name|property)\s*=\s*["'](?:og:|twitter:)[^"']*["'][^>]*>""", re.I)
FONT = next(Path(p) for p in ("C:/Windows/Fonts/msjhbd.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/System/Library/Fonts/PingFang.ttc") if Path(p).exists())


def font(size):
    return ImageFont.truetype(str(FONT), size, index=3 if FONT.name.startswith("Noto") else 0)


def card(number, title, label):
    image = Image.new("RGB", (1200, 630), "#102e38")
    draw = ImageDraw.Draw(image)
    gold = "#f2cf91"
    draw.rounded_rectangle((25, 25, 1175, 605), 24, outline="#537275", width=2)
    for x, y, r in [(768, 108, 10), (1094, 121, 20), (811, 522, 17), (1113, 472, 8)]:
        draw.polygon([(x,y-r),(x+4,y-4),(x+r,y),(x+4,y+4),(x,y+r),(x-4,y+4),(x-r,y),(x-4,y-4)],fill=gold)
    draw.text((76, 78), SITE, font=font(36), fill=gold)
    draw.line((80, 165, 696, 165), fill="#537275", width=2)
    for size in range(76, 23, -2):
        face = font(size)
        lines = [""]
        for c in title[:100]:
            if face.getlength(lines[-1]+c) > 666:
                lines.append("")
            lines[-1] += c
        if len(lines) <= 2:
            break
    if len(lines)>2:
        lines[1] = lines[1][:-1]+"…"
    for i, line in enumerate(lines[:2]):
        draw.text((76, 310+(i-(min(2,len(lines))-1)/2)*(size+18)),line,
                  anchor="lm", font=face, fill="#fffaf0")
    for size in range(38, 15, -1):
        if font(size).getlength(label) < 680:
            break
    draw.text((80, 500), label, anchor="lm", font=font(size), fill="#f7d9c8")
    draw.ellipse((785,154,1105,474), fill="#af364b", outline=gold, width=5)
    avatar = Path("images/players") / f"{number}.png"
    if number and avatar.is_file():
        with Image.open(avatar) as src:
            icon = ImageOps.fit(src.convert("RGBA"), (296,296))
        mask = Image.new("L", icon.size)
        ImageDraw.Draw(mask).ellipse((0,0,295,295),fill=255)
        image.paste(Image.composite(icon,Image.new("RGBA",icon.size,"#fffaf0"),icon.getchannel("A")).convert("RGB"),(797,166),mask)
    else:
        draw.text((945,310), "AA", anchor="mm", font=font(124),fill="#fffaf0")
    return image


def inject(text, url, title, description, image):
    text = META.sub("", BLOCK.sub("", text))
    tags = {"og:site_name": SITE, "og:title": title, "og:description": description,
            "og:type": "website", "og:url": url, "og:image": image,
            "og:image:width": "1200", "og:image:height": "630",
            "og:image:alt": title+"｜"+description, "twitter:card": "summary_large_image"}
    chunk = "<!-- social:start -->\n"
    for key, value in tags.items():
        attr = "property" if key.startswith("og:") else "name"
        chunk += f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}">\n'
    chunk += "<!-- social:end -->\n"
    match = HEAD.search(re.split(r"</head>|<body\b", text, maxsplit=1, flags=re.I)[0])
    if not match:
        start = re.match(r"\ufeff?\s*(?:<!doctype[^>]*>\s*)?(?:<html\b[^>]*>)?", text, re.I).end()
        text = text[:start]+"<head></head>"+text[start:]
        match = HEAD.search(re.split(r"</head>|<body\b", text, maxsplit=1, flags=re.I)[0])
    pos = match.end()
    charset = re.search(r"<meta\b[^>]*charset\s*=[^>]*>",text[pos:].split("</head>",1)[0],re.I)
    if charset:
        tag = charset.group()
        text = text[:pos+charset.start()]+text[pos+charset.end():]
    else:
        tag = '<meta charset="utf-8">'
    return text[:pos] + tag + chunk + text[pos:]


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    hook = "--staged" in sys.argv
    if hook:
        paths = [Path(s.decode()) for s in git("ls-files","-z").split(b"\0") if s]
        dirty = set(git("diff","--name-only","-z").decode().split("\0"))
        if any(s.lower().endswith((".html",".htm")) or s.startswith(("social/","images/players/")) for s in dirty):
            sys.exit("Preview build stopped: stage or stash unstaged gallery changes first.")
    else:
        paths = list(Path(".").rglob("*"))
    pages = [f for f in paths if f.suffix.lower() in (".html",".htm") and
             not any(s.startswith(".") or s=="__MACOSX" for s in f.parts)]
    home = Path("index.html").read_text("utf8")
    links = re.findall(r'<a class="gift" href="pieces/(\d+)/[^"]+">.*?<small>#\d+\s+致 (.*?)</small>(.*?)</span>',home)
    data = {n:(html.unescape(title),f"#{int(n):02}　致 "+html.unescape(name)) for n,name,title in links}
    data[""] = (HOME, "聖誕交換禮物 · 猜猜每份禮物的作者")
    images = {}
    changed = []
    CARDS.mkdir(exist_ok=True)
    for f in pages:
        if f.is_symlink():
            sys.exit(f"Refusing symlink {f}")
        path = f.as_posix()
        number = f.parts[1] if len(f.parts)>2 and f.parts[0]=="pieces" else ""
        key = number if number in data else ""
        title, label = data[key]
        if not key and path!="index.html":
            title = SITE
        if key not in images:
            target = CARDS / f"{key or 'event'}.png"
            if hook and target.exists() and target not in paths:
                sys.exit(f"Refusing to overwrite untracked {target}")
            card(key,*data[key]).save(target)
            version = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
            images[key] = f"{BASE}/{target.as_posix()}?v={version}"
            changed.append(target.as_posix())
        raw = f.read_bytes()
        enc = "utf8"
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            enc = "cp932"
            text = raw.decode(enc)
            text = re.sub(r'(?i)(charset\s*=\s*["\x27]?)(?:shift[_-]jis|windows-31j|cp932)',r'\1utf-8',text)
        result = inject(text,BASE+"/"+quote(path.removesuffix("index.html") if f.name=="index.html" else path),title,label,images[key])
        if result.encode()!=raw:
            f.write_bytes(result.encode())
            changed.append(path)
    if hook and changed:
        git("add","--",*changed)
    print(f"Social previews: {len(pages)} pages, {len(images)} cards")


if __name__ == "__main__":
    main()
