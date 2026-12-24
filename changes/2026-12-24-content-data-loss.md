- **Content: nothing typed or stored is lost.** «رجوع» returns to the page it was made on; a failed script or settings load is no longer
  an empty one; an open card writes only what changed (script lines merged by id with `docPatch` «rows», title and fields one by one);
  typing is saved at least every 2 seconds and when the page is closed or hidden. `docPatch` with `empty: null` never creates a document.

## news
- في المحتوى: لو الدفتر مفتوح على جهازين، التعديل من جهاز مابقاش يمسح تعديل التاني في نفس الفيديو (إلا لو الاتنين في نفس السطر).
- لو السكريبت ماتحمّلش، هتلاقي «إعادة المحاولة» بدل صفحة فاضية.
