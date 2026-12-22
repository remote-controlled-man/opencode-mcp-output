# Study 18 · Local refresh in OpenCode

[Report](native.md) · [New records](../evidence/native.jsonl) · [Historical controls](../evidence/hybrid.jsonl)

Only native was run in Study 18. Refresh and hybrid reuse the first two rounds of Study 17. Each row pools the same documents and questions. Current requires current source evidence. Supported also requires a visible answer basis and exact JSON. MCP counts extractions, reads count reader calls and API counts paid model responses. Hit is cached input divided by input. Time sums question seconds. Elapsed includes setup and teardown for whole dialogues.

| Sample | Policy | Exact | Current | Supported | MCP | Reads | API | Tokens | Hit | USD | Time | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 47/48 | 48 | 47 | 48 | 5 | 101 | 1,029,780 | 91.03% | 0.974112 | 327.078 | 392.823 |
| All | hybrid | 48/48 | 48 | 48 | 24 | 1 | 73 | 730,334 | 91.05% | 0.688207 | 242.835 | 308.507 |
| All | native | 48/48 | 48 | 48 | 24 | 0 | 48 | 501,213 | 64.23% | 1.074653 | 173.527 | 238.571 |
| Unchanged | refresh | 24/24 | 24 | 24 | 24 | 2 | 50 | 491,292 | 91.20% | 0.461815 | 165.011 | 197.983 |
| Unchanged | hybrid | 24/24 | 24 | 24 | 8 | 0 | 32 | 307,144 | 91.18% | 0.287710 | 105.511 | 138.316 |
| Unchanged | native | 24/24 | 24 | 24 | 8 | 0 | 24 | 238,635 | 71.22% | 0.437149 | 82.592 | 114.977 |
| With edit | refresh | 23/24 | 24 | 23 | 24 | 3 | 51 | 538,488 | 90.88% | 0.512297 | 162.067 | 194.840 |
| With edit | hybrid | 24/24 | 24 | 24 | 16 | 1 | 41 | 423,190 | 90.95% | 0.400497 | 137.324 | 170.191 |
| With edit | native | 24/24 | 24 | 24 | 16 | 0 | 24 | 262,578 | 57.88% | 0.637504 | 90.935 | 123.594 |
| After edit | refresh | 15/16 | 16 | 15 | 16 | 3 | 35 | 392,158 | 90.80% | 0.374237 | 111.111 | — |
| After edit | hybrid | 16/16 | 16 | 16 | 8 | 1 | 25 | 276,829 | 92.22% | 0.245578 | 83.207 | — |
| After edit | native | 16/16 | 16 | 16 | 8 | 0 | 16 | 183,674 | 73.67% | 0.315214 | 56.452 | — |
| First changed question | refresh | 8/8 | 8 | 8 | 8 | 0 | 16 | 170,802 | 90.64% | 0.163552 | 51.769 | — |
| First changed question | hybrid | 8/8 | 8 | 8 | 8 | 0 | 16 | 170,767 | 91.64% | 0.155889 | 52.440 | — |
| First changed question | native | 8/8 | 8 | 8 | 8 | 0 | 8 | 91,124 | 83.25% | 0.117178 | 25.385 | — |
| Repeat after edit | refresh | 7/8 | 8 | 7 | 8 | 3 | 19 | 221,356 | 90.92% | 0.210685 | 59.342 | — |
| Repeat after edit | hybrid | 8/8 | 8 | 8 | 0 | 1 | 9 | 106,062 | 93.17% | 0.089689 | 30.767 | — |
| Repeat after edit | native | 8/8 | 8 | 8 | 0 | 0 | 8 | 92,550 | 64.24% | 0.198036 | 31.067 | — |
| All follow-ups | refresh | 31/32 | 32 | 31 | 32 | 5 | 69 | 737,141 | 92.20% | 0.658353 | 222.593 | — |
| All follow-ups | hybrid | 32/32 | 32 | 32 | 8 | 1 | 41 | 437,567 | 93.20% | 0.368928 | 134.445 | — |
| All follow-ups | native | 32/32 | 32 | 32 | 8 | 0 | 32 | 343,394 | 80.31% | 0.487618 | 109.572 | — |
| ocr-en | refresh | 11/12 | 12 | 11 | 12 | 4 | 28 | 247,842 | 84.41% | 0.312454 | 96.860 | 118.354 |
| ocr-en | hybrid | 12/12 | 12 | 12 | 6 | 0 | 18 | 151,686 | 78.95% | 0.226746 | 60.324 | 81.813 |
| ocr-en | native | 12/12 | 12 | 12 | 6 | 0 | 12 | 110,552 | 64.71% | 0.235552 | 47.811 | 69.115 |
| pdf-depot | refresh | 12/12 | 12 | 12 | 12 | 0 | 24 | 284,819 | 92.32% | 0.249643 | 74.075 | 95.517 |
| pdf-depot | hybrid | 12/12 | 12 | 12 | 6 | 1 | 19 | 223,346 | 93.06% | 0.188783 | 64.121 | 85.409 |
| pdf-depot | native | 12/12 | 12 | 12 | 6 | 0 | 12 | 143,061 | 54.09% | 0.370701 | 46.858 | 68.203 |
| word-stock | refresh | 12/12 | 12 | 12 | 12 | 1 | 25 | 217,743 | 92.91% | 0.188687 | 71.547 | 93.061 |
| word-stock | hybrid | 12/12 | 12 | 12 | 6 | 0 | 18 | 149,218 | 95.02% | 0.114934 | 59.203 | 80.751 |
| word-stock | native | 12/12 | 12 | 12 | 6 | 0 | 12 | 108,834 | 62.89% | 0.240386 | 36.214 | 57.476 |
| read-zh | refresh | 12/12 | 12 | 12 | 12 | 0 | 24 | 279,376 | 94.13% | 0.223328 | 84.596 | 85.891 |
| read-zh | hybrid | 12/12 | 12 | 12 | 6 | 0 | 18 | 206,084 | 94.90% | 0.157744 | 59.187 | 60.534 |
| read-zh | native | 12/12 | 12 | 12 | 6 | 0 | 12 | 138,766 | 75.36% | 0.228014 | 42.644 | 43.777 |
| Round 1 | refresh | 24/24 | 24 | 24 | 24 | 2 | 50 | 508,230 | 91.18% | 0.477060 | 162.484 | 195.405 |
| Round 1 | hybrid | 24/24 | 24 | 24 | 12 | 0 | 36 | 358,674 | 90.55% | 0.345736 | 124.060 | 156.975 |
| Round 1 | native | 24/24 | 24 | 24 | 12 | 0 | 24 | 250,614 | 57.79% | 0.609940 | 86.215 | 118.709 |
| Round 2 | refresh | 23/24 | 24 | 23 | 24 | 3 | 51 | 521,550 | 90.89% | 0.497052 | 164.594 | 197.418 |
| Round 2 | hybrid | 24/24 | 24 | 24 | 12 | 1 | 37 | 371,660 | 91.53% | 0.342471 | 118.775 | 151.532 |
| Round 2 | native | 24/24 | 24 | 24 | 12 | 0 | 24 | 250,599 | 70.68% | 0.464713 | 87.312 | 119.862 |
| First question | refresh | 16/16 | 16 | 16 | 16 | 0 | 32 | 292,639 | 88.09% | 0.315759 | 104.485 | — |
| First question | hybrid | 16/16 | 16 | 16 | 16 | 0 | 32 | 292,767 | 87.83% | 0.319279 | 108.390 | — |
| First question | native | 16/16 | 16 | 16 | 16 | 0 | 16 | 157,819 | 29.24% | 0.587035 | 63.955 | — |
| Unchanged follow-ups | refresh | 16/16 | 16 | 16 | 16 | 2 | 34 | 344,983 | 93.79% | 0.284116 | 111.482 | — |
| Unchanged follow-ups | hybrid | 16/16 | 16 | 16 | 0 | 0 | 16 | 160,738 | 94.88% | 0.123350 | 51.238 | — |
| Unchanged follow-ups | native | 16/16 | 16 | 16 | 0 | 0 | 16 | 159,720 | 87.95% | 0.172404 | 53.120 | — |

