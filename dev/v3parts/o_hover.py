# ROUND 7b (22 Oct): every control answers the pointer (Malek: «هافر لكل العناصر»).
# One system: hover = a soft surface or a stronger edge (only on devices with a mouse), press = a small push-in (everywhere),
# the task box previews its tick, a task title shows it opens. Reduced motion keeps the colors and drops the movement.
css(r"""/* round 7b: hover + press */
button:not(:disabled),[role="button"],label.sw,.c-l,.pj-card{cursor:pointer}
button,.btn,.mini,.chip,.rt,.check,.sub,.c-l,.pj-card,.nv,.fr-main,.subprog{transition:background-color .12s,color .12s,border-color .12s,opacity .12s,transform .08s}
@media (hover:hover){
  body .btn:not(.primary):not(:disabled):hover{background:var(--paper);border-color:color-mix(in srgb,var(--ink) 30%,var(--line))}
  body .btn.primary:not(:disabled):hover{filter:brightness(1.08)}
  body .task .check:hover,body .sub .check:hover{background:color-mix(in srgb,var(--pc,var(--accent)) 14%,transparent)}
  body .task:not(.is-done) .check:hover::after,body .sub:not(.is-done) .check:hover::after{content:"";width:5px;height:10px;border:solid var(--pc,var(--accent));border-width:0 2px 2px 0;transform:translateY(-1px) rotate(45deg);opacity:.55}
  body .task .body{cursor:pointer}
  body .task .body:hover .title{color:var(--accent)}
  body .sub:hover{background:var(--paper)}
  body .rt:hover{border-color:var(--accent);background:var(--paper)}
  body .chip:hover,body .pris button:hover{border-color:color-mix(in srgb,var(--pc,var(--accent)) 70%,var(--line))}
  body .subprog:hover{color:var(--ink)}
  body .toast-undo:hover{text-decoration:underline}
  body .fr-main:hover{background:var(--paper)}
  body .rt-done:hover{border-color:var(--done)}
}
/* press */
body :is(.btn,.mini,.gear,.ai-fab,.c-today,.late-all,.rt,.rt-done,.qa-t,.side-tg,.chip,.check,.pris button,.toast-undo,.hint-chip,.h-link):not(:disabled):active{transform:scale(.96)}
@media (prefers-reduced-motion:reduce){body :is(.btn,.mini,.gear,.ai-fab,.c-today,.late-all,.rt,.rt-done,.qa-t,.side-tg,.chip,.check,.pris button,.toast-undo,.hint-chip,.h-link):active{transform:none}}""")
