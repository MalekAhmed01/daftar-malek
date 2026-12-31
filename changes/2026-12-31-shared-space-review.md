- **The shared clients, reviewed before real use (#130).** Page: Escape or Back in a window over an open form no longer drops what was typed; a save that fails after
  leaving the page is said; an edit that arrived is not called unsaved when it is sent again; a delivery is undone from its message; the sign-in window says who
  invites; buttons name their row to a screen reader. Database (`supabase/space/schema.sql` and `supabase/beta/schema.sql`, **to be run again by hand**): leaving or being removed from
  one project cancels the open link to its parent; the log does not show its global number; deleting an account and a partner's save at the same moment do not deadlock; a new
  project sent again does not write over a rename. New `tests/space_locks.py`: parallel writes on a real Postgres.

## news
- في «المشتركون»: رسالة التسليم فيها الآن زر «رجوع»، فيمكنك التراجع فوراً إذا ضغطت بالخطأ.
- عند فتح رابط دعوة تقرأ من دعاك وإلى أي مساحة قبل تسجيل الدخول.
