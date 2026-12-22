# First-call field selection · local results

[Protocol and limits](first.md) · [Sanitized captures](../evidence/first.jsonl)

Exact is the fixture parser score. Turns include the source and final answer. Time measures local execution. USD and +3 s/turn are scenarios. No paid requests.

| Order | Arm | Exact | Turns | Input | Generated | Total | Prefix | Cold USD | Prefix USD | Local s | +3 s/turn |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| forward | eager | 8/8 | 16 | 209,561 | 322 | 209,883 | 81,996 | 1.057465 | 0.688483 | 5.504 | 53.504 |
| forward | deferred | 8/8 | 23 | 241,129 | 583 | 241,712 | 105,432 | 1.223135 | 0.748691 | 5.192 | 74.192 |
| forward | first | 8/8 | 16 | 170,461 | 487 | 170,948 | 40,555 | 0.866915 | 0.684418 | 5.308 | 53.308 |
| forward | stable | 8/8 | 16 | 171,653 | 487 | 172,140 | 83,462 | 0.872875 | 0.497296 | 5.126 | 53.126 |
| reverse | eager | 8/8 | 16 | 209,561 | 322 | 209,883 | 81,996 | 1.057465 | 0.688483 | 7.135 | 55.135 |
| reverse | deferred | 8/8 | 23 | 241,141 | 587 | 241,728 | 105,436 | 1.223315 | 0.748853 | 7.276 | 76.276 |
| reverse | first | 8/8 | 16 | 170,460 | 487 | 170,947 | 40,555 | 0.866910 | 0.684412 | 7.092 | 55.092 |
| reverse | stable | 8/8 | 16 | 171,658 | 487 | 172,145 | 83,462 | 0.872900 | 0.497321 | 5.181 | 53.181 |
| both | eager | 16/16 | 32 | 419,122 | 644 | 419,766 | 163,992 | 2.114930 | 1.376966 | 12.639 | 108.639 |
| both | deferred | 16/16 | 46 | 482,270 | 1,170 | 483,440 | 210,868 | 2.446450 | 1.497544 | 12.468 | 150.468 |
| both | first | 16/16 | 32 | 340,921 | 974 | 341,895 | 81,110 | 1.733825 | 1.368830 | 12.400 | 108.400 |
| both | stable | 16/16 | 32 | 343,311 | 974 | 344,285 | 166,924 | 1.745775 | 0.994617 | 10.307 | 106.307 |

## Paired tasks

Each cell sums the forward and reverse trials. Groups give **inline / deferred / first / stable**. The preview column counts actual previews for first and stable separately.

| Task | Mode | Previews | Turns | Total tokens | Cold USD | Prefix USD | Local s |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| ocr-en | code | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 30,308 / 39,412 / 25,918 / 26,160 | 0.15359 / 0.20091 / 0.13264 / 0.13385 | 0.09703 / 0.13774 / 0.12904 / 0.07621 | 2.234 / 2.288 / 2.302 / 2.262 |
| pdf-three | direct | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 56,150 / 82,324 / 55,691 / 55,934 | 0.28245 / 0.41559 / 0.28160 / 0.28282 | 0.16461 / 0.25001 / 0.23666 / 0.16298 | 1.024 / 0.970 / 0.961 / 0.939 |
| word-en | code | 0/2 / 0/2 | 4 / 6 / 4 / 4 | 26,060 / 39,726 / 26,112 / 26,588 | 0.13240 / 0.20213 / 0.13331 / 0.13569 | 0.07657 / 0.13998 / 0.07748 / 0.07879 | 1.117 / 1.120 / 1.153 / 1.076 |
| ocr-zh | direct | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 44,720 / 65,718 / 44,123 / 44,363 | 0.22700 / 0.33402 / 0.22517 / 0.22637 | 0.13206 / 0.19114 / 0.18022 / 0.12943 | 2.133 / 2.154 / 2.124 / 1.999 |
| pdf-limited | code | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 26,866 / 39,190 / 25,784 / 26,024 | 0.13673 / 0.20042 / 0.13262 / 0.13382 | 0.08077 / 0.13760 / 0.12902 / 0.07679 | 1.351 / 1.319 / 1.263 / 0.948 |
| read-zh | direct | 0/2 / 0/2 | 4 / 4 / 4 / 4 | 54,780 / 54,780 / 55,238 / 55,714 | 0.27540 / 0.27540 / 0.27829 / 0.28067 | 0.15413 / 0.15413 / 0.15611 / 0.15741 | 1.446 / 1.508 / 1.660 / 0.968 |
| pdf-open | direct | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 73,286 / 81,136 / 54,511 / 54,750 | 0.36788 / 0.40888 / 0.27505 / 0.27625 | 0.25010 / 0.24337 / 0.23011 / 0.15647 | 1.400 / 1.465 / 1.414 / 0.993 |
| pdf-late | direct | 2/2 / 2/2 | 4 / 6 / 4 / 4 | 107,596 / 81,154 / 54,518 / 54,752 | 0.53948 / 0.40909 / 0.27514 / 0.27631 | 0.42170 / 0.24356 / 0.23019 / 0.15653 | 1.934 / 1.644 / 1.523 / 1.122 |

