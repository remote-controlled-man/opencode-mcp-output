# Study 17 · Required refresh and autonomous reuse

[Report](hybrid.md) · [Session records](../evidence/hybrid.jsonl) · [Version controls](../evidence/version-sources.jsonl)

## First action constraints and savings against refresh

Forced requires opening. Auto allows the model to decide. Voluntary counts opens under auto. Savings use aggregate totals for the same sample. Positive numbers favor the alternative. Elapsed includes setup and teardown and applies only to full dialogues.

| Sample | Policy | Forced | Auto | Voluntary | Tokens | USD | Time | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | fill | 0 | 72 | 32 | 32.68% | 27.23% | 25.72% | 21.36% |
| All | hybrid | 36 | 36 | 0 | 29.78% | 27.72% | 25.29% | 20.97% |
| Unchanged | fill | 0 | 36 | 11 | 37.60% | 35.56% | 29.95% | 24.83% |
| Unchanged | hybrid | 12 | 24 | 0 | 37.47% | 35.39% | 33.00% | 27.37% |
| With edit | fill | 0 | 36 | 21 | 28.23% | 19.93% | 21.57% | 17.95% |
| With edit | hybrid | 24 | 12 | 0 | 22.82% | 21.01% | 17.73% | 14.67% |
| After edit | fill | 0 | 24 | 10 | 37.28% | 32.24% | 32.12% | — |
| After edit | hybrid | 12 | 12 | 0 | 31.25% | 32.62% | 28.39% | — |
| First changed question | fill | 0 | 12 | 8 | 17.79% | 10.79% | 13.79% | — |
| First changed question | hybrid | 12 | 0 | 0 | -0.02% | -2.70% | -0.68% | — |
| Repeat after edit | fill | 0 | 12 | 2 | 52.03% | 48.58% | 47.26% | — |
| Repeat after edit | hybrid | 0 | 12 | 0 | 54.92% | 59.53% | 52.40% | — |
| All follow-ups | fill | 0 | 48 | 10 | 44.11% | 41.00% | 39.94% | — |
| All follow-ups | hybrid | 12 | 36 | 0 | 41.56% | 41.60% | 40.45% | — |
| ocr-en | fill | 0 | 18 | 8 | 43.61% | 35.63% | 32.26% | 26.25% |
| ocr-en | hybrid | 9 | 9 | 0 | 38.72% | 22.17% | 34.51% | 28.02% |
| pdf-depot | fill | 0 | 18 | 9 | 20.23% | 4.93% | 11.63% | 9.03% |
| pdf-depot | hybrid | 9 | 9 | 0 | 23.10% | 23.05% | 14.59% | 11.32% |
| word-stock | fill | 0 | 18 | 6 | 44.57% | 38.23% | 32.77% | 25.35% |
| word-stock | hybrid | 9 | 9 | 0 | 32.83% | 37.71% | 21.83% | 16.81% |
| read-zh | fill | 0 | 18 | 9 | 26.23% | 31.60% | 24.55% | 24.16% |
| read-zh | hybrid | 9 | 9 | 0 | 26.23% | 31.77% | 27.53% | 27.09% |
| Round 1 | fill | 0 | 24 | 12 | 29.89% | 23.47% | 22.99% | 19.18% |
| Round 1 | hybrid | 12 | 12 | 0 | 29.43% | 27.53% | 23.65% | 19.67% |
| Round 2 | fill | 0 | 24 | 10 | 33.93% | 32.75% | 30.61% | 25.58% |
| Round 2 | hybrid | 12 | 12 | 0 | 28.74% | 31.10% | 27.84% | 23.24% |
| Round 3 | fill | 0 | 24 | 10 | 34.15% | 25.24% | 23.32% | 19.16% |
| Round 3 | hybrid | 12 | 12 | 0 | 31.16% | 24.43% | 24.28% | 19.91% |
| First question | fill | 0 | 24 | 22 | 3.71% | -2.68% | -5.42% | — |
| First question | hybrid | 24 | 0 | 0 | -0.06% | -2.42% | -7.92% | — |
| Unchanged follow-ups | fill | 0 | 24 | 0 | 51.97% | 52.54% | 48.05% | — |
| Unchanged follow-ups | hybrid | 0 | 24 | 0 | 53.40% | 53.45% | 52.96% | — |

## Pairs saving at least 30%

Tokens, USD and time count pairs meeting each threshold separately. Qualified requires all three thresholds and six supported answers in that pair. The later wins table uses any strict improvement.

| Sample | Policy | Pairs | Tokens | USD | Time | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| All | fill | 24 | 16 | 12 | 9 | 4 |
| All | hybrid | 24 | 17 | 11 | 7 | 5 |
| Unchanged | fill | 12 | 11 | 9 | 6 | 4 |
| Unchanged | hybrid | 12 | 12 | 10 | 5 | 5 |
| With edit | fill | 12 | 5 | 3 | 3 | 0 |
| With edit | hybrid | 12 | 5 | 1 | 2 | 0 |
| ocr-en | fill | 6 | 6 | 4 | 3 | 2 |
| ocr-en | hybrid | 6 | 6 | 2 | 3 | 2 |
| pdf-depot | fill | 6 | 2 | 2 | 0 | 0 |
| pdf-depot | hybrid | 6 | 3 | 2 | 0 | 0 |
| word-stock | fill | 6 | 5 | 3 | 3 | 0 |
| word-stock | hybrid | 6 | 5 | 4 | 2 | 1 |
| read-zh | fill | 6 | 3 | 3 | 3 | 2 |
| read-zh | hybrid | 6 | 3 | 3 | 2 | 2 |
| Round 1 | fill | 8 | 5 | 3 | 2 | 1 |
| Round 1 | hybrid | 8 | 5 | 4 | 2 | 2 |
| Round 2 | fill | 8 | 5 | 5 | 4 | 2 |
| Round 2 | hybrid | 8 | 6 | 4 | 4 | 3 |
| Round 3 | fill | 8 | 6 | 4 | 3 | 1 |
| Round 3 | hybrid | 8 | 6 | 3 | 1 | 0 |

