# 26 Dec: the merge of a text written on two devices (textMerge, 38_doc_merge.js), for the notes and the journal: exact cases, then random pairs of edits.
from harness import *

CASES = [("same line on both", "a\nb", "a1\nb", "a2\nb", "a2\na1\nb"), ("a space at the end is no change", "milk", "milk \neggs", "milk and bread", "milk and bread\neggs"),
         ("nor on the other side", "milk", "milk and bread", "milk \neggs", "milk and bread\neggs"), ("a space stays where its line does", "a\nb", "a \nb", "a\nb\nc", "a \nb\nc"),
         ("the other's space too", "a\nb", "a\nb\nc", "a  \nb", "a  \nb\nc"), ("an empty line opened under a changed one", "foo", "foo\n", "foo bar", "foo bar\n"),
         ("under a removed one", "a\nfoo", "a\nfoo\n", "a", "a\n"), ("a line put there between two lines changed here", "b\na", "b1\na1", "b\nnew\na", "b1\na1\nnew"),
         ("and put here between two changed there", "b\na", "b\nnew\na", "b1\na1", "b1\na1\nnew"), ("the same between them on both", "b\na", "b1\nnew\na1", "b\nnew\na", "b1\nnew\na1"),
         ("lines removed here, and one put between them there", "a\nb\nc", "c", "a\nnew\nb\nc", "new\nc"), ("and the other way", "a\nb\nc", "a\nnew\nb\nc", "c", "new\nc"),
         ("two new lines in one place", "b\na", "b\nx\na", "b\ny\na", "b\ny\nx\na"), ("the same new line, a space apart", "a", "a\nb ", "a\nb", "a\nb"), ("two lines that differ by a space only", "a\na ", "a\na \nb", "c\na\na ", "c\na\na \nb")]
RANDOM = """()=>{let s=11,k=0;const R=n=>(s=(s*16807)%2147483647,Math.floor(s/2147483647*n)),words=t=>t.split(/\\s+/).filter(Boolean),out={spaces:0,lost:0,doubled:0,same:0};
  const edit=l=>{l=l.slice();for(let n=R(4);n>0;n--){const i=R(l.length+1),r=R(4);if(r===0||i>=l.length)l.splice(i,0,"n"+(++k));else if(r===1)l[i]=l[i].trimEnd()+" w"+(++k);else if(r===2)l[i]+=" ";else l.splice(i,0,"")}return l};
  for(let i=0;i<20000;i++){
    const base=Array.from({length:1+R(5)},(_,j)=>"b"+i+"_"+j),a=edit(base),b=edit(base),was=base.join("\\n"),v=textMerge(was,a.join("\\n"),b.join("\\n")),w=words(v);
    const pad=base.map(l=>R(2)?l+" ":l).join("\\n");
    if(words(textMerge(was,pad,b.join("\\n"))).join()!==words(b.join("\\n")).join()||words(textMerge(was,b.join("\\n"),pad)).join()!==words(b.join("\\n")).join())out.spaces++;
    if([...words(a.join(" ")),...words(b.join(" "))].some(x=>!w.includes(x)))out.lost++;
    const typed=w.filter(x=>/^[nw]/.test(x));if(new Set(typed).size!==typed.length)out.doubled++;
    if(textMerge(was,was,b.join("\\n"))!==b.join("\\n")||textMerge(was,a.join("\\n"),was)!==a.join("\\n"))out.same++}
  return out}"""
with page(400, 850) as pg:
    for name, was, ours, theirs, want in CASES:
        got = pg.evaluate("([a,b,c])=>textMerge(a,b,c)", [was, ours, theirs]); ok(got == want, f"{name}: {got!r}")
    r = pg.evaluate(RANDOM); ok(r == {"spaces": 0, "lost": 0, "doubled": 0, "same": 0}, f"20000 random pairs of edits: {r}")
done()
