# Study 19 · Matched questions and cache use

[Report](prefix.md) · [Pilot](../evidence/prefix.jsonl) · [Offline checks](../evidence/prefix-local.jsonl)

Scripted checks cover 48 questions, 24 source opens, 4 appended pages and 4 scope hashes. No simulated token counts, answers or durations enter the comparison.

Only Scoped ran in this pilot. Each control is the corresponding subset of one historical round. Supported requires an exact answer with current visible evidence. Hit measures cached input divided by total input. USD uses returned usage. Seconds sums CLI question time. Elapsed includes session setup and teardown. The subsets overlap.

| Sample | Policy | Supported | Current | Opens | ModelReads | API | Tokens | Input | Cached | Output | Hit | USD | Seconds | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | Scoped | 14/15 | 15 | 9 | 0 | 15 | 156,278 | 156,083 | 110,080 | 195 | 70.53% | 0.290905 | 44.941 | 66.590 |
| All | native R1 | 15/15 | 15 | 9 | 0 | 15 | 156,119 | 155,926 | 82,176 | 193 | 52.70% | 0.415628 | 52.809 | 74.404 |
| All | native R2 | 15/15 | 15 | 9 | 0 | 15 | 156,125 | 155,932 | 108,288 | 193 | 69.45% | 0.298154 | 55.931 | 77.571 |
| All | hybrid R1 | 15/15 | 15 | 9 | 0 | 24 | 235,873 | 235,554 | 214,016 | 319 | 90.86% | 0.224268 | 84.180 | 106.117 |
| All | hybrid R2 | 15/15 | 15 | 9 | 1 | 25 | 248,877 | 248,521 | 229,504 | 356 | 92.35% | 0.220517 | 79.109 | 100.830 |
| First | Scoped | 4/5 | 5 | 5 | 0 | 5 | 47,685 | 47,620 | 12,928 | 65 | 27.15% | 0.181874 | 15.944 | — |
| First | native R1 | 5/5 | 5 | 5 | 0 | 5 | 47,683 | 47,620 | 1,792 | 63 | 3.76% | 0.231926 | 21.542 | — |
| First | native R2 | 5/5 | 5 | 5 | 0 | 5 | 47,681 | 47,618 | 22,784 | 63 | 47.85% | 0.137452 | 19.505 | — |
| First | hybrid R1 | 5/5 | 5 | 5 | 0 | 10 | 87,322 | 87,189 | 76,928 | 133 | 88.23% | 0.093759 | 36.436 | — |
| First | hybrid R2 | 5/5 | 5 | 5 | 0 | 10 | 87,305 | 87,172 | 79,872 | 133 | 91.63% | 0.080426 | 30.950 | — |
| Later | Scoped | 10/10 | 10 | 4 | 0 | 10 | 108,593 | 108,463 | 97,152 | 130 | 89.57% | 0.109031 | 28.997 | — |
| Later | native R1 | 10/10 | 10 | 4 | 0 | 10 | 108,436 | 108,306 | 80,384 | 130 | 74.22% | 0.183702 | 31.267 | — |
| Later | native R2 | 10/10 | 10 | 4 | 0 | 10 | 108,444 | 108,314 | 85,504 | 130 | 78.94% | 0.160702 | 36.426 | — |
| Later | hybrid R1 | 10/10 | 10 | 4 | 0 | 14 | 148,551 | 148,365 | 137,088 | 186 | 92.40% | 0.130509 | 47.744 | — |
| Later | hybrid R2 | 10/10 | 10 | 4 | 1 | 15 | 161,572 | 161,349 | 149,632 | 223 | 92.74% | 0.140091 | 48.159 | — |
| After edit | Scoped | 8/8 | 8 | 4 | 0 | 8 | 92,016 | 91,914 | 81,536 | 102 | 88.71% | 0.095718 | 23.590 | — |
| After edit | native R1 | 8/8 | 8 | 4 | 0 | 8 | 91,833 | 91,731 | 64,512 | 102 | 70.33% | 0.171411 | 25.576 | — |
| After edit | native R2 | 8/8 | 8 | 4 | 0 | 8 | 91,841 | 91,739 | 70,656 | 102 | 77.02% | 0.143803 | 30.876 | — |
| After edit | hybrid R1 | 8/8 | 8 | 4 | 0 | 12 | 131,904 | 131,746 | 121,216 | 158 | 92.01% | 0.117998 | 42.066 | — |
| After edit | hybrid R2 | 8/8 | 8 | 4 | 1 | 13 | 144,925 | 144,730 | 133,760 | 195 | 92.42% | 0.127580 | 41.141 | — |
| First after edit | Scoped | 4/4 | 4 | 4 | 0 | 4 | 45,589 | 45,538 | 37,632 | 51 | 82.64% | 0.059876 | 11.667 | — |
| First after edit | native R1 | 4/4 | 4 | 4 | 0 | 4 | 45,560 | 45,509 | 37,888 | 51 | 83.25% | 0.058579 | 12.222 | — |
| First after edit | native R2 | 4/4 | 4 | 4 | 0 | 4 | 45,564 | 45,513 | 37,888 | 51 | 83.25% | 0.058599 | 13.163 | — |
| First after edit | hybrid R1 | 4/4 | 4 | 4 | 0 | 8 | 85,391 | 85,284 | 78,080 | 107 | 91.55% | 0.078270 | 26.935 | — |
| First after edit | hybrid R2 | 4/4 | 4 | 4 | 0 | 8 | 85,376 | 85,269 | 78,208 | 107 | 91.72% | 0.077619 | 25.505 | — |
| Page added | Scoped | 1/1 | 1 | 0 | 0 | 1 | 12,997 | 12,988 | 12,032 | 9 | 92.64% | 0.011066 | 4.069 | — |
| Page added | native R1 | 1/1 | 1 | 0 | 0 | 1 | 12,832 | 12,823 | 1,792 | 9 | 13.97% | 0.056321 | 4.096 | — |
| Page added | native R2 | 1/1 | 1 | 0 | 0 | 1 | 12,828 | 12,819 | 1,792 | 9 | 13.98% | 0.056301 | 7.890 | — |
| Page added | hybrid R1 | 1/1 | 1 | 0 | 0 | 1 | 12,997 | 12,988 | 12,160 | 9 | 93.62% | 0.010490 | 3.756 | — |
| Page added | hybrid R2 | 1/1 | 1 | 0 | 1 | 2 | 26,027 | 25,981 | 24,064 | 46 | 92.62% | 0.022997 | 5.827 | — |
| pdf-depot | Scoped | 3/3 | 3 | 2 | 0 | 3 | 36,757 | 36,724 | 23,040 | 33 | 62.74% | 0.080930 | 10.562 | 15.888 |
| pdf-depot | native R1 | 3/3 | 3 | 2 | 0 | 3 | 36,597 | 36,564 | 12,800 | 33 | 35.01% | 0.126210 | 12.130 | 17.506 |
| pdf-depot | native R2 | 3/3 | 3 | 2 | 0 | 3 | 36,588 | 36,555 | 12,800 | 33 | 35.02% | 0.126165 | 14.227 | 19.551 |
| pdf-depot | hybrid R1 | 3/3 | 3 | 2 | 0 | 5 | 59,107 | 59,046 | 55,936 | 61 | 94.73% | 0.045348 | 17.459 | 22.796 |
| pdf-depot | hybrid R2 | 3/3 | 3 | 2 | 1 | 6 | 72,127 | 72,029 | 65,792 | 98 | 91.34% | 0.067021 | 18.462 | 23.795 |
| read-zh | Scoped | 3/3 | 3 | 2 | 0 | 3 | 35,049 | 35,007 | 22,016 | 42 | 62.89% | 0.077223 | 9.163 | 9.470 |
| read-zh | native R1 | 3/3 | 3 | 2 | 0 | 3 | 35,064 | 35,022 | 23,808 | 42 | 67.98% | 0.069234 | 11.970 | 12.279 |
| read-zh | native R2 | 3/3 | 3 | 2 | 0 | 3 | 35,064 | 35,022 | 33,024 | 42 | 94.30% | 0.027762 | 10.196 | 10.504 |
| read-zh | hybrid R1 | 3/3 | 3 | 2 | 0 | 5 | 57,623 | 57,553 | 53,760 | 70 | 93.41% | 0.047945 | 16.552 | 16.916 |
| read-zh | hybrid R2 | 3/3 | 3 | 2 | 0 | 5 | 57,623 | 57,553 | 54,784 | 70 | 95.19% | 0.043337 | 16.387 | 16.699 |
| ocr-en | Scoped | 3/3 | 3 | 2 | 0 | 3 | 30,094 | 30,052 | 18,176 | 42 | 60.48% | 0.069728 | 8.470 | 13.796 |
| ocr-en | native R1 | 3/3 | 3 | 2 | 0 | 3 | 30,041 | 29,999 | 17,920 | 42 | 59.74% | 0.070615 | 11.410 | 16.691 |
| ocr-en | native R2 | 3/3 | 3 | 2 | 0 | 3 | 30,056 | 30,014 | 21,760 | 42 | 72.50% | 0.053410 | 12.593 | 17.968 |
| ocr-en | hybrid R1 | 3/3 | 3 | 2 | 0 | 5 | 44,534 | 44,464 | 35,328 | 70 | 79.45% | 0.065444 | 20.321 | 25.649 |
| ocr-en | hybrid R2 | 3/3 | 3 | 2 | 0 | 5 | 44,518 | 44,448 | 36,352 | 70 | 81.79% | 0.060756 | 14.905 | 20.341 |
| word-stock | Scoped | 5/6 | 6 | 3 | 0 | 6 | 54,378 | 54,300 | 46,848 | 78 | 86.28% | 0.063024 | 16.746 | 27.436 |
| word-stock | native R1 | 6/6 | 6 | 3 | 0 | 6 | 54,417 | 54,341 | 27,648 | 76 | 50.88% | 0.149569 | 17.299 | 27.928 |
| word-stock | native R2 | 6/6 | 6 | 3 | 0 | 6 | 54,417 | 54,341 | 40,704 | 76 | 74.90% | 0.090817 | 18.915 | 29.548 |
| word-stock | hybrid R1 | 6/6 | 6 | 3 | 0 | 9 | 74,609 | 74,491 | 68,992 | 118 | 92.62% | 0.065531 | 29.848 | 40.756 |
| word-stock | hybrid R2 | 6/6 | 6 | 3 | 0 | 9 | 74,609 | 74,491 | 72,576 | 118 | 97.43% | 0.049403 | 29.355 | 39.995 |

