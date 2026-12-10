# loop-log

advent of code 2026 in python, logged like a dataset.

every solved day adds a row to [log.csv](log.csv): stars, minutes spent, runtime, lines of code, and one line on what cracked it. the table and chart below rebuild from that file.

<!-- log:start -->
nothing logged yet.
<!-- log:end -->

## the loop

```sh
python loop.py new 3        # days/day03.py, plus your input if AOC_SESSION is set
python -m unittest          # checks every day against its puzzle's example
python loop.py run 3        # both answers and how long they took
python loop.py log 3 --minutes 50 --note "flood fill from the edges"
```

no installs, just python. `AOC_SESSION` is the `session` cookie from adventofcode.com; keep it out of the repo. inputs aren't committed either, because advent of code asks people not to share them.
