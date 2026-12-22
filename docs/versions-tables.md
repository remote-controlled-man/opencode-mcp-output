# File version checks and automatic field selection

[Study 15](versions.md) · [Dialogues](../evidence/versions.jsonl) · [Source controls](../evidence/version-sources.jsonl)

## Outcomes

Current counts questions with the right document revision. Visible also requires the target in the context before any optional read. Old counts exact matches to the former key after an edit. MCP counts source calls. Fill counts automatic additions. Reads include failures. API counts model responses. Tokens include input and output. Hit is cached input over input. USD applies standard rates to measured usage. Time sums question latencies through the answer. Median is per question. Elapsed includes prestart and shutdown for complete dialogues. Times are seconds. [Protocol and accounting](versions.md#accounting).

| Sample | Policy | Exact | Current | Visible | Old | MCP | Fill | Reads | Failed | API | Tokens | Hit | USD | Time | Median | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 48/48 | 48 | 48 | 0 | 48 | 0 | 4 | 2 | 100 | 1,025,227 | 87.18% | 1.145812 | 275.290 | 5.3780 | 341.298 |
| All | version | 44/48 | 48 | 44 | 2 | 24 | 0 | 0 | 0 | 72 | 714,721 | 88.71% | 0.747983 | 200.148 | 4.6090 | 266.187 |
| All | fill | 48/48 | 48 | 48 | 0 | 24 | 4 | 0 | 0 | 72 | 717,493 | 85.53% | 0.853477 | 214.539 | 4.8565 | 280.579 |
| Unchanged | refresh | 24/24 | 24 | 24 | 0 | 24 | 0 | 0 | 0 | 48 | 473,663 | 86.51% | 0.542993 | 127.996 | 5.2715 | 161.091 |
| Unchanged | version | 22/24 | 24 | 22 | 0 | 8 | 0 | 0 | 0 | 32 | 305,739 | 86.28% | 0.353787 | 87.586 | 2.9670 | 120.625 |
| Unchanged | fill | 24/24 | 24 | 24 | 0 | 8 | 2 | 0 | 0 | 32 | 307,135 | 88.14% | 0.329713 | 97.790 | 3.1030 | 130.773 |
| With edit | refresh | 24/24 | 24 | 24 | 0 | 24 | 0 | 4 | 2 | 52 | 551,564 | 87.76% | 0.602819 | 147.294 | 5.4270 | 180.207 |
| With edit | version | 22/24 | 24 | 22 | 2 | 16 | 0 | 0 | 0 | 40 | 408,982 | 90.54% | 0.394196 | 112.562 | 4.8945 | 145.562 |
| With edit | fill | 24/24 | 24 | 24 | 0 | 16 | 2 | 0 | 0 | 40 | 410,358 | 83.58% | 0.523764 | 116.749 | 5.2685 | 149.806 |
| After edit | refresh | 16/16 | 16 | 16 | 0 | 16 | 0 | 4 | 2 | 36 | 405,261 | 90.37% | 0.395198 | 101.711 | 5.5580 | — |
| After edit | version | 14/16 | 16 | 14 | 2 | 8 | 0 | 0 | 0 | 24 | 262,597 | 91.70% | 0.238581 | 68.083 | 4.6090 | — |
| After edit | fill | 16/16 | 16 | 16 | 0 | 8 | 2 | 0 | 0 | 24 | 263,950 | 86.91% | 0.296610 | 69.958 | 4.3150 | — |
| First changed question | refresh | 8/8 | 8 | 8 | 0 | 8 | 0 | 0 | 0 | 16 | 170,733 | 89.33% | 0.173575 | 45.292 | 5.3250 | — |
| First changed question | version | 8/8 | 8 | 8 | 0 | 8 | 0 | 0 | 0 | 16 | 170,827 | 90.10% | 0.167709 | 42.099 | 5.2375 | — |
| First changed question | fill | 8/8 | 8 | 8 | 0 | 8 | 0 | 0 | 0 | 16 | 170,868 | 88.51% | 0.180010 | 47.284 | 5.5290 | — |
| Repeat after edit | refresh | 8/8 | 8 | 8 | 0 | 8 | 0 | 4 | 2 | 20 | 234,528 | 91.12% | 0.221623 | 56.419 | 7.3970 | — |
| Repeat after edit | version | 6/8 | 8 | 6 | 2 | 0 | 0 | 0 | 0 | 8 | 91,770 | 94.67% | 0.070872 | 25.984 | 3.1165 | — |
| Repeat after edit | fill | 8/8 | 8 | 8 | 0 | 0 | 2 | 0 | 0 | 8 | 93,082 | 83.98% | 0.116600 | 22.674 | 2.8670 | — |
| All follow-ups | refresh | 32/32 | 32 | 32 | 0 | 32 | 0 | 4 | 2 | 68 | 732,626 | 90.85% | 0.697187 | 186.508 | 5.4920 | — |
| All follow-ups | version | 28/32 | 32 | 28 | 2 | 8 | 0 | 0 | 0 | 40 | 421,951 | 93.03% | 0.358417 | 112.863 | 2.9670 | — |
| All follow-ups | fill | 32/32 | 32 | 32 | 0 | 8 | 4 | 0 | 0 | 40 | 424,682 | 89.75% | 0.423386 | 118.418 | 2.9945 | — |
| ocr-en | refresh | 12/12 | 12 | 12 | 0 | 12 | 0 | 2 | 2 | 26 | 230,110 | 84.98% | 0.282700 | 81.681 | 6.6730 | 103.288 |
| ocr-en | version | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 151,735 | 78.92% | 0.226991 | 55.115 | 4.4130 | 76.727 |
| ocr-en | fill | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 151,855 | 80.21% | 0.218375 | 51.874 | 4.0620 | 73.428 |
| pdf-depot | refresh | 12/12 | 12 | 12 | 0 | 12 | 0 | 0 | 0 | 24 | 284,816 | 89.44% | 0.286492 | 64.105 | 5.1320 | 85.459 |
| pdf-depot | version | 8/12 | 12 | 8 | 2 | 6 | 0 | 0 | 0 | 18 | 207,684 | 92.17% | 0.183226 | 49.758 | 4.6585 | 71.158 |
| pdf-depot | fill | 12/12 | 12 | 12 | 0 | 6 | 4 | 0 | 0 | 18 | 210,336 | 83.21% | 0.270264 | 57.070 | 4.5925 | 78.574 |
| word-stock | refresh | 12/12 | 12 | 12 | 0 | 12 | 0 | 2 | 0 | 26 | 230,925 | 83.51% | 0.297996 | 64.713 | 4.8945 | 86.407 |
| word-stock | version | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 149,218 | 84.54% | 0.185206 | 47.306 | 3.9530 | 68.934 |
| word-stock | fill | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 149,218 | 80.25% | 0.214006 | 54.289 | 4.9430 | 75.970 |
| read-zh | refresh | 12/12 | 12 | 12 | 0 | 12 | 0 | 0 | 0 | 24 | 279,376 | 89.72% | 0.278624 | 64.791 | 5.2000 | 66.144 |
| read-zh | version | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 206,084 | 95.46% | 0.152560 | 47.969 | 4.1210 | 49.368 |
| read-zh | fill | 12/12 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 18 | 206,084 | 95.64% | 0.150832 | 51.306 | 4.0625 | 52.607 |
| Round 1 | refresh | 24/24 | 24 | 24 | 0 | 24 | 0 | 2 | 1 | 50 | 512,433 | 86.60% | 0.585978 | 142.166 | 5.5190 | 175.057 |
| Round 1 | version | 22/24 | 24 | 22 | 1 | 12 | 0 | 0 | 0 | 36 | 357,296 | 88.25% | 0.381445 | 102.371 | 4.6575 | 135.359 |
| Round 1 | fill | 24/24 | 24 | 24 | 0 | 12 | 2 | 0 | 0 | 36 | 358,718 | 82.04% | 0.483044 | 104.186 | 4.2645 | 137.169 |
| Round 2 | refresh | 24/24 | 24 | 24 | 0 | 24 | 0 | 2 | 1 | 50 | 512,794 | 87.76% | 0.559834 | 133.124 | 5.1195 | 166.241 |
| Round 2 | version | 22/24 | 24 | 22 | 1 | 12 | 0 | 0 | 0 | 36 | 357,425 | 89.18% | 0.366538 | 97.777 | 4.1385 | 130.828 |
| Round 2 | fill | 24/24 | 24 | 24 | 0 | 12 | 2 | 0 | 0 | 36 | 358,775 | 89.03% | 0.370433 | 110.353 | 4.8565 | 143.410 |

## Cache and recovery

Cold reprices the same tokens without cache discounts. Tail covers the answer after a read, including the local read in Tail time. All tail values are included above.

| Policy | Input | Cached | Output | Cold USD | API seconds | Tail tokens | Tail USD | Tail seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| refresh | 1,023,782 | 892,544 | 1,445 | 5.162260 | 240.422 | 48,560 | 0.060456 | 10.435 |
| version | 713,767 | 633,216 | 954 | 3.597455 | 172.010 | 0 | 0.000000 | 0.000 |
| fill | 716,537 | 612,864 | 956 | 3.611365 | 184.474 | 0 | 0.000000 | 0.000 |

## Paired dialogues

Each comparison matches a document, change condition and round. Wins require strictly smaller totals. Joint counts simultaneous wins on tokens, cost and question time. Qualified also requires all six answers correct and all six sources current.

| Sample | First vs second | Pairs | Token wins | Cost wins | Time wins | Joint | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | version vs refresh | 16 | 16 | 15 | 16 | 15 | 11 |
| All | fill vs refresh | 16 | 16 | 12 | 15 | 11 | 11 |
| All | fill vs version | 16 | 1 | 5 | 3 | 1 | 1 |
| Unchanged | version vs refresh | 8 | 8 | 7 | 8 | 7 | 5 |
| Unchanged | fill vs refresh | 8 | 8 | 6 | 7 | 5 | 5 |
| Unchanged | fill vs version | 8 | 1 | 4 | 2 | 1 | 1 |
| With edit | version vs refresh | 8 | 8 | 8 | 8 | 8 | 6 |
| With edit | fill vs refresh | 8 | 8 | 6 | 8 | 6 | 6 |
| With edit | fill vs version | 8 | 0 | 1 | 1 | 0 | 0 |
| ocr-en | version vs refresh | 4 | 4 | 4 | 4 | 4 | 4 |
| ocr-en | fill vs refresh | 4 | 4 | 4 | 4 | 4 | 4 |
| ocr-en | fill vs version | 4 | 1 | 2 | 2 | 1 | 1 |
| pdf-depot | version vs refresh | 4 | 4 | 4 | 4 | 4 | 0 |
| pdf-depot | fill vs refresh | 4 | 4 | 2 | 3 | 1 | 1 |
| pdf-depot | fill vs version | 4 | 0 | 0 | 0 | 0 | 0 |
| word-stock | version vs refresh | 4 | 4 | 3 | 4 | 3 | 3 |
| word-stock | fill vs refresh | 4 | 4 | 2 | 4 | 2 | 2 |
| word-stock | fill vs version | 4 | 0 | 1 | 0 | 0 | 0 |
| read-zh | version vs refresh | 4 | 4 | 4 | 4 | 4 | 4 |
| read-zh | fill vs refresh | 4 | 4 | 4 | 4 | 4 | 4 |
| read-zh | fill vs version | 4 | 0 | 2 | 1 | 0 | 0 |
| Round 1 | version vs refresh | 8 | 8 | 7 | 8 | 7 | 5 |
| Round 1 | fill vs refresh | 8 | 8 | 5 | 8 | 5 | 5 |
| Round 1 | fill vs version | 8 | 0 | 3 | 2 | 0 | 0 |
| Round 2 | version vs refresh | 8 | 8 | 8 | 8 | 8 | 6 |
| Round 2 | fill vs refresh | 8 | 8 | 7 | 7 | 6 | 6 |
| Round 2 | fill vs version | 8 | 1 | 2 | 1 | 1 | 1 |

## Questions in measured order

Repeat follows a fresh source call. Skip and fill avoid it. Fill adds one selected value to the earlier tool result.

| Dialogue | Q | Route | Current | Visible | Exact | Old | API | Reads | Input | Cached | Output | USD | Time s |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,296 | 9,344 | 28 | 0.030272 | 7.343 |
| 1.ocr-en.steady.refresh | 2 | repeat | yes | yes | yes | no | 2 | 0 | 16,879 | 15,488 | 29 | 0.015569 | 5.547 |
| 1.ocr-en.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 17,126 | 16,512 | 27 | 0.012136 | 5.872 |
| 1.ocr-en.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,307 | 7,552 | 28 | 0.038391 | 5.270 |
| 1.ocr-en.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,417 | 7,936 | 15 | 0.006823 | 2.731 |
| 1.ocr-en.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,459 | 7,936 | 13 | 0.006973 | 2.910 |
| 1.ocr-en.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,326 | 9,600 | 28 | 0.029270 | 5.884 |
| 1.ocr-en.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,436 | 7,936 | 15 | 0.006918 | 3.022 |
| 1.ocr-en.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,478 | 7,936 | 13 | 0.007068 | 2.426 |
| 1.ocr-en.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,318 | 9,600 | 28 | 0.029230 | 8.854 |
| 1.ocr-en.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,270 | 15,744 | 29 | 0.026372 | 6.355 |
| 1.ocr-en.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,906 | 9,984 | 13 | 0.009992 | 3.416 |
| 1.ocr-en.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,335 | 7,552 | 28 | 0.038531 | 5.478 |
| 1.ocr-en.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,294 | 15,744 | 29 | 0.026492 | 5.364 |
| 1.ocr-en.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,913 | 9,984 | 13 | 0.010027 | 2.390 |
| 1.ocr-en.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,298 | 7,552 | 28 | 0.038346 | 6.866 |
| 1.ocr-en.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,226 | 15,744 | 29 | 0.026152 | 7.740 |
| 1.ocr-en.edit.refresh | 3 | repeat | yes | yes | yes | no | 3 | 1 | 32,837 | 29,824 | 64 | 0.031897 | 10.277 |
| 1.pdf-depot.edit.fill | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,235 | 19,840 | 28 | 0.022735 | 6.796 |
| 1.pdf-depot.edit.fill | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,825 | 21,888 | 24 | 0.021349 | 7.146 |
| 1.pdf-depot.edit.fill | 3 | fill | yes | yes | yes | no | 1 | 0 | 12,988 | 3,840 | 9 | 0.047930 | 3.399 |
| 1.pdf-depot.edit.refresh | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,229 | 19,840 | 28 | 0.022705 | 5.417 |
| 1.pdf-depot.edit.refresh | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,820 | 21,888 | 24 | 0.021324 | 5.213 |
| 1.pdf-depot.edit.refresh | 3 | preview | yes | yes | yes | no | 2 | 0 | 25,404 | 23,936 | 23 | 0.019998 | 7.195 |
| 1.pdf-depot.edit.version | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,233 | 19,840 | 28 | 0.022725 | 5.242 |
| 1.pdf-depot.edit.version | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,821 | 21,888 | 24 | 0.021329 | 5.140 |
| 1.pdf-depot.edit.version | 3 | skip | yes | no | no | yes | 1 | 0 | 12,339 | 12,032 | 9 | 0.007821 | 4.554 |
| 1.pdf-depot.steady.refresh | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,226 | 19,840 | 28 | 0.022690 | 5.491 |
| 1.pdf-depot.steady.refresh | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,816 | 21,888 | 24 | 0.021304 | 6.230 |
| 1.pdf-depot.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 24,772 | 23,936 | 23 | 0.016838 | 5.695 |
| 1.pdf-depot.steady.version | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,235 | 19,840 | 28 | 0.022735 | 4.763 |
| 1.pdf-depot.steady.version | 2 | skip | yes | no | no | no | 1 | 0 | 11,538 | 11,008 | 9 | 0.008424 | 2.777 |
| 1.pdf-depot.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,569 | 11,008 | 9 | 0.008579 | 2.517 |
| 1.pdf-depot.steady.fill | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,232 | 11,648 | 28 | 0.059584 | 6.498 |
| 1.pdf-depot.steady.fill | 2 | fill | yes | yes | yes | no | 1 | 0 | 12,204 | 11,008 | 10 | 0.011784 | 2.506 |
| 1.pdf-depot.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,567 | 11,008 | 9 | 0.008569 | 2.869 |
| 1.word-stock.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 7,552 | 24 | 0.037281 | 5.316 |
| 1.word-stock.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,291 | 7,936 | 13 | 0.006133 | 2.582 |
| 1.word-stock.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,328 | 7,936 | 15 | 0.006378 | 3.145 |
| 1.word-stock.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 7,552 | 24 | 0.037281 | 5.523 |
| 1.word-stock.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,291 | 7,936 | 13 | 0.006133 | 2.783 |
| 1.word-stock.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,328 | 7,936 | 15 | 0.006378 | 2.801 |
| 1.word-stock.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,101 | 11,648 | 24 | 0.018809 | 4.385 |
| 1.word-stock.steady.refresh | 2 | repeat | yes | yes | yes | no | 2 | 0 | 16,631 | 15,744 | 27 | 0.013117 | 4.597 |
| 1.word-stock.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 16,865 | 15,744 | 29 | 0.014347 | 6.123 |
| 1.word-stock.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 7,552 | 24 | 0.037281 | 6.905 |
| 1.word-stock.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,943 | 15,744 | 27 | 0.024677 | 5.361 |
| 1.word-stock.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,711 | 9,984 | 15 | 0.009077 | 2.925 |
| 1.word-stock.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,101 | 5,504 | 24 | 0.046457 | 4.316 |
| 1.word-stock.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,935 | 15,744 | 27 | 0.024637 | 4.836 |
| 1.word-stock.edit.refresh | 3 | repeat | yes | yes | yes | no | 3 | 1 | 34,634 | 29,824 | 63 | 0.040852 | 7.599 |
| 1.word-stock.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 13,696 | 24 | 0.009633 | 4.761 |
| 1.word-stock.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,943 | 17,792 | 27 | 0.015461 | 5.014 |
| 1.word-stock.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,711 | 9,984 | 15 | 0.009077 | 2.817 |
| 1.read-zh.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,410 | 19,840 | 29 | 0.023640 | 5.363 |
| 1.read-zh.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,254 | 21,888 | 27 | 0.018584 | 5.010 |
| 1.read-zh.edit.refresh | 3 | inline | yes | yes | yes | no | 2 | 0 | 24,096 | 21,888 | 28 | 0.022824 | 5.045 |
| 1.read-zh.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 20,864 | 29 | 0.019072 | 5.151 |
| 1.read-zh.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,262 | 21,888 | 27 | 0.018624 | 5.393 |
| 1.read-zh.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,873 | 11,008 | 14 | 0.010249 | 2.594 |
| 1.read-zh.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 21,632 | 29 | 0.015616 | 5.206 |
| 1.read-zh.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,262 | 22,400 | 27 | 0.016320 | 5.587 |
| 1.read-zh.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,873 | 11,264 | 14 | 0.009097 | 2.740 |
| 1.read-zh.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 19,840 | 29 | 0.023680 | 5.005 |
| 1.read-zh.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 11,452 | 11,008 | 13 | 0.008114 | 3.040 |
| 1.read-zh.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,493 | 11,008 | 14 | 0.008349 | 3.024 |
| 1.read-zh.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 21,888 | 29 | 0.014464 | 5.130 |
| 1.read-zh.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 11,452 | 11,008 | 13 | 0.008114 | 2.741 |
| 1.read-zh.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,493 | 11,008 | 14 | 0.008349 | 2.706 |
| 1.read-zh.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,410 | 15,744 | 29 | 0.042072 | 4.993 |
| 1.read-zh.steady.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,254 | 21,888 | 27 | 0.018584 | 4.996 |
| 1.read-zh.steady.refresh | 3 | inline | yes | yes | yes | no | 2 | 0 | 24,096 | 21,888 | 28 | 0.022824 | 6.017 |
| 2.pdf-depot.steady.fill | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,236 | 19,840 | 28 | 0.022740 | 7.002 |
| 2.pdf-depot.steady.fill | 2 | fill | yes | yes | yes | no | 1 | 0 | 12,208 | 11,008 | 10 | 0.011804 | 4.238 |
| 2.pdf-depot.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,571 | 11,008 | 9 | 0.008589 | 3.204 |
| 2.pdf-depot.steady.version | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,233 | 19,840 | 28 | 0.022725 | 6.496 |
| 2.pdf-depot.steady.version | 2 | skip | yes | no | no | no | 1 | 0 | 11,536 | 11,008 | 9 | 0.008414 | 2.640 |
| 2.pdf-depot.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,567 | 11,008 | 9 | 0.008569 | 2.849 |
| 2.pdf-depot.steady.refresh | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,224 | 11,648 | 28 | 0.059544 | 5.051 |
| 2.pdf-depot.steady.refresh | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,810 | 21,888 | 24 | 0.021274 | 4.685 |
| 2.pdf-depot.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 24,766 | 23,936 | 23 | 0.016808 | 4.640 |
| 2.pdf-depot.edit.refresh | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,227 | 19,840 | 28 | 0.022695 | 4.829 |
| 2.pdf-depot.edit.refresh | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,818 | 21,888 | 24 | 0.021314 | 4.897 |
| 2.pdf-depot.edit.refresh | 3 | preview | yes | yes | yes | no | 2 | 0 | 25,404 | 23,936 | 23 | 0.019998 | 4.762 |
| 2.pdf-depot.edit.fill | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,235 | 19,840 | 28 | 0.022735 | 4.947 |
| 2.pdf-depot.edit.fill | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,828 | 21,888 | 24 | 0.021364 | 5.471 |
| 2.pdf-depot.edit.fill | 3 | fill | yes | yes | yes | no | 1 | 0 | 12,991 | 12,032 | 9 | 0.011081 | 2.994 |
| 2.pdf-depot.edit.version | 1 | preview | yes | yes | yes | no | 2 | 0 | 22,234 | 19,840 | 28 | 0.022730 | 5.381 |
| 2.pdf-depot.edit.version | 2 | preview | yes | yes | yes | no | 2 | 0 | 23,824 | 21,888 | 24 | 0.021344 | 4.775 |
| 2.pdf-depot.edit.version | 3 | skip | yes | no | no | yes | 1 | 0 | 12,341 | 12,032 | 9 | 0.007831 | 2.624 |
| 2.word-stock.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 13,696 | 24 | 0.009633 | 5.182 |
| 2.word-stock.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,943 | 15,744 | 27 | 0.024677 | 5.335 |
| 2.word-stock.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,711 | 9,984 | 15 | 0.009077 | 2.788 |
| 2.word-stock.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,101 | 13,696 | 24 | 0.009593 | 4.953 |
| 2.word-stock.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,935 | 17,792 | 27 | 0.015421 | 5.437 |
| 2.word-stock.edit.refresh | 3 | repeat | yes | yes | yes | no | 3 | 1 | 34,631 | 29,824 | 62 | 0.040807 | 8.069 |
| 2.word-stock.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 7,552 | 24 | 0.037281 | 5.120 |
| 2.word-stock.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 18,943 | 15,744 | 27 | 0.024677 | 5.911 |
| 2.word-stock.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,711 | 9,984 | 15 | 0.009077 | 2.917 |
| 2.word-stock.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 13,696 | 24 | 0.009633 | 6.191 |
| 2.word-stock.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,291 | 7,936 | 13 | 0.006133 | 3.086 |
| 2.word-stock.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,328 | 7,936 | 15 | 0.006378 | 4.766 |
| 2.word-stock.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,109 | 5,760 | 24 | 0.045345 | 5.147 |
| 2.word-stock.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,291 | 7,936 | 13 | 0.006133 | 2.737 |
| 2.word-stock.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,328 | 7,936 | 15 | 0.006378 | 2.482 |
| 2.word-stock.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,101 | 11,648 | 24 | 0.018809 | 5.188 |
| 2.word-stock.steady.refresh | 2 | repeat | yes | yes | yes | no | 2 | 0 | 16,633 | 9,600 | 27 | 0.040775 | 4.712 |
| 2.word-stock.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 16,870 | 15,744 | 29 | 0.014372 | 4.498 |
| 2.read-zh.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,410 | 19,840 | 29 | 0.023640 | 5.355 |
| 2.read-zh.steady.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,254 | 20,864 | 27 | 0.023192 | 5.704 |
| 2.read-zh.steady.refresh | 3 | inline | yes | yes | yes | no | 2 | 0 | 24,096 | 21,888 | 28 | 0.022824 | 4.770 |
| 2.read-zh.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 20,864 | 29 | 0.019072 | 8.098 |
| 2.read-zh.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 11,452 | 11,008 | 13 | 0.008114 | 2.995 |
| 2.read-zh.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,493 | 11,008 | 14 | 0.008349 | 2.749 |
| 2.read-zh.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 21,888 | 29 | 0.014464 | 5.491 |
| 2.read-zh.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 11,452 | 11,008 | 13 | 0.008114 | 2.630 |
| 2.read-zh.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,493 | 11,008 | 14 | 0.008349 | 2.704 |
| 2.read-zh.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 22,144 | 29 | 0.013312 | 4.695 |
| 2.read-zh.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,262 | 23,040 | 27 | 0.013440 | 4.664 |
| 2.read-zh.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,873 | 11,776 | 14 | 0.006793 | 3.578 |
| 2.read-zh.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,410 | 20,864 | 29 | 0.019032 | 6.832 |
| 2.read-zh.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,254 | 21,888 | 27 | 0.018584 | 5.679 |
| 2.read-zh.edit.refresh | 3 | inline | yes | yes | yes | no | 2 | 0 | 24,096 | 21,888 | 28 | 0.022824 | 5.027 |
| 2.read-zh.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 22,418 | 21,888 | 29 | 0.014464 | 5.306 |
| 2.read-zh.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 23,262 | 21,888 | 27 | 0.018624 | 5.231 |
| 2.read-zh.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 11,873 | 11,008 | 14 | 0.010249 | 2.817 |
| 2.ocr-en.edit.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,331 | 7,552 | 28 | 0.038511 | 7.033 |
| 2.ocr-en.edit.fill | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,297 | 15,744 | 29 | 0.026507 | 7.213 |
| 2.ocr-en.edit.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,920 | 9,984 | 13 | 0.010062 | 2.492 |
| 2.ocr-en.edit.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,328 | 9,600 | 28 | 0.029280 | 5.213 |
| 2.ocr-en.edit.version | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,288 | 15,744 | 29 | 0.026462 | 5.423 |
| 2.ocr-en.edit.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 10,914 | 9,984 | 13 | 0.010032 | 3.613 |
| 2.ocr-en.edit.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,309 | 10,496 | 28 | 0.025153 | 7.007 |
| 2.ocr-en.edit.refresh | 2 | inline | yes | yes | yes | no | 2 | 0 | 19,277 | 15,488 | 29 | 0.027559 | 6.480 |
| 2.ocr-en.edit.refresh | 3 | repeat | yes | yes | yes | no | 3 | 1 | 33,059 | 32,256 | 76 | 0.022423 | 8.445 |
| 2.ocr-en.steady.refresh | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,312 | 10,496 | 28 | 0.025168 | 5.393 |
| 2.ocr-en.steady.refresh | 2 | repeat | yes | yes | yes | no | 2 | 0 | 16,911 | 15,488 | 29 | 0.015729 | 5.763 |
| 2.ocr-en.steady.refresh | 3 | repeat | yes | yes | yes | no | 2 | 0 | 17,158 | 16,512 | 27 | 0.012296 | 4.948 |
| 2.ocr-en.steady.fill | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,337 | 13,696 | 28 | 0.010893 | 5.004 |
| 2.ocr-en.steady.fill | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,447 | 7,936 | 15 | 0.006973 | 3.120 |
| 2.ocr-en.steady.fill | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,489 | 7,936 | 13 | 0.007123 | 2.448 |
| 2.ocr-en.steady.version | 1 | inline | yes | yes | yes | no | 2 | 0 | 14,338 | 9,600 | 28 | 0.029330 | 5.318 |
| 2.ocr-en.steady.version | 2 | skip | yes | yes | yes | no | 1 | 0 | 8,448 | 7,936 | 15 | 0.006978 | 3.348 |
| 2.ocr-en.steady.version | 3 | skip | yes | yes | yes | no | 1 | 0 | 8,490 | 7,936 | 13 | 0.007128 | 2.664 |
