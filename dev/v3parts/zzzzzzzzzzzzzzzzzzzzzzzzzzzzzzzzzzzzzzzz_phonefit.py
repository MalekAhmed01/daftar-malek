# 15 Dec (#99): on 320–400px phones project names were cut to 1–6 letters (nowrap + ellipsis, zz_projects.py, sharing one
# line with the counter, the next step and «افتح»), the file viewer squeezed the file name to a letter, and the money year
# table's headers ran together (2px padding). Below 600px the project name and the file name get their own line (up to two
# lines), «افتح» sits at the end of the second line, and money table cells get 8px side padding. css() puts later parts
# earlier in the stylesheet, hence the "html body" prefix.
css(r'''@media (max-width:600px){
html body .pj-bh{flex-wrap:wrap;row-gap:2px}
html body .pj-bh .fold{flex:1 1 100%}
html body .pj-bh .pj-t{flex:1 1 auto;min-width:0;white-space:normal;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-clamp:2;text-overflow:clip;overflow-wrap:anywhere;word-break:break-word}
html body .pj-bh .pj-next{flex:1 1 0;min-width:0}
html body .pj-bh .pj-go{margin-inline-start:auto}
html body .rd-bar .rd-t{order:3;flex:1 1 100%}
html body .rd-bar .rd-t b{white-space:normal;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-clamp:2;overflow-wrap:anywhere;word-break:break-word}
html body .mny-t th,html body .mny-t td{padding-inline:8px}}''')