## Outcomes

Current requires a source matching the current file and reference extraction. Supported requires an exact answer and the current evidence in its final request. Old counts answers matching the former key after an edit. Absent means no document ever opened through that question. Stale counts an available but outdated source. Time sums question durations in seconds. Elapsed also includes preparation and teardown. USD uses measured cached and uncached input and output.

| Sample | Policy | Exact | Current | Supported | Old | Absent | Stale | MCP | Reads | API | Tokens | Hit | USD | Time | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 71/72 | 72 | 71 | 0 | 0 | 0 | 72 | 8 | 152 | 1,550,974 | 91.20% | 1.455135 | 478.432 | 576.874 |
| All | fill | 62/72 | 62 | 62 | 4 | 6 | 4 | 32 | 2 | 106 | 1,044,114 | 89.47% | 1.058957 | 355.387 | 453.635 |
| All | hybrid | 72/72 | 72 | 72 | 0 | 0 | 0 | 36 | 1 | 109 | 1,089,110 | 90.52% | 1.051733 | 357.439 | 455.905 |
| Unchanged | refresh | 36/36 | 36 | 36 | 0 | 0 | 0 | 36 | 3 | 75 | 736,856 | 91.60% | 0.679315 | 236.891 | 286.208 |
| Unchanged | fill | 33/36 | 33 | 33 | 0 | 3 | 0 | 11 | 1 | 48 | 459,823 | 90.88% | 0.437755 | 165.949 | 215.141 |
| Unchanged | hybrid | 36/36 | 36 | 36 | 0 | 0 | 0 | 12 | 0 | 48 | 460,743 | 90.83% | 0.438900 | 158.713 | 207.866 |
| With edit | refresh | 35/36 | 36 | 35 | 0 | 0 | 0 | 36 | 5 | 77 | 814,118 | 90.85% | 0.775820 | 241.541 | 290.666 |
| With edit | fill | 29/36 | 29 | 29 | 4 | 3 | 4 | 21 | 1 | 58 | 584,291 | 88.36% | 0.621202 | 189.438 | 238.494 |
| With edit | hybrid | 36/36 | 36 | 36 | 0 | 0 | 0 | 24 | 1 | 61 | 628,367 | 90.30% | 0.612833 | 198.726 | 248.039 |
| After edit | refresh | 23/24 | 24 | 23 | 0 | 0 | 0 | 24 | 5 | 53 | 594,646 | 90.83% | 0.566541 | 167.228 | — |
| After edit | fill | 18/24 | 18 | 18 | 4 | 2 | 4 | 10 | 1 | 35 | 372,970 | 89.07% | 0.383908 | 113.518 | — |
| After edit | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 12 | 1 | 37 | 408,797 | 91.17% | 0.381752 | 119.750 | — |
| First changed question | refresh | 12/12 | 12 | 12 | 0 | 0 | 0 | 12 | 0 | 24 | 256,144 | 90.66% | 0.245033 | 75.644 | — |
| First changed question | fill | 8/12 | 8 | 8 | 3 | 1 | 3 | 8 | 0 | 20 | 210,586 | 88.85% | 0.218595 | 65.214 | — |
| First changed question | hybrid | 12/12 | 12 | 12 | 0 | 0 | 0 | 12 | 0 | 24 | 256,200 | 90.09% | 0.251649 | 76.156 | — |
| Repeat after edit | refresh | 11/12 | 12 | 11 | 0 | 0 | 0 | 12 | 5 | 29 | 338,502 | 90.96% | 0.321508 | 91.584 | — |
| Repeat after edit | fill | 10/12 | 10 | 10 | 1 | 1 | 1 | 2 | 1 | 15 | 162,384 | 89.35% | 0.165313 | 48.304 | — |
| Repeat after edit | hybrid | 12/12 | 12 | 12 | 0 | 0 | 0 | 0 | 1 | 13 | 152,597 | 92.97% | 0.130103 | 43.594 | — |
| All follow-ups | refresh | 47/48 | 48 | 47 | 0 | 0 | 0 | 48 | 8 | 104 | 1,112,048 | 92.13% | 0.996347 | 328.452 | — |
| All follow-ups | fill | 40/48 | 40 | 40 | 4 | 4 | 4 | 10 | 2 | 60 | 621,482 | 90.95% | 0.587875 | 197.280 | — |
| All follow-ups | hybrid | 48/48 | 48 | 48 | 0 | 0 | 0 | 12 | 1 | 61 | 649,922 | 92.03% | 0.581843 | 195.584 | — |
| ocr-en | refresh | 17/18 | 18 | 17 | 0 | 0 | 0 | 18 | 6 | 42 | 371,485 | 85.52% | 0.449523 | 138.828 | 170.999 |
| ocr-en | fill | 14/18 | 14 | 14 | 4 | 0 | 4 | 8 | 0 | 26 | 209,495 | 81.53% | 0.289343 | 94.041 | 126.107 |
| ocr-en | hybrid | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 227,636 | 78.01% | 0.349870 | 90.918 | 123.084 |
| pdf-depot | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | 36 | 427,225 | 92.08% | 0.379055 | 109.374 | 141.496 |
| pdf-depot | fill | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 2 | 29 | 340,791 | 88.37% | 0.360380 | 96.656 | 128.717 |
| pdf-depot | hybrid | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 1 | 28 | 328,521 | 92.09% | 0.291694 | 93.412 | 125.483 |
| word-stock | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 2 | 38 | 333,200 | 92.73% | 0.291565 | 109.687 | 141.909 |
| word-stock | fill | 12/18 | 12 | 12 | 0 | 6 | 0 | 6 | 0 | 24 | 184,702 | 90.52% | 0.180106 | 73.739 | 105.935 |
| word-stock | hybrid | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 223,827 | 94.11% | 0.181617 | 85.747 | 118.049 |
| read-zh | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | 36 | 419,064 | 94.13% | 0.334992 | 120.543 | 122.470 |
| read-zh | fill | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 309,126 | 95.44% | 0.229128 | 90.951 | 92.876 |
| read-zh | hybrid | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 309,126 | 95.48% | 0.228552 | 87.362 | 89.289 |
| Round 1 | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 2 | 50 | 508,230 | 91.18% | 0.477060 | 162.484 | 195.405 |
| Round 1 | fill | 23/24 | 23 | 23 | 1 | 0 | 1 | 12 | 0 | 36 | 356,326 | 89.21% | 0.365100 | 125.123 | 157.936 |
| Round 1 | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 12 | 0 | 36 | 358,674 | 90.55% | 0.345736 | 124.060 | 156.975 |
| Round 2 | refresh | 23/24 | 24 | 23 | 0 | 0 | 0 | 24 | 3 | 51 | 521,550 | 90.89% | 0.497052 | 164.594 | 197.418 |
| Round 2 | fill | 19/24 | 19 | 19 | 2 | 3 | 2 | 10 | 1 | 35 | 344,580 | 90.47% | 0.334243 | 114.213 | 146.919 |
| Round 2 | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 12 | 1 | 37 | 371,660 | 91.53% | 0.342471 | 118.775 | 151.532 |
| Round 3 | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 3 | 51 | 521,194 | 91.54% | 0.481023 | 151.354 | 184.051 |
| Round 3 | fill | 20/24 | 20 | 20 | 1 | 3 | 1 | 10 | 1 | 35 | 343,208 | 88.74% | 0.359614 | 116.051 | 148.780 |
| Round 3 | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 12 | 0 | 36 | 358,776 | 89.45% | 0.363526 | 114.604 | 147.398 |
| First question | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 0 | 48 | 438,926 | 88.84% | 0.458788 | 149.980 | — |
| First question | fill | 22/24 | 22 | 22 | 0 | 2 | 0 | 22 | 0 | 46 | 422,632 | 87.29% | 0.471082 | 158.107 | — |
| First question | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 0 | 48 | 439,188 | 88.29% | 0.469890 | 161.855 | — |
| Unchanged follow-ups | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 3 | 51 | 517,402 | 93.63% | 0.429806 | 161.224 | — |
| Unchanged follow-ups | fill | 22/24 | 22 | 22 | 0 | 2 | 0 | 0 | 1 | 25 | 248,512 | 93.77% | 0.203967 | 83.762 | — |
| Unchanged follow-ups | hybrid | 24/24 | 24 | 24 | 0 | 0 | 0 | 0 | 0 | 24 | 241,125 | 93.49% | 0.200091 | 75.834 | — |

