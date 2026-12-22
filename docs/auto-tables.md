# Automatic previews · measured results

[Protocol](auto.md) · [Sanitized records](../evidence/auto.jsonl)

Hit rate is cached input divided by all input. USD uses reported token counts and standard prices. Seconds are sums except the median. Overall figures include failures. The exploratory shared subset includes only tasks solved by all three arms.

Local paths come from the plugin after the source returns. Calls count recorded responses. The [accounting notes](auto.md#accounting) cover interruptions and retry costs.

| Sample | Arm | Exact | Calls | Reads | Input | Cached | Hit | Output | Tokens | USD | API s | Wall s | Median s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | eager | 8/8 | 16 | 0 | 180,191 | 129,152 | 71.68% | 285 | 180,476 | 0.3283210 | 41.885 | 47.248 | 5.7700 |
| All | guarded | 8/8 | 16 | 0 | 149,283 | 99,712 | 66.79% | 388 | 149,671 | 0.3093510 | 43.311 | 48.750 | 5.8900 |
| All | auto | 8/8 | 16 | 0 | 145,854 | 96,640 | 66.26% | 285 | 146,139 | 0.3029400 | 48.694 | 54.040 | 5.1165 |
| Original six | eager | 6/6 | 12 | 0 | 101,891 | 62,848 | 61.68% | 229 | 102,120 | 0.2335090 | 31.860 | 36.100 | 6.1170 |
| Original six | guarded | 6/6 | 12 | 0 | 104,371 | 64,128 | 61.44% | 280 | 104,651 | 0.2416790 | 32.688 | 36.982 | 6.0415 |
| Original six | auto | 6/6 | 12 | 0 | 101,854 | 64,640 | 63.46% | 229 | 102,083 | 0.2252600 | 26.084 | 30.297 | 5.0355 |
| Large PDFs | eager | 2/2 | 4 | 0 | 78,300 | 66,304 | 84.68% | 56 | 78,356 | 0.0948120 | 10.025 | 11.148 | 5.5740 |
| Large PDFs | guarded | 2/2 | 4 | 0 | 44,912 | 35,584 | 79.23% | 108 | 45,020 | 0.0676720 | 10.623 | 11.768 | 5.8840 |
| Large PDFs | auto | 2/2 | 4 | 0 | 44,000 | 32,000 | 72.73% | 56 | 44,056 | 0.0776800 | 22.610 | 23.743 | 11.8715 |
| Shared | eager | 8/8 | 16 | 0 | 180,191 | 129,152 | 71.68% | 285 | 180,476 | 0.3283210 | 41.885 | 47.248 | 5.7700 |
| Shared | guarded | 8/8 | 16 | 0 | 149,283 | 99,712 | 66.79% | 388 | 149,671 | 0.3093510 | 43.311 | 48.750 | 5.8900 |
| Shared | auto | 8/8 | 16 | 0 | 145,854 | 96,640 | 66.26% | 285 | 146,139 | 0.3029400 | 48.694 | 54.040 | 5.1165 |

## Automatic minus inline

Source is the first request. Later includes all following requests. Cold USD removes the cache discount. USD includes reported cached input. Negative costs indicate savings.

| Task | Source input | Later input | Output | Source cached | Later cached | Cold USD | USD | Wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | +0 | -29 | +0 | +0 | +0 | -0.0001450 | -0.0001450 | -2.649 |
| pdf-three | +0 | +0 | +0 | +8,192 | +0 | +0.0000000 | -0.0368640 | -1.361 |
| word-en | +0 | +0 | +0 | +5,632 | +1,280 | +0.0000000 | -0.0311040 | +0.159 |
| ocr-zh | +0 | -8 | +0 | -6,144 | +0 | -0.0000400 | +0.0276080 | -0.870 |
| pdf-limited | +0 | +0 | +0 | +0 | +0 | +0.0000000 | +0.0000000 | -0.331 |
| read-zh | +0 | +0 | +0 | -6,144 | -1,024 | +0.0000000 | +0.0322560 | -0.751 |
| pdf-open | +0 | -9,053 | +0 | +384 | -3,968 | -0.0452650 | -0.0291370 | +12.224 |
| pdf-late | +0 | -25,247 | +0 | +0 | -30,720 | -0.1262350 | +0.0120050 | +0.371 |

## Selections and follow-ups

Ranges are zero-based with an exclusive end. Tail columns are included in totals. They count the last request after a read, including the answer. Tail time starts when the read decision is ready.

| Trial | Selected | Delivery | Follow-up | Exact | Tokens | Cached | USD | Wall s | Tail tokens | Tail USD | Tail s |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en.eager | — | inline | — | yes | 14,101 | 4,864 | 0.0494170 | 7.691 | 0 | 0.0000000 | 0.000 |
| ocr-en.guarded | — | inline | — | yes | 14,534 | 7,552 | 0.0394860 | 8.143 | 0 | 0.0000000 | 0.000 |
| ocr-en.auto | — | inline | — | yes | 14,072 | 4,864 | 0.0492720 | 5.042 | 0 | 0.0000000 | 0.000 |
| pdf-three.eager | — | inline | — | yes | 22,993 | 11,648 | 0.0633740 | 6.292 | 0 | 0.0000000 | 0.000 |
| pdf-three.auto | — | inline | — | yes | 22,993 | 19,840 | 0.0265100 | 4.931 | 0 | 0.0000000 | 0.000 |
| pdf-three.guarded | `/total_pages`, `/pages[1:3]` | preview | — | yes | 23,056 | 16,640 | 0.0418750 | 5.804 | 0 | 0.0000000 | 0.000 |
| word-en.guarded | — | inline | — | yes | 12,472 | 4,736 | 0.0419730 | 5.102 | 0 | 0.0000000 | 0.000 |
| word-en.eager | — | inline | — | yes | 12,040 | 4,864 | 0.0392370 | 4.870 | 0 | 0.0000000 | 0.000 |
| word-en.auto | — | inline | — | yes | 12,040 | 11,776 | 0.0081330 | 5.029 | 0 | 0.0000000 | 0.000 |
| ocr-zh.guarded | `/metadata/height`, `/lines`, `/lines/-` | invalid | — | yes | 19,005 | 12,544 | 0.0406770 | 6.322 | 0 | 0.0000000 | 0.000 |
| ocr-zh.auto | — | inline | — | yes | 18,392 | 9,600 | 0.0502350 | 5.758 | 0 | 0.0000000 | 0.000 |
| ocr-zh.eager | — | inline | — | yes | 18,400 | 15,744 | 0.0226270 | 6.628 | 0 | 0.0000000 | 0.000 |
| pdf-limited.auto | — | inline | — | yes | 12,411 | 4,864 | 0.0410920 | 4.346 | 0 | 0.0000000 | 0.000 |
| pdf-limited.eager | — | inline | — | yes | 12,411 | 4,864 | 0.0410920 | 4.677 | 0 | 0.0000000 | 0.000 |
| pdf-limited.guarded | — | inline | — | yes | 12,843 | 11,648 | 0.0127240 | 5.332 | 0 | 0.0000000 | 0.000 |
| read-zh.auto | — | inline | — | yes | 22,175 | 13,696 | 0.0500180 | 5.191 | 0 | 0.0000000 | 0.000 |
| read-zh.guarded | — | inline | — | yes | 22,741 | 11,008 | 0.0649440 | 6.279 | 0 | 0.0000000 | 0.000 |
| read-zh.eager | — | inline | — | yes | 22,175 | 20,864 | 0.0177620 | 5.942 | 0 | 0.0000000 | 0.000 |
| pdf-open.eager | — | inline | — | yes | 31,081 | 19,840 | 0.0668250 | 5.550 | 0 | 0.0000000 | 0.000 |
| pdf-open.guarded | `/total_pages`, `/pages[0:1]` | preview | — | yes | 22,510 | 15,744 | 0.0430520 | 5.792 | 0 | 0.0000000 | 0.000 |
| pdf-open.auto | local `/pages/0` | preview | — | yes | 22,028 | 16,256 | 0.0376880 | 17.774 | 0 | 0.0000000 | 0.000 |
| pdf-late.auto | local `/pages/46` | preview | — | yes | 22,028 | 15,744 | 0.0399920 | 5.969 | 0 | 0.0000000 | 0.000 |
| pdf-late.guarded | `/total_pages`, `/pages[46:47]` | preview | — | yes | 22,510 | 19,840 | 0.0246200 | 5.976 | 0 | 0.0000000 | 0.000 |
| pdf-late.eager | — | inline | — | yes | 47,275 | 46,464 | 0.0279870 | 5.598 | 0 | 0.0000000 | 0.000 |

## Per-request usage

| Trial | Step | Input | Cached | Output | API ms | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| ocr-en.eager | source | 5807 | 0 | 14 | 3398 | completed |
| ocr-en.eager | answer | 8262 | 4864 | 18 | 3168 | completed |
| ocr-en.guarded | source | 6023 | 1664 | 14 | 4957 | completed |
| ocr-en.guarded | answer | 8479 | 5888 | 18 | 2039 | completed |
| ocr-en.auto | source | 5807 | 0 | 14 | 1800 | completed |
| ocr-en.auto | answer | 8233 | 4864 | 18 | 2115 | completed |
| pdf-three.eager | source | 10613 | 1664 | 14 | 3144 | completed |
| pdf-three.eager | answer | 12347 | 9984 | 19 | 2666 | completed |
| pdf-three.auto | source | 10613 | 9856 | 14 | 2126 | completed |
| pdf-three.auto | answer | 12347 | 9984 | 19 | 2307 | completed |
| pdf-three.guarded | source | 10896 | 5888 | 40 | 2493 | completed |
| pdf-three.guarded | answer | 12101 | 10752 | 19 | 2841 | completed |
| word-en.guarded | source | 5951 | 0 | 14 | 1960 | completed |
| word-en.guarded | answer | 6484 | 4736 | 23 | 2469 | completed |
| word-en.eager | source | 5735 | 0 | 14 | 2289 | completed |
| word-en.eager | answer | 6268 | 4864 | 23 | 1993 | completed |
| word-en.auto | source | 5735 | 5632 | 14 | 2307 | completed |
| word-en.auto | answer | 6268 | 6144 | 23 | 2147 | completed |
| ocr-zh.guarded | source | 8878 | 3840 | 39 | 2561 | completed |
| ocr-zh.guarded | answer | 10043 | 8704 | 45 | 2785 | completed |
| ocr-zh.auto | source | 8595 | 1664 | 14 | 2085 | completed |
| ocr-zh.auto | answer | 9738 | 7936 | 45 | 2681 | completed |
| ocr-zh.eager | source | 8595 | 7808 | 14 | 3526 | completed |
| ocr-zh.eager | answer | 9746 | 7936 | 45 | 2084 | completed |
| pdf-limited.auto | source | 5750 | 0 | 14 | 1995 | completed |
| pdf-limited.auto | answer | 6624 | 4864 | 23 | 1858 | completed |
| pdf-limited.eager | source | 5750 | 0 | 14 | 2119 | completed |
| pdf-limited.eager | answer | 6624 | 4864 | 23 | 2058 | completed |
| pdf-limited.guarded | source | 5966 | 5760 | 14 | 2580 | completed |
| pdf-limited.guarded | answer | 6840 | 5888 | 23 | 2254 | completed |
| read-zh.auto | source | 10882 | 3712 | 14 | 2159 | completed |
| read-zh.auto | answer | 11262 | 9984 | 17 | 2504 | completed |
| read-zh.guarded | source | 11165 | 0 | 14 | 2385 | completed |
| read-zh.guarded | answer | 11545 | 11008 | 17 | 3364 | completed |
| read-zh.eager | source | 10882 | 9856 | 14 | 3036 | completed |
| read-zh.eager | answer | 11262 | 11008 | 17 | 2379 | completed |
| pdf-open.eager | source | 10607 | 9856 | 14 | 2113 | completed |
| pdf-open.eager | answer | 20446 | 9984 | 14 | 2913 | completed |
| pdf-open.guarded | source | 10890 | 5760 | 40 | 2730 | completed |
| pdf-open.guarded | answer | 11566 | 9984 | 14 | 2520 | completed |
| pdf-open.auto | source | 10607 | 10240 | 14 | 8199 | completed |
| pdf-open.auto | answer | 11393 | 6016 | 14 | 9038 | completed |
| pdf-late.auto | source | 10607 | 9856 | 14 | 2503 | completed |
| pdf-late.auto | answer | 11393 | 5888 | 14 | 2870 | completed |
| pdf-late.guarded | source | 10890 | 9856 | 40 | 2571 | completed |
| pdf-late.guarded | answer | 11566 | 9984 | 14 | 2802 | completed |
| pdf-late.eager | source | 10607 | 9856 | 14 | 2359 | completed |
| pdf-late.eager | answer | 36640 | 36608 | 14 | 2640 | completed |
