# Tab icon v2 (notebook bound on the right, red ribbon, tick) + install as an app: manifest, apple-touch-icon, theme colour.
# The PNGs/manifest live next to each index.html (pwa/<copy>/ → daftar-malek/, test/, demo/). Colour tokens stay %232747A0/%231B3478
# so the trial (orange) and demo (green) builds recolour it like before.
import re as _re
_ico2 = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="7" y="4" width="50" height="56" rx="10" fill="#1B3478"/>'
         '<rect x="7" y="4" width="40" height="56" rx="10" fill="#2747A0"/><rect x="37" y="4" width="10" height="56" fill="#2747A0"/>'
         '<path d="M15 4h8v16l-4-3.2-4 3.2z" fill="#E5483B"/><path d="M19 34l7 7 13-15" fill="none" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
_uri2 = "data:image/svg+xml," + _ico2.replace("#", "%23").replace('"', "'").replace("<", "%3C").replace(">", "%3E")
_n = len(_re.findall(r'<link rel="icon" href="[^"]*">', src)); assert _n == 1, _n
src = _re.sub(r'<link rel="icon" href="[^"]*">', lambda m: '<link rel="icon" href="' + _uri2 + '">\n<link rel="apple-touch-icon" href="icon-180.png">\n<link rel="manifest" href="manifest.webmanifest">\n'
              '<meta name="theme-color" content="#F2F4F1" media="(prefers-color-scheme: light)">\n<meta name="theme-color" content="#15181E" media="(prefers-color-scheme: dark)">\n'
              '<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="دفتر مالك">', src, count=1)