## Changes relative to historical rounds

Hit change is in percentage points. Positive savings favor Scoped.

| Sample | Baseline | Hit change | Tokens saved | USD saved | Time saved |
| --- | --- | ---: | ---: | ---: | ---: |
| All | native R1 | +17.82 | -0.10% | 30.01% | 14.90% |
| All | native R2 | +1.08 | -0.10% | 2.43% | 19.65% |
| All | hybrid R1 | -20.33 | 33.74% | -29.71% | 46.61% |
| All | hybrid R2 | -21.82 | 37.21% | -31.92% | 43.19% |
| First | native R1 | +23.39 | -0.00% | 21.58% | 25.99% |
| First | native R2 | -20.70 | -0.01% | -32.32% | 18.26% |
| First | hybrid R1 | -61.08 | 45.39% | -93.98% | 56.24% |
| First | hybrid R2 | -64.48 | 45.38% | -126.14% | 48.48% |
| Later | native R1 | +15.35 | -0.14% | 40.65% | 7.26% |
| Later | native R2 | +10.63 | -0.14% | 32.15% | 20.39% |
| Later | hybrid R1 | -2.83 | 26.90% | 16.46% | 39.27% |
| Later | hybrid R2 | -3.17 | 32.79% | 22.17% | 39.79% |
| After edit | native R1 | +18.38 | -0.20% | 44.16% | 7.77% |
| After edit | native R2 | +11.69 | -0.19% | 33.44% | 23.60% |
| After edit | hybrid R1 | -3.30 | 30.24% | 18.88% | 43.92% |
| After edit | hybrid R2 | -3.71 | 36.51% | 24.97% | 42.66% |
| First after edit | native R1 | -0.62 | -0.06% | -2.21% | 4.54% |
| First after edit | native R2 | -0.61 | -0.05% | -2.18% | 11.37% |
| First after edit | hybrid R1 | -8.91 | 46.61% | 23.50% | 56.68% |
| First after edit | hybrid R2 | -9.08 | 46.60% | 22.86% | 54.26% |
| Page added | native R1 | +78.66 | -1.29% | 80.35% | 0.66% |
| Page added | native R2 | +78.66 | -1.32% | 80.34% | 48.43% |
| Page added | hybrid R1 | -0.99 | 0.00% | -5.49% | -8.33% |
| Page added | hybrid R2 | +0.02 | 50.06% | 51.88% | 30.17% |
| pdf-depot | native R1 | +27.73 | -0.44% | 35.88% | 12.93% |
| pdf-depot | native R2 | +27.72 | -0.46% | 35.85% | 25.76% |
| pdf-depot | hybrid R1 | -31.99 | 37.81% | -78.46% | 39.50% |
| pdf-depot | hybrid R2 | -28.60 | 49.04% | -20.75% | 42.79% |
| read-zh | native R1 | -5.09 | 0.04% | -11.54% | 23.45% |
| read-zh | native R2 | -31.40 | 0.04% | -178.16% | 10.13% |
| read-zh | hybrid R1 | -30.52 | 39.18% | -61.07% | 44.64% |
| read-zh | hybrid R2 | -32.30 | 39.18% | -78.19% | 44.08% |
| ocr-en | native R1 | +0.75 | -0.18% | 1.26% | 25.77% |
| ocr-en | native R2 | -12.02 | -0.13% | -30.55% | 32.74% |
| ocr-en | hybrid R1 | -18.97 | 32.42% | -6.55% | 58.32% |
| ocr-en | hybrid R2 | -21.30 | 32.40% | -14.77% | 43.17% |
| word-stock | native R1 | +35.40 | 0.07% | 57.86% | 3.20% |
| word-stock | native R2 | +11.37 | 0.07% | 30.60% | 11.47% |
| word-stock | hybrid R1 | -6.34 | 27.12% | 3.83% | 43.90% |
| word-stock | hybrid R2 | -11.15 | 27.12% | -27.57% | 42.95% |

