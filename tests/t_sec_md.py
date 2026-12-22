# 12 Dec 2026: review 1.8. mdInline ran its rules one after another over its own output, so the #tag and emphasis rules also
# fired INSIDE the data-wl="…" and href="…" values made by the earlier rules, and the tag rule put raw double quotes there:
# [[صفحة #وسم]] gave a broken <a> with stray attributes. Now code spans and the link / wikilink tags are set aside first.
# Checks 1-4 FAILED on the build before the fix (v3parts/f_journal.py); 5-6 make sure ordinary formatting did not change.
from harness import *
JS = """src=>{const d=new DOMParser().parseFromString('<div id="r">'+mdToHtml(src)+'</div>','text/html').getElementById('r');
  return {html:d.innerHTML,text:d.textContent,
    a:[...d.querySelectorAll('a')].map(a=>({attrs:[...a.attributes].map(x=>x.name).sort(),wl:a.getAttribute('data-wl'),href:a.getAttribute('href'),text:a.textContent,kids:[...a.children].map(c=>c.tagName.toLowerCase())})),
    tags:[...d.querySelectorAll('*')].map(e=>e.tagName.toLowerCase()),code:[...d.querySelectorAll('code')].map(c=>c.innerHTML)}}"""
with page(1280, 800) as pg:
    md = lambda s: pg.evaluate(JS, s)
    # 1. wikilink with a #tag inside
    r = md("شوف [[صفحة #وسم]] كده")
    a = r["a"]
    ok(len(a) == 1 and a[0]["wl"] == "صفحة #وسم" and a[0]["attrs"] == ["class", "data-wl", "href"], f"[[page #tag]]: one link, data-wl is the whole name, no stray attributes {a}")
    ok(r["text"] == "شوف صفحة #وسم كده", f"[[page #tag]]: the reader sees the page name only {r['text']!r}")
    # 2. wikilink with emphasis inside: the attribute keeps the typed name
    r = md("[[خطة **مهمة** جدا]]"); a = r["a"]
    ok(len(a) == 1 and a[0]["wl"] == "خطة **مهمة** جدا", f"[[a **b** c]]: data-wl is the typed name, not HTML {a}")
    # 3. link whose address has * and ~ in it
    r = md("[الملف](https://example.com/a*b*c~~d~~e==f==g)"); a = r["a"]
    ok(len(a) == 1 and a[0]["href"] == "https://example.com/a*b*c~~d~~e==f==g" and a[0]["text"] == "الملف", f"link: the address is kept exactly {a}")
    # 4. code span is literal
    r = md("اكتب `**مش تقيل** #مش_وسم [[مش لينك]]` هنا")
    ok(r["code"] == ["**مش تقيل** #مش_وسم [[مش لينك]]"] and r["tags"] == ["p", "code"], f"code span: nothing inside it is formatted {r['code']} {r['tags']}")
    r = md("[x](https://example.com/[[p]]) و [[a `b` c]]")
    ok(all('"' not in (x["href"] or "") + (x["wl"] or "") and "<" not in (x["href"] or "") + (x["wl"] or "") for x in r["a"]) and "\u0000" not in r["text"], f"a link inside an address or code inside a page name never lands in an attribute {r['a']} {r['text']!r}")
    # 5. ordinary formatting is unchanged
    r = md("**تقيل** و *مايل* و ~~مشطوب~~ و ==معلّم== و #وسم و [لينك](https://example.com/x) و [[صفحة|اسم تاني]] و `كود`")
    ok(r["tags"] == ["p", "b", "i", "s", "mark", "span", "a", "a", "code"], f"ordinary line: same elements as before {r['tags']}")
    ok(r["a"][0]["href"] == "https://example.com/x" and r["a"][1]["wl"] == "صفحة" and r["a"][1]["text"] == "اسم تاني", f"ordinary links {r['a']}")
    r = md("[**لينك تقيل**](https://example.com/y)")
    ok(len(r["a"]) == 1 and r["a"][0]["kids"] == ["b"] and r["a"][0]["text"] == "لينك تقيل", f"formatting inside a link label still works {r['a']}")
    # 6. HTML and placeholder-looking text in the note stay text
    r = md('<img src=x onerror=alert(1)> [[a"><svg onload=alert(1)>]] \u00000\u0000 `x`')
    ok("img" not in r["tags"] and "svg" not in r["tags"] and "undefined" not in r["text"] and r["code"] == ["x"], f"HTML in the text stays text {r['tags']} {r['text']!r}")
done()