## Session details

Follow-up includes the reader call and its result. Inline fallback includes the full reversible or original view. Prefix is the repeated initial sequence of whole items.

| Order | Task | Arm | Delivery | Exact | Turns | Input | Generated | Prefix | Local ms |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| forward | ocr-en | eager | inline | yes | 2 | 15112 | 41 | 6285 | 1089 |
| forward | ocr-en | deferred | follow-up | yes | 3 | 19635 | 79 | 7021 | 1136 |
| forward | ocr-en | first | preview | yes | 2 | 12898 | 61 | 400 | 1119 |
| forward | pdf-three | eager | inline | yes | 2 | 28041 | 34 | 13093 | 554 |
| forward | pdf-three | first | preview | yes | 2 | 27782 | 63 | 4994 | 490 |
| forward | pdf-three | deferred | follow-up | yes | 3 | 41081 | 79 | 18398 | 469 |
| forward | word-en | deferred | follow-up | yes | 3 | 19790 | 69 | 6904 | 539 |
| forward | word-en | eager | inline | yes | 2 | 12988 | 42 | 6203 | 540 |
| forward | word-en | first | inline | yes | 2 | 13001 | 55 | 6203 | 542 |
| forward | ocr-zh | deferred | follow-up | yes | 3 | 32749 | 108 | 15874 | 998 |
| forward | ocr-zh | first | preview | yes | 2 | 21971 | 91 | 4994 | 949 |
| forward | ocr-zh | eager | inline | yes | 2 | 22293 | 68 | 10549 | 880 |
| forward | pdf-limited | first | preview | yes | 2 | 12819 | 74 | 400 | 458 |
| forward | pdf-limited | eager | inline | yes | 2 | 13385 | 48 | 6218 | 452 |
| forward | pdf-limited | deferred | follow-up | yes | 3 | 19501 | 88 | 6979 | 470 |
| forward | read-zh | first | inline | yes | 2 | 27577 | 42 | 13576 | 682 |
| forward | read-zh | deferred | inline | yes | 2 | 27360 | 30 | 13474 | 507 |
| forward | read-zh | eager | inline | yes | 2 | 27360 | 30 | 13474 | 520 |
| forward | pdf-open | eager | inline | yes | 2 | 36614 | 29 | 13087 | 479 |
| forward | pdf-open | deferred | follow-up | yes | 3 | 40504 | 64 | 18390 | 506 |
| forward | pdf-open | first | preview | yes | 2 | 27206 | 50 | 4994 | 499 |
| forward | pdf-late | first | preview | yes | 2 | 27207 | 51 | 4994 | 569 |
| forward | pdf-late | deferred | follow-up | yes | 3 | 40509 | 66 | 18392 | 567 |
| forward | pdf-late | eager | inline | yes | 2 | 53768 | 30 | 13087 | 990 |
| reverse | pdf-late | eager | inline | yes | 2 | 53768 | 30 | 13087 | 944 |
| reverse | pdf-late | deferred | follow-up | yes | 3 | 40512 | 67 | 18393 | 1077 |
| reverse | pdf-late | first | preview | yes | 2 | 27209 | 51 | 4994 | 954 |
| reverse | pdf-open | first | preview | yes | 2 | 27205 | 50 | 4994 | 915 |
| reverse | pdf-open | deferred | follow-up | yes | 3 | 40504 | 64 | 18390 | 959 |
| reverse | pdf-open | eager | inline | yes | 2 | 36614 | 29 | 13087 | 921 |
| reverse | read-zh | eager | inline | yes | 2 | 27360 | 30 | 13474 | 926 |
| reverse | read-zh | deferred | inline | yes | 2 | 27360 | 30 | 13474 | 1001 |
| reverse | read-zh | first | inline | yes | 2 | 27577 | 42 | 13576 | 978 |
| reverse | pdf-limited | deferred | follow-up | yes | 3 | 19510 | 91 | 6982 | 849 |
| reverse | pdf-limited | eager | inline | yes | 2 | 13385 | 48 | 6218 | 899 |
| reverse | pdf-limited | first | preview | yes | 2 | 12817 | 74 | 400 | 805 |
| reverse | ocr-zh | eager | inline | yes | 2 | 22291 | 68 | 10549 | 1253 |
| reverse | ocr-zh | first | preview | yes | 2 | 21970 | 91 | 4994 | 1175 |
| reverse | ocr-zh | deferred | follow-up | yes | 3 | 32752 | 109 | 15875 | 1156 |
| reverse | word-en | first | inline | yes | 2 | 13001 | 55 | 6203 | 611 |
| reverse | word-en | eager | inline | yes | 2 | 12988 | 42 | 6203 | 577 |
| reverse | word-en | deferred | follow-up | yes | 3 | 19796 | 71 | 6906 | 581 |
| reverse | pdf-three | deferred | follow-up | yes | 3 | 41084 | 80 | 18399 | 501 |
| reverse | pdf-three | first | preview | yes | 2 | 27783 | 63 | 4994 | 471 |
| reverse | pdf-three | eager | inline | yes | 2 | 28041 | 34 | 13093 | 470 |
| reverse | ocr-en | first | preview | yes | 2 | 12898 | 61 | 400 | 1183 |
| reverse | ocr-en | deferred | follow-up | yes | 3 | 19623 | 75 | 7017 | 1152 |
| reverse | ocr-en | eager | inline | yes | 2 | 15114 | 41 | 6285 | 1145 |
| forward | ocr-en | stable | preview | yes | 2 | 13018 | 61 | 6404 | 1110 |
| forward | pdf-three | stable | preview | yes | 2 | 27903 | 63 | 13315 | 477 |
| forward | word-en | stable | inline | yes | 2 | 13239 | 55 | 6322 | 541 |
| forward | ocr-zh | stable | preview | yes | 2 | 22089 | 91 | 10771 | 993 |
| forward | pdf-limited | stable | preview | yes | 2 | 12939 | 74 | 6337 | 465 |
| forward | read-zh | stable | inline | yes | 2 | 27815 | 42 | 13695 | 489 |
| forward | pdf-open | stable | preview | yes | 2 | 27325 | 50 | 13309 | 494 |
| forward | pdf-late | stable | preview | yes | 2 | 27325 | 51 | 13309 | 557 |
| reverse | pdf-late | stable | preview | yes | 2 | 27325 | 51 | 13309 | 565 |
| reverse | pdf-open | stable | preview | yes | 2 | 27325 | 50 | 13309 | 499 |
| reverse | read-zh | stable | inline | yes | 2 | 27815 | 42 | 13695 | 479 |
| reverse | pdf-limited | stable | preview | yes | 2 | 12937 | 74 | 6337 | 483 |
| reverse | ocr-zh | stable | preview | yes | 2 | 22092 | 91 | 10771 | 1006 |
| reverse | word-en | stable | inline | yes | 2 | 13239 | 55 | 6322 | 535 |
| reverse | pdf-three | stable | preview | yes | 2 | 27905 | 63 | 13315 | 462 |
| reverse | ocr-en | stable | preview | yes | 2 | 13020 | 61 | 6404 | 1152 |
