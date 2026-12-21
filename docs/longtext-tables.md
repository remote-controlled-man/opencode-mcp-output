# Long-text token counts

See [external duplicates](nonchart.md) and [reversible full text](internal.md) for definitions.

## o200k_base

### External duplicates

| Case | Route | Off | Default | Deduplicated | Saved |
| --- | --- | ---: | ---: | ---: | ---: |
| fetch-en | direct | 489 | 489 | 489 | 0 |
| fetch-en | code | 489 | 489 | 489 | 0 |
| fetch-zh | direct | 353 | 353 | 353 | 0 |
| fetch-zh | code | 353 | 353 | 353 | 0 |
| web-en | direct | 467 | 958 | 491 | 467 |
| web-en | code | 491 | 958 | 491 | 467 |
| web-zh | direct | 325 | 664 | 339 | 325 |
| web-zh | code | 339 | 664 | 339 | 325 |
| word-en | direct | 467 | 958 | 491 | 467 |
| word-en | code | 491 | 958 | 491 | 467 |
| word-zh | direct | 325 | 664 | 339 | 325 |
| word-zh | code | 339 | 664 | 339 | 325 |
| read-en | direct | 467 | 958 | 491 | 467 |
| read-en | code | 491 | 958 | 491 | 467 |
| read-zh | direct | 325 | 664 | 339 | 325 |
| read-zh | code | 339 | 664 | 339 | 325 |
| ocr_text-en | direct | 495 | 1006 | 511 | 495 |
| ocr_text-en | code | 511 | 1006 | 511 | 495 |
| ocr_text-zh | direct | 331 | 671 | 340 | 331 |
| ocr_text-zh | code | 340 | 671 | 340 | 331 |
| ocr_image-en | direct | 3754 | 3754 | 3754 | 0 |
| ocr_image-en | code | 2876 | 2876 | 2876 | 0 |
| ocr_image-zh | direct | 1721 | 1721 | 1721 | 0 |
| ocr_image-zh | code | 1383 | 1383 | 1383 | 0 |
| pdf-en | direct | 495 | 1040 | 545 | 495 |
| pdf-en | code | 545 | 1040 | 545 | 495 |
| extract-en | direct | 549 | 549 | 549 | 0 |
| extract-en | code | 530 | 530 | 530 | 0 |
| Total | all | 20080 | 27663 | 20269 | 7394 |

### Reversible full text

| Case | Route | Before | Minify only | View | Saved | Beyond minifying | View + resend |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | direct | 3748 | 2849 | 2395 | 1353 | 454 | 5244 |
| ocr-en | code | 2857 | 2857 | 2404 | 453 | 453 | 5261 |
| ocr-zh | direct | 1715 | 1388 | 1107 | 608 | 281 | 2495 |
| ocr-zh | code | 1377 | 1377 | 1096 | 281 | 281 | 2473 |
| pdf-one | direct | 1087 | 1058 | 605 | 482 | 453 | 1663 |
| pdf-one | code | 1058 | 1058 | 605 | 453 | 453 | 1663 |
| pdf-three | direct | 3201 | 3142 | 1676 | 1525 | 1466 | 4818 |
| pdf-three | code | 3142 | 3142 | 1676 | 1466 | 1466 | 4818 |
| pdf-limited | direct | 1479 | 1432 | 823 | 656 | 609 | 2255 |
| pdf-limited | code | 1432 | 1432 | 823 | 609 | 609 | 2255 |
| pdf-short | direct | 155 | 155 | 155 | 0 | 0 | 155 |
| pdf-short | code | 123 | 123 | 123 | 0 | 0 | 123 |
| Total | all | 21374 | 20013 | 13488 | 7886 | 6525 | 33223 |

## cl100k_base

### External duplicates

| Case | Route | Off | Default | Deduplicated | Saved |
| --- | --- | ---: | ---: | ---: | ---: |
| fetch-en | direct | 491 | 491 | 491 | 0 |
| fetch-en | code | 491 | 491 | 491 | 0 |
| fetch-zh | direct | 467 | 467 | 467 | 0 |
| fetch-zh | code | 467 | 467 | 467 | 0 |
| web-en | direct | 469 | 962 | 493 | 469 |
| web-en | code | 493 | 962 | 493 | 469 |
| web-zh | direct | 442 | 898 | 456 | 442 |
| web-zh | code | 456 | 898 | 456 | 442 |
| word-en | direct | 469 | 962 | 493 | 469 |
| word-en | code | 493 | 962 | 493 | 469 |
| word-zh | direct | 442 | 898 | 456 | 442 |
| word-zh | code | 456 | 898 | 456 | 442 |
| read-en | direct | 469 | 962 | 493 | 469 |
| read-en | code | 493 | 962 | 493 | 469 |
| read-zh | direct | 442 | 898 | 456 | 442 |
| read-zh | code | 456 | 898 | 456 | 442 |
| ocr_text-en | direct | 495 | 1003 | 508 | 495 |
| ocr_text-en | code | 508 | 1003 | 508 | 495 |
| ocr_text-zh | direct | 448 | 905 | 457 | 448 |
| ocr_text-zh | code | 457 | 905 | 457 | 448 |
| ocr_image-en | direct | 3749 | 3749 | 3749 | 0 |
| ocr_image-en | code | 2868 | 2868 | 2868 | 0 |
| ocr_image-zh | direct | 1953 | 1953 | 1953 | 0 |
| ocr_image-zh | code | 1612 | 1612 | 1612 | 0 |
| pdf-en | direct | 495 | 1041 | 546 | 495 |
| pdf-en | code | 546 | 1041 | 546 | 495 |
| extract-en | direct | 546 | 546 | 546 | 0 |
| extract-en | code | 526 | 526 | 526 | 0 |
| Total | all | 21699 | 30228 | 21886 | 8342 |

### Reversible full text

| Case | Route | Before | Minify only | View | Saved | Beyond minifying | View + resend |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | direct | 3743 | 2841 | 2394 | 1349 | 447 | 5235 |
| ocr-en | code | 2849 | 2849 | 2401 | 448 | 448 | 5250 |
| ocr-zh | direct | 1947 | 1617 | 1220 | 727 | 397 | 2837 |
| ocr-zh | code | 1606 | 1606 | 1209 | 397 | 397 | 2815 |
| pdf-one | direct | 1082 | 1052 | 602 | 480 | 450 | 1654 |
| pdf-one | code | 1052 | 1052 | 602 | 450 | 450 | 1654 |
| pdf-three | direct | 3186 | 3126 | 1670 | 1516 | 1456 | 4796 |
| pdf-three | code | 3126 | 3126 | 1670 | 1456 | 1456 | 4796 |
| pdf-limited | direct | 1488 | 1440 | 831 | 657 | 609 | 2271 |
| pdf-limited | code | 1440 | 1440 | 831 | 609 | 609 | 2271 |
| pdf-short | direct | 167 | 167 | 167 | 0 | 0 | 167 |
| pdf-short | code | 134 | 134 | 134 | 0 | 0 | 134 |
| Total | all | 21820 | 20450 | 13731 | 8089 | 6719 | 33880 |