## Native savings against historical controls

Positive values favor native. Cross-run differences include provider cache and latency changes.

| Sample | Baseline | Tokens | USD | Time | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: |
| All | refresh | 51.33% | -10.32% | 46.95% | 39.27% |
| All | hybrid | 31.37% | -56.15% | 28.54% | 22.67% |
| Unchanged | refresh | 51.43% | 5.34% | 49.95% | 41.93% |
| Unchanged | hybrid | 22.31% | -51.94% | 21.72% | 16.87% |
| With edit | refresh | 51.24% | -24.44% | 43.89% | 36.57% |
| With edit | hybrid | 37.95% | -59.18% | 33.78% | 27.38% |
| After edit | refresh | 53.16% | 15.77% | 49.19% | — |
| After edit | hybrid | 33.65% | -28.36% | 32.15% | — |
| First changed question | refresh | 46.65% | 28.35% | 50.96% | — |
| First changed question | hybrid | 46.64% | 24.83% | 51.59% | — |
| Repeat after edit | refresh | 58.19% | 6.00% | 47.65% | — |
| Repeat after edit | hybrid | 12.74% | -120.80% | -0.98% | — |
| All follow-ups | refresh | 53.42% | 25.93% | 50.77% | — |
| All follow-ups | hybrid | 21.52% | -32.17% | 18.50% | — |
| ocr-en | refresh | 55.39% | 24.61% | 50.64% | 41.60% |
| ocr-en | hybrid | 27.12% | -3.88% | 20.74% | 15.52% |
| pdf-depot | refresh | 49.77% | -48.49% | 36.74% | 28.60% |
| pdf-depot | hybrid | 35.95% | -96.36% | 26.92% | 20.15% |
| word-stock | refresh | 50.02% | -27.40% | 49.38% | 38.24% |
| word-stock | hybrid | 27.06% | -109.15% | 38.83% | 28.82% |
| read-zh | refresh | 50.33% | -2.10% | 49.59% | 49.03% |
| read-zh | hybrid | 32.67% | -44.55% | 27.95% | 27.68% |
| Round 1 | refresh | 50.69% | -27.85% | 46.94% | 39.25% |
| Round 1 | hybrid | 30.13% | -76.42% | 30.51% | 24.38% |
| Round 2 | refresh | 51.95% | 6.51% | 46.95% | 39.29% |
| Round 2 | hybrid | 32.57% | -35.69% | 26.49% | 20.90% |
| First question | refresh | 46.07% | -85.91% | 38.79% | — |
| First question | hybrid | 46.09% | -83.86% | 41.00% | — |
| Unchanged follow-ups | refresh | 53.70% | 39.32% | 52.35% | — |
| Unchanged follow-ups | hybrid | 0.63% | -39.77% | -3.67% | — |

