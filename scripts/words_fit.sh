#!/bin/zsh
# Do the words fit the phone? (flag 533; Madhav, 21 Dec 2026: "Some places  has these type of issues in wordings here and there".) Read-only, on the
# Mac only: builds every India screen from the real files with this checkout's code, then measures each heading, row, box, tile, label and page
# title in the iPhone's own font at 393 and 402 points. Part of the app change checklist, point 13. Run from any checkout:
#   zsh scripts/words_fit.sh            prints what does not fit ("off" the edge, "cut" by the app) and what the server itself ends in "…" ("ends")
# When src/place.tsx changes how a row, heading, box or tile is laid out, change words_fit_measure.swift with it.
here=${0:A:h}; root=${here:h}; out=~/ananta_runs/words_fit; mkdir -p $out
[ $out/words_fit_measure -nt $here/words_fit_measure.swift ] || swiftc -O $here/words_fit_measure.swift -o $out/words_fit_measure || exit 2
python3 ~/ananta_runs/svc_env_run.py "import runpy, sys; sys.argv=['dump', '$root', '$out/now.json']; runpy.run_path('$here/words_fit_dump.py')" || exit 2
bad=0
for w in 402 393; do
  $out/words_fit_measure $out/now.json $w new > $out/now_$w.jsonl
  grep -v '"kind":"ends"' $out/now_$w.jsonl && bad=1
done
echo "ending in … by the server's own choice: $(grep -c '"kind":"ends"' $out/now_402.jsonl)"
exit $bad
