- **Content: nothing typed or stored is lost.** «رجوع» returns to the page it was made on; a failed script or settings load is no longer
  an empty one; an open card writes only what changed (script lines merged by id with `docPatch` «rows», title and fields one by one);
  typing is saved at least every 2 seconds and when the page is closed or hidden. `docPatch` with `empty: null` never creates a document.

## news
- في المحتوى: إذا كان الدفتر مفتوحاً على جهازين، لا يمسح التعديل من جهاز تعديل الجهاز الآخر في نفس الفيديو (إلا في نفس السطر).
- إذا تعذّر تحميل السكريبت، ستجد «إعادة المحاولة» بدل صفحة فارغة.
