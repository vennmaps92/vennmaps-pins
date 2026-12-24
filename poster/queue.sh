#!/usr/bin/env bash
# Queue one platform (tt or yt): Buffer if it's connected there, otherwise Blotato.
p="$1"
python poster/buffer_queue.py "$p"
rc=$?
if [ "$rc" -eq 78 ]; then
  echo "Using Blotato for $p"
  exec python "$p/post_due.py"
fi
if [ "$DRY_RUN" != "true" ]; then
  FOLLOW_ONLY=1 python "$p/post_due.py" || echo "Note: a Blotato-held post needs a retry (see the log)"
fi
exit "$rc"