## Actions and hints

Open, read and answer partition first decisions. See the first action constraints above. Extra counts reader calls after opening. Failed includes partial results. Same and reopen count hints. Unsafe counts same hints without a current prior source. Redone counts opens despite same. Ignored counts reopen hints without an open. Added counts automatic page insertions before any decision.

| Sample | Policy | Open | Read | Answer | Extra | Failed | Same | Unsafe | Redone | Reopen | Ignored | Added |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 72 | 0 | 0 | 8 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| All | fill | 32 | 2 | 38 | 0 | 0 | 30 | 0 | 0 | 42 | 10 | 6 |
| All | hybrid | 36 | 1 | 35 | 0 | 0 | 36 | 0 | 0 | 36 | 0 | 6 |
| Unchanged | refresh | 36 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged | fill | 11 | 1 | 24 | 0 | 0 | 22 | 0 | 0 | 14 | 3 | 3 |
| Unchanged | hybrid | 12 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 12 | 0 | 3 |
| With edit | refresh | 36 | 0 | 0 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| With edit | fill | 21 | 1 | 14 | 0 | 0 | 8 | 0 | 0 | 28 | 7 | 3 |
| With edit | hybrid | 24 | 1 | 11 | 0 | 0 | 12 | 0 | 0 | 24 | 0 | 3 |
| After edit | refresh | 24 | 0 | 0 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| After edit | fill | 10 | 1 | 13 | 0 | 0 | 8 | 0 | 0 | 16 | 6 | 3 |
| After edit | hybrid | 12 | 1 | 11 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 3 |
| First changed question | refresh | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First changed question | fill | 8 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 12 | 4 | 0 |
| First changed question | hybrid | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 0 |
| Repeat after edit | refresh | 12 | 0 | 0 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Repeat after edit | fill | 2 | 1 | 9 | 0 | 0 | 8 | 0 | 0 | 4 | 2 | 3 |
| Repeat after edit | hybrid | 0 | 1 | 11 | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 3 |
| All follow-ups | refresh | 48 | 0 | 0 | 8 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| All follow-ups | fill | 10 | 2 | 36 | 0 | 0 | 30 | 0 | 0 | 18 | 8 | 6 |
| All follow-ups | hybrid | 12 | 1 | 35 | 0 | 0 | 36 | 0 | 0 | 12 | 0 | 6 |
| ocr-en | refresh | 18 | 0 | 0 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| ocr-en | fill | 8 | 0 | 10 | 0 | 0 | 6 | 0 | 0 | 12 | 4 | 0 |
| ocr-en | hybrid | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| pdf-depot | refresh | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pdf-depot | fill | 9 | 2 | 7 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 6 |
| pdf-depot | hybrid | 9 | 1 | 8 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 6 |
| word-stock | refresh | 18 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| word-stock | fill | 6 | 0 | 12 | 0 | 0 | 6 | 0 | 0 | 12 | 6 | 0 |
| word-stock | hybrid | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| read-zh | refresh | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| read-zh | fill | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| read-zh | hybrid | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| Round 1 | refresh | 24 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 1 | fill | 12 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 1 | 2 |
| Round 1 | hybrid | 12 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 2 |
| Round 2 | refresh | 24 | 0 | 0 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 2 | fill | 10 | 1 | 13 | 0 | 0 | 9 | 0 | 0 | 15 | 5 | 2 |
| Round 2 | hybrid | 12 | 1 | 11 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 2 |
| Round 3 | refresh | 24 | 0 | 0 | 3 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 3 | fill | 10 | 1 | 13 | 0 | 0 | 10 | 0 | 0 | 14 | 4 | 2 |
| Round 3 | hybrid | 12 | 0 | 12 | 0 | 0 | 12 | 0 | 0 | 12 | 0 | 2 |
| First question | refresh | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First question | fill | 22 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 24 | 2 | 0 |
| First question | hybrid | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 0 | 0 |
| Unchanged follow-ups | refresh | 24 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged follow-ups | fill | 0 | 1 | 23 | 0 | 0 | 22 | 0 | 0 | 2 | 2 | 3 |
| Unchanged follow-ups | hybrid | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 0 | 0 | 3 |