## Pilot questions in order

Append is a local reader call. ModelReads counts model-initiated reads. All include time for local work.

| Dialogue | Q | Action | Exact | Current | Visible | ModelReads | API | Input | Cached | Output | USD | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.pdf-depot.edit.prefix | 1 | open | yes | yes | yes | 0 | 1 | 11466 | 0 | 14 | 0.057750 | 4.119 |
| 1.pdf-depot.edit.prefix | 2 | open | yes | yes | yes | 0 | 1 | 12270 | 11008 | 10 | 0.012114 | 2.374 |
| 1.pdf-depot.edit.prefix | 3 | append | yes | yes | yes | 0 | 1 | 12988 | 12032 | 9 | 0.011066 | 4.069 |
| 1.read-zh.edit.prefix | 1 | open | yes | yes | yes | 0 | 1 | 11374 | 0 | 15 | 0.057320 | 2.767 |
| 1.read-zh.edit.prefix | 2 | open | yes | yes | yes | 0 | 1 | 11796 | 11008 | 13 | 0.009834 | 3.473 |
| 1.read-zh.edit.prefix | 3 | reuse | yes | yes | yes | 0 | 1 | 11837 | 11008 | 14 | 0.010069 | 2.923 |
| 1.ocr-en.edit.prefix | 1 | open | yes | yes | yes | 0 | 1 | 8340 | 0 | 14 | 0.042120 | 3.080 |
| 1.ocr-en.edit.prefix | 2 | open | yes | yes | yes | 0 | 1 | 10835 | 7808 | 15 | 0.019489 | 2.876 |
| 1.ocr-en.edit.prefix | 3 | reuse | yes | yes | yes | 0 | 1 | 10877 | 10368 | 13 | 0.008119 | 2.514 |
| 1.word-stock.edit.prefix | 1 | open | yes | yes | yes | 0 | 1 | 8220 | 4736 | 10 | 0.020088 | 3.384 |
| 1.word-stock.edit.prefix | 2 | open | yes | yes | yes | 0 | 1 | 10637 | 7808 | 13 | 0.018439 | 2.944 |
| 1.word-stock.edit.prefix | 3 | reuse | yes | yes | yes | 0 | 1 | 10674 | 10496 | 15 | 0.006588 | 2.417 |
| 1.word-stock.steady.prefix | 1 | open | no | yes | yes | 0 | 1 | 8220 | 8192 | 12 | 0.004596 | 2.594 |
| 1.word-stock.steady.prefix | 2 | reuse | yes | yes | yes | 0 | 1 | 8256 | 7808 | 13 | 0.006534 | 2.469 |
| 1.word-stock.steady.prefix | 3 | reuse | yes | yes | yes | 0 | 1 | 8293 | 7808 | 15 | 0.006779 | 2.938 |
