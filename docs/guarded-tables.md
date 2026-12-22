# Guarded first reads · measured results

[Protocol](guarded.md) · [Sanitized records](../evidence/guarded.jsonl)

Hit rate is cached input divided by all input. USD uses reported token counts and standard prices. Seconds are sums except the median. Overall figures include failures. The exploratory shared subset includes only tasks solved by all three arms.

Calls count recorded responses. Transport attempts without usage are excluded from token and cost totals. See the [interruption log](guarded.md#interrupted-requests) for the published run.

| Sample | Arm | Exact | Calls | Reads | Input | Cached | Hit | Output | Tokens | USD | API s | Wall s | Median s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | eager | 8/8 | 16 | 0 | 180,173 | 77,440 | 42.98% | 285 | 180,458 | 0.5609350 | 70.127 | 75.592 | 6.7260 |
| All | first | 7/8 | 19 | 3 | 164,917 | 94,592 | 57.36% | 461 | 165,378 | 0.4127510 | 83.481 | 88.874 | 8.4760 |
| All | guarded | 8/8 | 16 | 0 | 149,298 | 75,136 | 50.33% | 389 | 149,687 | 0.4200480 | 50.814 | 56.010 | 5.7820 |
| Original six | eager | 6/6 | 12 | 0 | 101,873 | 43,904 | 43.10% | 229 | 102,102 | 0.3186670 | 58.974 | 63.331 | 7.6225 |
| Original six | first | 5/6 | 15 | 3 | 119,981 | 67,200 | 56.01% | 358 | 120,339 | 0.3082450 | 73.110 | 77.386 | 11.0340 |
| Original six | guarded | 6/6 | 12 | 0 | 104,383 | 43,648 | 41.82% | 281 | 104,664 | 0.3339290 | 40.654 | 44.766 | 5.7820 |
| Large PDFs | eager | 2/2 | 4 | 0 | 78,300 | 33,536 | 42.83% | 56 | 78,356 | 0.2422680 | 11.153 | 12.261 | 6.1305 |
| Large PDFs | first | 2/2 | 4 | 0 | 44,936 | 27,392 | 60.96% | 103 | 45,039 | 0.1045060 | 10.371 | 11.488 | 5.7440 |
| Large PDFs | guarded | 2/2 | 4 | 0 | 44,915 | 31,488 | 70.11% | 108 | 45,023 | 0.0861190 | 10.160 | 11.244 | 5.6220 |
| Shared | eager | 7/7 | 14 | 0 | 161,834 | 67,840 | 41.92% | 226 | 162,060 | 0.5106700 | 64.919 | 69.384 | 7.2440 |
| Shared | first | 7/7 | 17 | 3 | 147,025 | 82,944 | 56.41% | 429 | 147,454 | 0.3747470 | 79.023 | 83.450 | 9.7070 |
| Shared | guarded | 7/7 | 14 | 0 | 130,362 | 67,200 | 51.55% | 304 | 130,666 | 0.3585300 | 45.740 | 50.002 | 5.7540 |

## Selections and follow-ups

Ranges are zero-based with an exclusive end. Tail columns are included in totals. They count the last request after a read, including the answer. Tail time starts when the read decision is ready.

| Trial | Selected | Delivery | Follow-up | Exact | Tokens | Cached | USD | Wall s | Tail tokens | Tail USD | Tail s |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en.eager | — | inline | — | yes | 14,085 | 4,864 | 0.0493370 | 9.037 | 0 | 0.0000000 | 0.000 |
| ocr-en.first | — | directory | `/width`, `/full_text` | yes | 18,917 | 11,776 | 0.0434930 | 9.707 | 6,712 | 0.0075140 | 2.561 |
| ocr-en.guarded | — | inline | — | yes | 14,533 | 5,888 | 0.0469690 | 5.810 | 0 | 0.0000000 | 0.000 |
| pdf-three.eager | — | inline | — | yes | 22,993 | 9,984 | 0.0708620 | 5.523 | 0 | 0.0000000 | 0.000 |
| pdf-three.guarded | `/total_pages`, `/pages[1:3]` | preview | — | yes | 23,054 | 11,648 | 0.0643290 | 5.754 | 0 | 0.0000000 | 0.000 |
| pdf-three.first | `/total_pages`, `/pages[1:3]` | preview | — | yes | 23,078 | 11,648 | 0.0644490 | 12.361 | 0 | 0.0000000 | 0.000 |
| word-en.first | — | directory | `(root)` | yes | 18,605 | 9,728 | 0.0510240 | 7.245 | 6,584 | 0.0069990 | 2.077 |
| word-en.eager | — | inline | — | yes | 12,040 | 4,864 | 0.0392370 | 5.095 | 0 | 0.0000000 | 0.000 |
| word-en.guarded | — | inline | — | yes | 12,472 | 1,664 | 0.0557970 | 4.397 | 0 | 0.0000000 | 0.000 |
| ocr-zh.first | — | directory | — | no | 17,924 | 11,648 | 0.0380040 | 5.424 | 0 | 0.0000000 | 0.000 |
| ocr-zh.guarded | `/metadata/pixelHeight`, `/lines`, `/lines/-` | invalid | — | yes | 19,021 | 7,936 | 0.0615180 | 6.008 | 0 | 0.0000000 | 0.000 |
| ocr-zh.eager | — | inline | — | yes | 18,398 | 9,600 | 0.0502650 | 6.208 | 0 | 0.0000000 | 0.000 |
| pdf-limited.guarded | — | inline | — | yes | 12,843 | 5,504 | 0.0403720 | 5.313 | 0 | 0.0000000 | 0.000 |
| pdf-limited.eager | — | inline | — | yes | 12,411 | 4,608 | 0.0422440 | 18.634 | 0 | 0.0000000 | 0.000 |
| pdf-limited.first | — | directory | `/total_pages`, `/pages`, `/warning` | yes | 19,050 | 9,728 | 0.0536990 | 24.968 | 6,919 | 0.0086740 | 11.412 |
| read-zh.guarded | — | inline | — | yes | 22,741 | 11,008 | 0.0649440 | 17.484 | 0 | 0.0000000 | 0.000 |
| read-zh.first | — | inline | — | yes | 22,765 | 12,672 | 0.0575760 | 17.681 | 0 | 0.0000000 | 0.000 |
| read-zh.eager | — | inline | — | yes | 22,175 | 9,984 | 0.0667220 | 18.834 | 0 | 0.0000000 | 0.000 |
| pdf-open.eager | — | inline | — | yes | 31,081 | 13,696 | 0.0944730 | 5.017 | 0 | 0.0000000 | 0.000 |
| pdf-open.first | `/total_pages`, `/pages/0/text` | preview | — | yes | 22,504 | 11,648 | 0.0613290 | 5.702 | 0 | 0.0000000 | 0.000 |
| pdf-open.guarded | `/total_pages`, `/pages[0:1]` | preview | — | yes | 22,511 | 19,840 | 0.0246250 | 6.318 | 0 | 0.0000000 | 0.000 |
| pdf-late.guarded | `/total_pages`, `/pages[46:47]` | preview | — | yes | 22,512 | 11,648 | 0.0614940 | 4.926 | 0 | 0.0000000 | 0.000 |
| pdf-late.first | `/total_pages`, `/pages[46:47]` | preview | — | yes | 22,535 | 15,744 | 0.0431770 | 5.786 | 0 | 0.0000000 | 0.000 |
| pdf-late.eager | — | inline | — | yes | 47,275 | 19,840 | 0.1477950 | 7.244 | 0 | 0.0000000 | 0.000 |

## Per-request usage

| Trial | Step | Input | Cached | Output | API ms | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| ocr-en.eager | source | 5807 | 0 | 14 | 3596 | completed |
| ocr-en.eager | answer | 8246 | 4864 | 18 | 4244 | completed |
| ocr-en.first | source | 6022 | 0 | 14 | 2267 | completed |
| ocr-en.first | read | 6125 | 5888 | 44 | 3760 | completed |
| ocr-en.first | answer | 6694 | 5888 | 18 | 2532 | completed |
| ocr-en.guarded | source | 6023 | 0 | 14 | 2147 | completed |
| ocr-en.guarded | answer | 8478 | 5888 | 18 | 2580 | completed |
| pdf-three.eager | source | 10613 | 0 | 14 | 2879 | completed |
| pdf-three.eager | answer | 12347 | 9984 | 19 | 2144 | completed |
| pdf-three.guarded | source | 10896 | 1664 | 40 | 2731 | completed |
| pdf-three.guarded | answer | 12099 | 9984 | 19 | 2526 | completed |
| pdf-three.first | source | 10908 | 1664 | 40 | 6409 | completed |
| pdf-three.first | answer | 12111 | 9984 | 19 | 5444 | completed |
| word-en.first | source | 5950 | 0 | 14 | 2272 | completed |
| word-en.first | read | 6023 | 3840 | 34 | 2300 | completed |
| word-en.first | answer | 6561 | 5888 | 23 | 2046 | completed |
| word-en.eager | source | 5735 | 0 | 14 | 2320 | completed |
| word-en.eager | answer | 6268 | 4864 | 23 | 2147 | completed |
| word-en.guarded | source | 5951 | 1664 | 14 | 1881 | completed |
| word-en.guarded | answer | 6484 | 0 | 23 | 1942 | completed |
| ocr-zh.first | source | 8890 | 3712 | 14 | 2112 | completed |
| ocr-zh.first | answer | 9002 | 7936 | 18 | 2346 | completed |
| ocr-zh.guarded | source | 8878 | 0 | 40 | 2582 | completed |
| ocr-zh.guarded | answer | 10058 | 7936 | 45 | 2492 | completed |
| ocr-zh.eager | source | 8595 | 1664 | 14 | 2303 | completed |
| ocr-zh.eager | answer | 9744 | 7936 | 45 | 2905 | completed |
| pdf-limited.guarded | source | 5966 | 1664 | 14 | 2456 | completed |
| pdf-limited.guarded | answer | 6840 | 3840 | 23 | 2360 | completed |
| pdf-limited.eager | source | 5750 | 0 | 14 | 9074 | completed |
| pdf-limited.eager | answer | 6624 | 4608 | 23 | 9071 | completed |
| pdf-limited.first | source | 5965 | 0 | 14 | 7358 | completed |
| pdf-limited.first | read | 6100 | 3840 | 52 | 5721 | completed |
| pdf-limited.first | answer | 6896 | 5888 | 23 | 11389 | completed |
| read-zh.guarded | source | 11165 | 0 | 14 | 4965 | completed |
| read-zh.guarded | answer | 11545 | 11008 | 17 | 11992 | completed |
| read-zh.first | source | 11177 | 1664 | 14 | 9100 | completed |
| read-zh.first | answer | 11557 | 11008 | 17 | 8054 | completed |
| read-zh.eager | source | 10882 | 0 | 14 | 7752 | completed |
| read-zh.eager | answer | 11262 | 9984 | 17 | 10539 | completed |
| pdf-open.eager | source | 10607 | 3712 | 14 | 2103 | completed |
| pdf-open.eager | answer | 20446 | 9984 | 14 | 2398 | completed |
| pdf-open.first | source | 10902 | 1664 | 35 | 2575 | completed |
| pdf-open.first | answer | 11553 | 9984 | 14 | 2599 | completed |
| pdf-open.guarded | source | 10890 | 9856 | 40 | 3581 | completed |
| pdf-open.guarded | answer | 11567 | 9984 | 14 | 2238 | completed |
| pdf-late.guarded | source | 10890 | 1664 | 40 | 2250 | completed |
| pdf-late.guarded | answer | 11568 | 9984 | 14 | 2091 | completed |
| pdf-late.first | source | 10902 | 5760 | 40 | 2529 | completed |
| pdf-late.first | answer | 11579 | 9984 | 14 | 2668 | completed |
| pdf-late.eager | source | 10607 | 9856 | 14 | 2174 | completed |
| pdf-late.eager | answer | 36640 | 9984 | 14 | 4478 | completed |
