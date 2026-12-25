# fragment -> full page for GitHub Pages
# the tab icon, app links, theme colour and title move up into <head>: in the body some browsers (Edge) ignore the icon
import re, sys
import os
import csp
d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
h = open(f"{d}/wrap_head.html", encoding="utf8").read(); t = open(f"{d}/wrap_tail.html", encoding="utf8").read()
body = open(sys.argv[1], encoding="utf8").read()
HEAD_TAGS = r'<title>[^<]*</title>\n?|<link rel="(?:icon|apple-touch-icon|manifest)"[^>]*>\n?|<meta name="theme-color"[^>]*>\n?'
moved = "".join(m.group(0) if m.group(0).endswith("\n") else m.group(0) + "\n" for m in re.finditer(HEAD_TAGS, body))
body = re.sub(HEAD_TAGS, "", body)
if h.count("</head>") != 1: sys.exit("wrap.py: wrap_head.html must hold </head> once")
page = h.replace("</head>", moved + "</head>") + body + t
# the Content-Security-Policy (scripts/csp.py), right after the charset so it governs everything that follows
CHARSET = '<meta charset="utf-8">\n'
if page.count(CHARSET) != 1: sys.exit("wrap.py: wrap_head.html must hold the charset line once")
page = page.replace(CHARSET, CHARSET + '<meta http-equiv="Content-Security-Policy" content="%s">\n' % csp.template(page))
# the new-version id: a hash of the finished page with the placeholder in place, so it changes only when the page changes
# (12 digits; never the placeholder itself). Pages already open read it with /const NV_ID="(\d+)"/.
import hashlib
NV_PLACE = 'const NV_ID="1000000000";'
if page.count(NV_PLACE) == 1:
    nv = str(int(hashlib.sha256(page.encode("utf8")).hexdigest()[:15], 16) % 10**12).rjust(12, "1")
    page = page.replace(NV_PLACE, 'const NV_ID="%s";' % nv)
page = page.replace(csp.SLOT, csp.script_hash(page), 1)   # last: the hash is of the script exactly as published
open(sys.argv[2], "w", encoding="utf8").write(page)
