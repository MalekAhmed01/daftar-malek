- **Content: nothing typed or stored is lost.** «رجوع» returns to the page it was made on; a failed script or settings load is no longer
  an empty one; an open card writes only what changed (script lines merged by id with `docPatch` «rows», title and fields one by one);
  typing is saved at least every 2 seconds and when the page is closed or hidden. `docPatch` with `empty: null` never creates a document.
  A merged line lands beside the line it was typed after, words typed in a line removed elsewhere bring it back, and waiting edits are
  put back in the order they were made (`queueJoin`, all sections, both stores).

## news
- في «المحتوى»: إذا كان الدفتر مفتوحاً على جهازين، فالتعديل من جهاز لا يمسح تعديل الجهاز الآخر في نفس الفيديو، إلا إذا كان الاثنان في نفس السطر.
- إذا تعذّر تحميل السكريبت، يظهر زر «إعادة المحاولة» بدلاً من صفحة فارغة.
