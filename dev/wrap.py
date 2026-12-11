# fragment -> full page for GitHub Pages
# the tab icon, app links, theme colour and title move up into <head>: in the body some browsers (Edge) ignore the icon
import re, sys
d = __file__.rsplit("/", 1)[0] or "."
h = open(f"{d}/wrap_head.html", encoding="utf8").read(); t = open(f"{d}/wrap_tail.html", encoding="utf8").read()
body = open(sys.argv[1], encoding="utf8").read()
HEAD_TAGS = r'<title>[^<]*</title>\n?|<link rel="(?:icon|apple-touch-icon|manifest)"[^>]*>\n?|<meta name="theme-color"[^>]*>\n?'
moved = "".join(m.group(0) if m.group(0).endswith("\n") else m.group(0) + "\n" for m in re.finditer(HEAD_TAGS, body))
body = re.sub(HEAD_TAGS, "", body)
assert h.count("</head>") == 1
open(sys.argv[2], "w", encoding="utf8").write(h.replace("</head>", moved + "</head>") + body + t)