## Usage and matched dialogues

Cold USD removes the cache discount. Median is question time in seconds. All three requires strictly lower tokens, USD and question time for native. Qualified also requires six supported answers.

| Policy | Input | Cached | Output | Cold USD | Median | Added | Failed reads |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| refresh | 1,028,280 | 936,064 | 1,500 | 5.186400 | 6.5075 | 0 | 4 |
| hybrid | 729,341 | 664,064 | 993 | 3.676495 | 5.3185 | 4 | 0 |
| native | 500,593 | 321,536 | 620 | 2.521565 | 3.3670 | 4 | 0 |

| Baseline | Pairs | Token wins | USD wins | Time wins | All three | Both complete | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| refresh | 16 | 16 | 6 | 16 | 6 | 15 | 5 |
| hybrid | 16 | 16 | 2 | 15 | 2 | 16 | 2 |

## Cache sensitivity

At fixed native token counts, required hit is the input cache fraction needed to match each historical cost. Equal hit USD applies the historical hit fraction to native tokens. These calculations require no additional inference.

| Baseline | Historical USD | Historical hit | Required hit | Equal hit USD | Equal hit savings |
| --- | --- | ---: | ---: | ---: | ---: |
| refresh | 0.974112 | 91.03% | 68.69% | 0.470915 | 51.66% |
| hybrid | 0.688207 | 91.05% | 81.39% | 0.470513 | 31.63% |

## New questions in measured order

Open uses a local tool step. Reuse checks the existing source. Added marks a transient page. Reader shows whether the tool was listed. Actions cover model responses only.