## Usage and recovery

Median is per question. Times are in seconds. Cold removes the cache discount. Tail counts answers after a reader call, including local reading in tail time. These totals are already included above. Complete counts dialogues with three supported answers.

| Policy | Complete | Input | Cached | Output | Cold USD | API time | Median | Tail tokens | Tail USD | Tail time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| refresh | 23 | 1,548,717 | 1,412,480 | 2,257 | 7.811295 | 427.468 | 6.0955 | 85,282 | 0.095756 | 22.978 |
| fill | 19 | 1,042,663 | 932,864 | 1,451 | 5.256845 | 314.200 | 5.0315 | 25,252 | 0.022454 | 5.472 |
| hybrid | 24 | 1,087,639 | 984,576 | 1,471 | 5.482325 | 315.149 | 5.3185 | 13,006 | 0.011111 | 2.263 |

## Paired dialogues against refresh

Each pair shares a document, scenario and round. Wins require strictly smaller totals. All three counts simultaneous wins on tokens, USD and question time. Both complete requires six supported answers. Qualified counts the intersection.

| Sample | Policy | Pairs | Token wins | USD wins | Time wins | All three | Both complete | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | fill | 24 | 23 | 23 | 21 | 21 | 19 | 16 |
| All | hybrid | 24 | 23 | 22 | 22 | 20 | 23 | 19 |
| Unchanged | fill | 12 | 12 | 12 | 11 | 11 | 11 | 10 |
| Unchanged | hybrid | 12 | 12 | 11 | 12 | 11 | 12 | 11 |
| With edit | fill | 12 | 11 | 11 | 10 | 10 | 8 | 6 |
| With edit | hybrid | 12 | 11 | 11 | 10 | 9 | 11 | 8 |
| ocr-en | fill | 6 | 6 | 6 | 6 | 6 | 3 | 3 |
| ocr-en | hybrid | 6 | 6 | 5 | 6 | 5 | 5 | 4 |
| pdf-depot | fill | 6 | 5 | 5 | 5 | 5 | 6 | 5 |
| pdf-depot | hybrid | 6 | 5 | 5 | 5 | 4 | 6 | 4 |
| word-stock | fill | 6 | 6 | 6 | 5 | 5 | 4 | 3 |
| word-stock | hybrid | 6 | 6 | 6 | 5 | 5 | 6 | 5 |
| read-zh | fill | 6 | 6 | 6 | 5 | 5 | 6 | 5 |
| read-zh | hybrid | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Round 1 | fill | 8 | 8 | 8 | 7 | 7 | 7 | 6 |
| Round 1 | hybrid | 8 | 8 | 8 | 6 | 6 | 8 | 6 |
| Round 2 | fill | 8 | 8 | 8 | 8 | 8 | 6 | 6 |
| Round 2 | hybrid | 8 | 7 | 7 | 8 | 7 | 7 | 6 |
| Round 3 | fill | 8 | 7 | 7 | 6 | 6 | 6 | 4 |
| Round 3 | hybrid | 8 | 8 | 7 | 8 | 7 | 8 | 7 |

