# 15 Dec (#99): on 320–400px phones project names were cut to 1–6 letters (nowrap + ellipsis, zz_projects.py, sharing one
# line with the counter, the next step and «افتح»), the file viewer squeezed the file name to a letter, and the money tables'
# headers ran together. Below 600px: the project name and the file name get their own line (a name may take two lines), and
# money table cells keep their spacing on one line; the tables already scroll sideways inside .hb-wrap.
css(r'''@media (max-width:600px){
html body .pj-bh{flex-wrap:wrap;row-gap:2px}
html body .pj-bh .fold{flex:1 1 100%;min-width:0}
html body .pj-bh .pj-t{flex:1 1 auto;min-width:0;white-space:normal;overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-clamp:2;text-overflow:clip;overflow-wrap:anywhere}
html body .pj-bh .pj-next{flex:1 1 0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html body .rd-bar{flex-wrap:wrap;row-gap:8px}
html body .rd-bar .rd-t{order:3;flex:1 1 100%;min-width:0}
html body .rd-bar .rd-t b{overflow-wrap:anywhere}
html body .mny-t th,body .mny-t td{white-space:nowrap;padding-inline:8px}}''')