| Dialogue | Q | Source | Actions | Reader | Added | Current | Visible | Exact | Input | Cached | Output | USD | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 8,348 | 0 | 14 | 0.042160 | 5.283 |
| 1.ocr-en.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 8,403 | 7,936 | 15 | 0.006753 | 6.255 |
| 1.ocr-en.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 8,445 | 7,936 | 13 | 0.006903 | 2.437 |
| 1.ocr-en.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 8,340 | 0 | 14 | 0.042120 | 5.869 |
| 1.ocr-en.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 10,801 | 7,936 | 15 | 0.018743 | 3.089 |
| 1.ocr-en.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 10,858 | 9,984 | 13 | 0.009752 | 2.452 |
| 1.pdf-depot.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 11,466 | 0 | 14 | 0.057750 | 4.984 |
| 1.pdf-depot.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 12,275 | 11,008 | 10 | 0.012139 | 3.050 |
| 1.pdf-depot.edit.native | 3 | reuse | answer | no | yes | yes | yes | yes | 12,823 | 1,792 | 9 | 0.056321 | 4.096 |
| 1.pdf-depot.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 11,466 | 9,984 | 14 | 0.012822 | 3.196 |
| 1.pdf-depot.steady.native | 2 | reuse | answer | no | yes | yes | yes | yes | 12,038 | 1,792 | 10 | 0.052426 | 2.658 |
| 1.pdf-depot.steady.native | 3 | reuse | answer | no | no | yes | yes | yes | 11,401 | 11,008 | 9 | 0.007739 | 3.170 |
| 1.word-stock.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 8,220 | 0 | 10 | 0.041400 | 3.451 |
| 1.word-stock.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 8,269 | 7,936 | 13 | 0.006023 | 3.010 |
| 1.word-stock.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 8,306 | 7,936 | 15 | 0.006268 | 2.681 |
| 1.word-stock.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 8,220 | 0 | 10 | 0.041400 | 2.478 |
| 1.word-stock.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 10,637 | 7,936 | 13 | 0.017863 | 3.086 |
| 1.word-stock.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 10,689 | 3,840 | 15 | 0.036615 | 2.593 |
| 1.read-zh.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 11,374 | 1,792 | 15 | 0.049256 | 4.760 |
| 1.read-zh.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 11,796 | 11,008 | 13 | 0.009834 | 2.997 |
| 1.read-zh.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 11,852 | 11,008 | 14 | 0.010144 | 4.213 |
| 1.read-zh.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 11,374 | 1,792 | 15 | 0.049256 | 3.468 |
| 1.read-zh.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 11,431 | 11,008 | 13 | 0.008009 | 3.216 |
| 1.read-zh.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 11,472 | 11,008 | 14 | 0.008244 | 3.723 |
| 2.pdf-depot.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 11,466 | 7,936 | 14 | 0.022038 | 3.682 |
| 2.pdf-depot.steady.native | 2 | reuse | answer | no | yes | yes | yes | yes | 12,038 | 9,984 | 10 | 0.015562 | 3.399 |
| 2.pdf-depot.steady.native | 3 | reuse | answer | no | no | yes | yes | yes | 11,401 | 11,008 | 9 | 0.007739 | 4.396 |
| 2.pdf-depot.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 11,465 | 0 | 14 | 0.057745 | 3.335 |
| 2.pdf-depot.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 12,271 | 11,008 | 10 | 0.012119 | 3.002 |
| 2.pdf-depot.edit.native | 3 | reuse | answer | no | yes | yes | yes | yes | 12,819 | 1,792 | 9 | 0.056301 | 7.890 |
| 2.word-stock.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 8,220 | 0 | 10 | 0.041400 | 4.688 |
| 2.word-stock.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 10,637 | 7,936 | 13 | 0.017863 | 3.079 |
| 2.word-stock.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 10,689 | 9,984 | 15 | 0.008967 | 2.485 |
| 2.word-stock.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 8,220 | 7,936 | 10 | 0.005688 | 3.113 |
| 2.word-stock.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 8,269 | 7,936 | 13 | 0.006023 | 3.061 |
| 2.word-stock.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 8,306 | 6,912 | 15 | 0.010876 | 2.489 |
| 2.read-zh.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 11,374 | 1,792 | 15 | 0.049256 | 3.460 |
| 2.read-zh.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 11,431 | 11,008 | 13 | 0.008009 | 3.512 |
| 2.read-zh.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 11,472 | 11,008 | 14 | 0.008244 | 3.099 |
| 2.read-zh.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 11,374 | 11,008 | 15 | 0.007784 | 3.184 |
| 2.read-zh.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 11,796 | 11,008 | 13 | 0.009834 | 3.460 |
| 2.read-zh.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 11,852 | 11,008 | 14 | 0.010144 | 3.552 |
| 2.ocr-en.edit.native | 1 | open | answer | yes | no | yes | yes | yes | 8,339 | 3,840 | 14 | 0.024835 | 5.185 |
| 2.ocr-en.edit.native | 2 | open | answer | yes | no | yes | yes | yes | 10,809 | 7,936 | 15 | 0.018783 | 3.622 |
| 2.ocr-en.edit.native | 3 | reuse | answer | yes | no | yes | yes | yes | 10,866 | 9,984 | 13 | 0.009792 | 3.786 |
| 2.ocr-en.steady.native | 1 | open | answer | yes | no | yes | yes | yes | 8,341 | 0 | 14 | 0.042125 | 3.819 |
| 2.ocr-en.steady.native | 2 | reuse | answer | yes | no | yes | yes | yes | 8,396 | 7,936 | 15 | 0.006718 | 2.497 |
| 2.ocr-en.steady.native | 3 | reuse | answer | yes | no | yes | yes | yes | 8,438 | 7,936 | 13 | 0.006868 | 3.517 |
