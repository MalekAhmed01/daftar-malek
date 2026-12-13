# دفتر مالك

دفتر التسكات اليومي بتاع مالك: تسكات اليوم، والتسكات الفرعية، والمشاريع والكورسات والكتب، والعملاء، والبومودورو، والنوتس والجورنال، ومتابعة الأسبوع.

- **الموقع:** https://malekahmed01.github.io/daftar-malek/ (ونسخة التجربة على `/test/`، والبيتا على `/beta/`)
- **الكود:** صفحة واحدة (HTML و CSS و JavaScript من غير مكتبات) بتتبني من المصدر اللي في `dev/`.
- **الداتا:** مش في الريبو ده. محفوظة في ريبو خاص (`daftar-malek-data`)، والصفحة بتوصله بمفتاح بيتحفظ في متصفح صاحب الدفتر بس. البيتا بتحفظ في Supabase بحساب لكل واحد.

## للمطورين

| الملف | فيه إيه |
|---|---|
| [`dev/README.md`](dev/README.md) | دليل البيلد والاختبارات والنشر |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | إزاي تشتغل على تعديل لحد الـ PR |
| [`CLAUDE.md`](CLAUDE.md) | القواعد لأي AI agent بيشتغل في الريبو |
| [`SECURITY.md`](SECURITY.md) | الأسرار والداتا، وإزاي تبلّغ عن ثغرة |
| [`CHANGELOG.md`](CHANGELOG.md) | التعديلات المهمة بالترتيب |

## التعديل والنشر

- كل تعديل على branch جديد من `main`، وبعدين Pull Request. ممنوع push مباشر على `main`.
- كل PR بيتعمله اختبارات تلقائي، ونسخة تجربة على `/pr-preview/pr-<رقم>/` بداتا تجريبية.
- بعد الدمج على `main`، GitHub Actions بيبني الموقع والبيتا ونسخة التجربة وبينشرهم على `gh-pages` لوحده.

## شكل الداتا

كل مجموعة ملف JSON في `data/` جوه ريبو الداتا: `tasks`، `notes`، `routine`، `clients`، `focus`، `settings`، `config`، وغيرهم. كل ملف عبارة عن `{"<id>": {...}}`.

## الترخيص

© 2026 مالك أحمد. كل الحقوق محفوظة (All rights reserved).
الكود منشور للاستخدام عن طريق الموقع فقط. ممنوع نسخه أو تعديله أو إعادة نشره أو بيعه أو استخدامه في خدمة تانية من غير إذن مكتوب من صاحبه.
Copyright (c) 2026 Malek Ahmed. All rights reserved. No permission is granted to copy, modify, redistribute, sell or reuse this code without written permission.
