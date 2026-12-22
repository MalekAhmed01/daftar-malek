# Serves the notebook's real font (IBM Plex Sans Arabic, SIL Open Font License: fonts/OFL-plex.txt) in place of Google Fonts, so widths,
# wrapping and cut text are measured with what people see. Six small files: Arabic and Latin, in the three weights the page asks for.
import os
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
LATIN = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-200B,U+2010-2027,U+202F-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
ARABIC = "U+0600-06FF,U+0750-077F,U+0870-088E,U+0890-0891,U+0897-08E1,U+08E3-08FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FE74,U+FE76-FEFC"
CSS = "".join('@font-face{font-family:"IBM Plex Sans Arabic";font-weight:%d;src:url("https://fonts.gstatic.com/%s-%d.woff2") format("woff2");unicode-range:%s}' % (w, n, w, r)
              for w in (400, 500, 600) for n, r in (("latin", LATIN), ("arabic", ARABIC)))
def install(ctx):
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body=CSS, headers={"access-control-allow-origin": "*"}))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/woff2", headers={"access-control-allow-origin": "*"},
              body=open(os.path.join(F, os.path.basename(r.request.url)), "rb").read()))
