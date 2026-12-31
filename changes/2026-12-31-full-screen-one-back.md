- **Leaving the full screen of a video goes back once.** On a slow device the step back could take more than 400 ms, and a second signal (the browser's own
  full screen ending, then Escape) went back again and closed the video. It now waits for the step. It also made `t_watch_pages` fail at times in CI.

no news: only a rare case on a slow device.
