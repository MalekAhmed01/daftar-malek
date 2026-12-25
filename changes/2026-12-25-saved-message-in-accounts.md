- **An account no longer says only "saved" when the words are still on the device.** `capHeld()` asked `held()`, which in the Supabase store does not cover a lost network, a server that does not answer or an ended session; it now asks `onlyHere()`, the same check the older messages used.

no news: one message is more exact, only in accounts.
