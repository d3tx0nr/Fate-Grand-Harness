# Accuracy

How well the engine reads the game: **764 of 806 values right**, on 99 frames from the two devices it was tested on,
a 16:10 tablet with the story done and a 20:9 phone on a fresh account. Measured on 2026-12-27.

The frames are in `tests/frames/`, the right values in `tests/frames.json`. The values were typed by looking at the
frames, not taken from the engine. To get this table and every miss:

    uv run python tests/test_reading.py

| Feature | Tablet | Phone |
|---|---|---|
| Screen type | 60/60 | 38/39 |
| Turn, wave, enemies left, target | 36/36 | 24/24 |
| Our HP | 27/27 | 17/18 |
| Our NP | 27/27 | 16/18 |
| Skill cooldowns | 81/81 | 42/42 |
| Our servants: name, class, level | 81/81 | 54/54 |
| Enemy HP | 19/19 | 7/10 |
| Enemy class | 19/19 | 5/10 |
| Enemy name | 9/19 | 4/10 |
| Card types | 25/25 | 15/15 |
| AP | 19/19 | 9/9 |
| Place titles | 10/15 | 5/5 |
| Quest rows: title and AP | 15/15 | 4/5 |
| Terminal entries | 12/15 | 6/7 |
| Map places | 20/23 | 6/7 |
| Map NEXT marker | 6/6 | 2/2 |
| Support list: tab, name, NP level, skill levels | 8/8 | 14/14 |
| Party: class and level | 12/12 | 10/10 |

The frames were picked to look different from each other, so this is not how often each screen comes up while playing.

Known misses:
- enemy names come out empty or with stray letters, and on the phone the middle enemy is sometimes missed completely
- words get lost in place titles: "Rank Up Quest" is read as "Rank Quest"
- a line of dialogue over the HP and NP bars makes them misread

Not measured: card owners, weak and resist marks, skill levels, master skills, player names in the support list
(blacked out in the frames), the News page, the AP refill dialog, half-finished animations and anything that only
happens while playing, like `go()` or winning battles.