## Questions in measured order

Source runs the extractor. Read requests the retained result. Answer ends the turn. Added is a transient preview. Visible checks the current evidence on the final answer request.

| Dialogue | Q | Hint | Mode | Actions | Added | Current | Visible | Exact | Old | Input | Cached | Output | USD | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,302 | 4,864 | 28 | 0.050462 | 7.472 |
| 1.ocr-en.steady.refresh | 2 | none | forced | source → read → answer | no | yes | yes | yes | no | 25,458 | 23,680 | 75 | 0.022980 | 13.258 |
| 1.ocr-en.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 17,298 | 15,744 | 27 | 0.016452 | 5.682 |
| 1.ocr-en.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,316 | 8,704 | 28 | 0.033252 | 13.478 |
| 1.ocr-en.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 8,426 | 7,936 | 15 | 0.006868 | 3.180 |
| 1.ocr-en.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 8,468 | 7,936 | 13 | 0.007018 | 2.841 |
| 1.ocr-en.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,337 | 7,552 | 28 | 0.038541 | 7.048 |
| 1.ocr-en.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,447 | 7,936 | 15 | 0.006973 | 3.080 |
| 1.ocr-en.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,489 | 7,936 | 13 | 0.007123 | 3.282 |
| 1.ocr-en.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,336 | 9,728 | 28 | 0.028744 | 8.066 |
| 1.ocr-en.edit.fill | 2 | reopen | auto | answer | no | no | no | no | yes | 8,439 | 7,936 | 15 | 0.006933 | 3.388 |
| 1.ocr-en.edit.fill | 3 | reopen | auto | source → answer | no | yes | yes | yes | no | 19,410 | 15,872 | 27 | 0.026436 | 7.081 |
| 1.ocr-en.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,319 | 9,600 | 28 | 0.029235 | 8.856 |
| 1.ocr-en.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 19,255 | 15,744 | 29 | 0.026297 | 7.209 |
| 1.ocr-en.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,890 | 9,984 | 13 | 0.009912 | 4.256 |
| 1.ocr-en.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,329 | 13,696 | 28 | 0.010853 | 8.344 |
| 1.ocr-en.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 19,294 | 15,744 | 29 | 0.026492 | 7.428 |
| 1.ocr-en.edit.refresh | 3 | none | forced | source → read → answer | no | yes | yes | yes | no | 32,939 | 29,824 | 61 | 0.032317 | 8.984 |
| 1.pdf-depot.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,234 | 21,120 | 28 | 0.016970 | 6.199 |
| 1.pdf-depot.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,824 | 22,656 | 24 | 0.017888 | 7.504 |
| 1.pdf-depot.edit.hybrid | 3 | same | auto | answer | yes | yes | yes | yes | no | 12,988 | 12,160 | 9 | 0.010490 | 3.756 |
| 1.pdf-depot.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,225 | 19,840 | 28 | 0.022685 | 5.595 |
| 1.pdf-depot.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,815 | 21,888 | 24 | 0.021299 | 5.911 |
| 1.pdf-depot.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 25,402 | 23,936 | 23 | 0.019988 | 5.767 |
| 1.pdf-depot.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,232 | 19,968 | 28 | 0.022144 | 6.750 |
| 1.pdf-depot.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,821 | 20,992 | 24 | 0.025361 | 6.389 |
| 1.pdf-depot.edit.fill | 3 | same | auto | answer | yes | yes | yes | yes | no | 12,987 | 11,008 | 9 | 0.015669 | 2.634 |
| 1.pdf-depot.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 5.714 |
| 1.pdf-depot.steady.fill | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,205 | 11,008 | 10 | 0.011789 | 4.677 |
| 1.pdf-depot.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 3.438 |
| 1.pdf-depot.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,233 | 21,248 | 28 | 0.016389 | 6.917 |
| 1.pdf-depot.steady.hybrid | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,205 | 11,392 | 10 | 0.010061 | 3.665 |
| 1.pdf-depot.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,568 | 11,392 | 9 | 0.006846 | 3.327 |
| 1.pdf-depot.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 7.536 |
| 1.pdf-depot.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,817 | 21,888 | 24 | 0.021309 | 5.460 |
| 1.pdf-depot.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,772 | 23,936 | 23 | 0.016838 | 6.706 |
| 1.word-stock.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 13,696 | 24 | 0.009633 | 6.222 |
| 1.word-stock.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.209 |
| 1.word-stock.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 2.469 |
| 1.word-stock.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 4.972 |
| 1.word-stock.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 16,631 | 15,744 | 27 | 0.013117 | 5.917 |
| 1.word-stock.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 16,867 | 15,744 | 29 | 0.014357 | 5.558 |
| 1.word-stock.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,109 | 11,776 | 24 | 0.018273 | 6.056 |
| 1.word-stock.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 4.032 |
| 1.word-stock.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 2.511 |
| 1.word-stock.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 5.261 |
| 1.word-stock.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 4.768 |
| 1.word-stock.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 21,472 | 19,840 | 29 | 0.018950 | 5.382 |
| 1.word-stock.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 7.034 |
| 1.word-stock.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 6.026 |
| 1.word-stock.edit.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 2.998 |
| 1.word-stock.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 11,648 | 24 | 0.018849 | 8.900 |
| 1.word-stock.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 18,943 | 17,792 | 27 | 0.015461 | 5.754 |
| 1.word-stock.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 3.294 |
| 1.read-zh.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 5.844 |
| 1.read-zh.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 5.534 |
| 1.read-zh.edit.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.512 |
| 1.read-zh.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 20,864 | 29 | 0.019072 | 6.259 |
| 1.read-zh.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,262 | 21,888 | 27 | 0.018624 | 6.468 |
| 1.read-zh.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.825 |
| 1.read-zh.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 20,864 | 29 | 0.019032 | 7.406 |
| 1.read-zh.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 7.629 |
| 1.read-zh.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 6.542 |
| 1.read-zh.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 21,888 | 29 | 0.014424 | 6.473 |
| 1.read-zh.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 7.818 |
| 1.read-zh.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 22,912 | 28 | 0.018216 | 6.615 |
| 1.read-zh.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.624 |
| 1.read-zh.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 4.170 |
| 1.read-zh.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.146 |
| 1.read-zh.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 20,864 | 29 | 0.019072 | 6.527 |
| 1.read-zh.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 2.924 |
| 1.read-zh.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.110 |
| 2.pdf-depot.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,235 | 19,840 | 28 | 0.022735 | 7.325 |
| 2.pdf-depot.steady.hybrid | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,207 | 11,008 | 10 | 0.011799 | 3.542 |
| 2.pdf-depot.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,570 | 11,008 | 9 | 0.008584 | 3.424 |
| 2.pdf-depot.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 5.223 |
| 2.pdf-depot.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,817 | 21,888 | 24 | 0.021309 | 6.070 |
| 2.pdf-depot.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,773 | 23,936 | 23 | 0.016843 | 5.402 |
| 2.pdf-depot.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,235 | 19,968 | 28 | 0.022159 | 6.240 |
| 2.pdf-depot.steady.fill | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,207 | 11,008 | 10 | 0.011799 | 3.260 |
| 2.pdf-depot.steady.fill | 3 | same | auto | read → answer | no | yes | yes | yes | no | 23,802 | 20,992 | 48 | 0.025986 | 6.226 |
| 2.pdf-depot.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 6.121 |
| 2.pdf-depot.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,817 | 21,888 | 24 | 0.021309 | 7.396 |
| 2.pdf-depot.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 25,403 | 23,936 | 23 | 0.019993 | 6.888 |
| 2.pdf-depot.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 7.318 |
| 2.pdf-depot.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,824 | 22,016 | 24 | 0.020768 | 5.804 |
| 2.pdf-depot.edit.fill | 3 | same | auto | answer | yes | yes | yes | yes | no | 12,989 | 12,032 | 9 | 0.011071 | 3.639 |
| 2.pdf-depot.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,231 | 19,840 | 28 | 0.022715 | 6.485 |
| 2.pdf-depot.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,817 | 21,888 | 24 | 0.021309 | 6.150 |
| 2.pdf-depot.edit.hybrid | 3 | same | auto | read → answer | yes | yes | yes | yes | no | 25,981 | 24,064 | 46 | 0.022997 | 5.827 |
| 2.word-stock.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 6.146 |
| 2.word-stock.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 5.886 |
| 2.word-stock.edit.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 3.420 |
| 2.word-stock.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 13,824 | 24 | 0.009057 | 5.752 |
| 2.word-stock.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 18,943 | 18,688 | 27 | 0.011429 | 5.272 |
| 2.word-stock.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,711 | 10,496 | 15 | 0.006773 | 4.266 |
| 2.word-stock.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 5.031 |
| 2.word-stock.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 5.260 |
| 2.word-stock.edit.refresh | 3 | none | forced | source → read → answer | no | yes | yes | yes | no | 34,640 | 29,824 | 65 | 0.040942 | 7.329 |
| 2.word-stock.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 12,672 | 24 | 0.014201 | 7.533 |
| 2.word-stock.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 16,633 | 15,744 | 27 | 0.013127 | 8.260 |
| 2.word-stock.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 16,870 | 15,744 | 29 | 0.014372 | 6.276 |
| 2.word-stock.steady.fill | 1 | reopen | auto | answer | no | no | no | no | no | 5,867 | 4,864 | 10 | 0.007747 | 4.049 |
| 2.word-stock.steady.fill | 2 | reopen | auto | answer | no | no | no | no | no | 5,901 | 4,864 | 13 | 0.008007 | 2.796 |
| 2.word-stock.steady.fill | 3 | reopen | auto | answer | no | no | no | no | no | 5,938 | 4,864 | 13 | 0.008192 | 2.572 |
| 2.word-stock.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 13,696 | 24 | 0.009633 | 7.047 |
| 2.word-stock.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 4.174 |
| 2.word-stock.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 2.844 |
| 2.read-zh.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 22,144 | 29 | 0.013312 | 6.360 |
| 2.read-zh.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,264 | 13 | 0.006962 | 2.827 |
| 2.read-zh.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,392 | 14 | 0.006621 | 2.813 |
| 2.read-zh.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 21,888 | 29 | 0.014464 | 7.459 |
| 2.read-zh.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.069 |
| 2.read-zh.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.159 |
| 2.read-zh.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 21,888 | 29 | 0.014424 | 7.961 |
| 2.read-zh.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 6.957 |
| 2.read-zh.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 22,912 | 28 | 0.018216 | 6.313 |
| 2.read-zh.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 21,888 | 29 | 0.014464 | 6.301 |
| 2.read-zh.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,262 | 21,888 | 27 | 0.018624 | 7.159 |
| 2.read-zh.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 2.927 |
| 2.read-zh.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 20,864 | 29 | 0.019032 | 7.477 |
| 2.read-zh.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 5.976 |
| 2.read-zh.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 7.429 |
| 2.read-zh.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 5.922 |
| 2.read-zh.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 6.843 |
| 2.read-zh.edit.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.505 |
| 2.ocr-en.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,305 | 10,624 | 28 | 0.024557 | 5.365 |
| 2.ocr-en.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 19,247 | 15,744 | 29 | 0.026257 | 6.924 |
| 2.ocr-en.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,896 | 9,984 | 13 | 0.009942 | 2.616 |
| 2.ocr-en.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,310 | 10,624 | 28 | 0.024582 | 5.721 |
| 2.ocr-en.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 19,284 | 15,744 | 29 | 0.026442 | 7.401 |
| 2.ocr-en.edit.refresh | 3 | none | forced | source → read → answer | no | yes | yes | no | no | 32,979 | 29,824 | 72 | 0.032847 | 11.021 |
| 2.ocr-en.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,317 | 9,728 | 28 | 0.028649 | 7.035 |
| 2.ocr-en.edit.fill | 2 | reopen | auto | answer | no | no | no | no | yes | 8,420 | 7,936 | 15 | 0.006838 | 5.439 |
| 2.ocr-en.edit.fill | 3 | reopen | auto | answer | no | no | no | no | yes | 8,462 | 7,936 | 13 | 0.006988 | 2.475 |
| 2.ocr-en.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,319 | 9,728 | 28 | 0.028659 | 8.239 |
| 2.ocr-en.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 8,429 | 7,936 | 15 | 0.006883 | 2.970 |
| 2.ocr-en.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 8,471 | 7,936 | 13 | 0.007033 | 2.429 |
| 2.ocr-en.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,329 | 8,576 | 28 | 0.033893 | 5.728 |
| 2.ocr-en.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,439 | 7,936 | 15 | 0.006933 | 2.845 |
| 2.ocr-en.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,481 | 7,936 | 13 | 0.007083 | 3.115 |
| 2.ocr-en.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,315 | 9,600 | 28 | 0.029215 | 6.359 |
| 2.ocr-en.steady.refresh | 2 | none | forced | source → read → answer | no | yes | yes | yes | no | 25,500 | 23,680 | 76 | 0.023220 | 9.415 |
| 2.ocr-en.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 17,326 | 15,744 | 27 | 0.016592 | 5.775 |
| 3.word-stock.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.386 |
| 3.word-stock.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.064 |
| 3.word-stock.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 3.015 |
| 3.word-stock.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 13,952 | 24 | 0.008481 | 5.736 |
| 3.word-stock.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,291 | 8,192 | 13 | 0.004981 | 2.507 |
| 3.word-stock.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,328 | 8,192 | 15 | 0.005226 | 3.844 |
| 3.word-stock.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 5.284 |
| 3.word-stock.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 16,632 | 15,744 | 27 | 0.013122 | 5.286 |
| 3.word-stock.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 16,864 | 15,744 | 29 | 0.014342 | 6.065 |
| 3.word-stock.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,109 | 12,672 | 24 | 0.014241 | 5.713 |
| 3.word-stock.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 18,943 | 15,744 | 27 | 0.024677 | 5.697 |
| 3.word-stock.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 3.047 |
| 3.word-stock.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 6.971 |
| 3.word-stock.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 5.740 |
| 3.word-stock.edit.refresh | 3 | none | forced | source → read → answer | no | yes | yes | yes | no | 34,631 | 29,824 | 62 | 0.040807 | 8.794 |
| 3.word-stock.edit.fill | 1 | reopen | auto | answer | no | no | no | no | no | 5,867 | 4,864 | 10 | 0.007747 | 2.501 |
| 3.word-stock.edit.fill | 2 | reopen | auto | answer | no | no | no | no | no | 5,901 | 4,864 | 13 | 0.008007 | 3.110 |
| 3.word-stock.edit.fill | 3 | reopen | auto | answer | no | no | no | no | no | 5,938 | 4,864 | 13 | 0.008192 | 3.137 |
| 3.read-zh.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 21,888 | 29 | 0.014424 | 5.878 |
| 3.read-zh.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 6.548 |
| 3.read-zh.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 22,912 | 28 | 0.018216 | 6.473 |
| 3.read-zh.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 5.714 |
| 3.read-zh.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 6.304 |
| 3.read-zh.edit.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.260 |
| 3.read-zh.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 21,888 | 29 | 0.014464 | 6.286 |
| 3.read-zh.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,262 | 21,888 | 27 | 0.018624 | 6.137 |
| 3.read-zh.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.553 |
| 3.read-zh.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,418 | 22,016 | 29 | 0.013888 | 5.456 |
| 3.read-zh.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,264 | 13 | 0.006962 | 3.040 |
| 3.read-zh.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,392 | 14 | 0.006621 | 3.703 |
| 3.read-zh.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,410 | 20,864 | 29 | 0.019032 | 5.996 |
| 3.read-zh.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 5.988 |
| 3.read-zh.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 5.064 |
| 3.read-zh.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,418 | 22,144 | 29 | 0.013312 | 6.148 |
| 3.read-zh.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 11,452 | 11,264 | 13 | 0.006962 | 7.817 |
| 3.read-zh.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,493 | 11,392 | 14 | 0.006621 | 4.608 |
| 3.ocr-en.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,340 | 9,600 | 28 | 0.029340 | 9.826 |
| 3.ocr-en.steady.hybrid | 2 | same | auto | answer | no | yes | yes | yes | no | 8,450 | 7,936 | 15 | 0.006988 | 2.854 |
| 3.ocr-en.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 8,492 | 3,840 | 13 | 0.025570 | 2.936 |
| 3.ocr-en.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,298 | 11,520 | 28 | 0.020490 | 5.449 |
| 3.ocr-en.steady.refresh | 2 | none | forced | source → read → answer | no | yes | yes | yes | no | 25,443 | 23,808 | 74 | 0.022299 | 10.583 |
| 3.ocr-en.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 17,285 | 16,768 | 27 | 0.011779 | 5.946 |
| 3.ocr-en.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,323 | 11,520 | 28 | 0.020615 | 5.750 |
| 3.ocr-en.steady.fill | 2 | same | auto | answer | no | yes | yes | yes | no | 8,433 | 7,808 | 15 | 0.007479 | 2.467 |
| 3.ocr-en.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 8,475 | 8,320 | 13 | 0.005325 | 2.962 |
| 3.ocr-en.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 14,297 | 10,624 | 28 | 0.024517 | 5.308 |
| 3.ocr-en.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 19,231 | 15,744 | 29 | 0.026177 | 5.775 |
| 3.ocr-en.edit.refresh | 3 | none | forced | source → read → answer | no | yes | yes | yes | no | 32,843 | 29,824 | 60 | 0.031807 | 8.907 |
| 3.ocr-en.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 14,317 | 9,728 | 28 | 0.028649 | 6.691 |
| 3.ocr-en.edit.fill | 2 | reopen | auto | answer | no | no | no | no | yes | 8,420 | 7,936 | 15 | 0.006838 | 2.763 |
| 3.ocr-en.edit.fill | 3 | reopen | auto | source → answer | no | yes | yes | yes | no | 19,350 | 15,872 | 27 | 0.026136 | 6.787 |
| 3.ocr-en.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 14,337 | 10,624 | 28 | 0.024717 | 5.554 |
| 3.ocr-en.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 19,294 | 15,744 | 29 | 0.026492 | 6.290 |
| 3.ocr-en.edit.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 10,911 | 9,984 | 13 | 0.010017 | 3.134 |
| 3.pdf-depot.edit.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,234 | 21,248 | 28 | 0.016394 | 6.899 |
| 3.pdf-depot.edit.fill | 2 | reopen | auto | source → answer | no | yes | yes | yes | no | 23,824 | 13,312 | 24 | 0.059936 | 7.728 |
| 3.pdf-depot.edit.fill | 3 | same | auto | read → answer | yes | yes | yes | yes | no | 25,990 | 24,320 | 47 | 0.021920 | 5.856 |
| 3.pdf-depot.edit.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,236 | 19,840 | 28 | 0.022740 | 7.306 |
| 3.pdf-depot.edit.hybrid | 2 | reopen | forced | source → answer | no | yes | yes | yes | no | 23,827 | 20,864 | 24 | 0.025967 | 5.592 |
| 3.pdf-depot.edit.hybrid | 3 | same | auto | answer | yes | yes | yes | yes | no | 12,989 | 12,032 | 9 | 0.011071 | 3.093 |
| 3.pdf-depot.edit.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,225 | 19,840 | 28 | 0.022685 | 5.200 |
| 3.pdf-depot.edit.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,815 | 21,888 | 24 | 0.021299 | 5.812 |
| 3.pdf-depot.edit.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 25,403 | 23,936 | 23 | 0.019993 | 8.068 |
| 3.pdf-depot.steady.refresh | 1 | none | forced | source → answer | no | yes | yes | yes | no | 22,227 | 19,840 | 28 | 0.022695 | 5.409 |
| 3.pdf-depot.steady.refresh | 2 | none | forced | source → answer | no | yes | yes | yes | no | 23,816 | 20,864 | 24 | 0.025912 | 5.156 |
| 3.pdf-depot.steady.refresh | 3 | none | forced | source → answer | no | yes | yes | yes | no | 24,770 | 23,936 | 23 | 0.016828 | 5.654 |
| 3.pdf-depot.steady.fill | 1 | reopen | auto | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 8.143 |
| 3.pdf-depot.steady.fill | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,205 | 11,008 | 10 | 0.011789 | 2.683 |
| 3.pdf-depot.steady.fill | 3 | same | auto | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 3.258 |
| 3.pdf-depot.steady.hybrid | 1 | reopen | forced | source → answer | no | yes | yes | yes | no | 22,236 | 19,840 | 28 | 0.022740 | 7.588 |
| 3.pdf-depot.steady.hybrid | 2 | same | auto | answer | yes | yes | yes | yes | no | 12,208 | 11,008 | 10 | 0.011804 | 2.736 |
| 3.pdf-depot.steady.hybrid | 3 | same | auto | answer | no | yes | yes | yes | no | 11,571 | 11,008 | 9 | 0.008589 | 2.976 |
