# Responses API replay

Snapshot `gpt-5.5-2026-04-23`. [Method](cache.md) · [Usage records](../evidence/usage.jsonl)

Cached tokens are part of input. Cold USD reprices the replay without hits. Adjusted output replaces intermediate replies with estimated scripted calls.

| Case and plan | Requests | Input | Cached | Output | Total | Cold USD | Replay USD | Adjusted output | Adjusted USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 4 | 31085 | 12032 | 20 | 31105 | 0.156025 | 0.101881 | 95 | 0.104131 |
| serial | 8 | 56010 | 35072 | 40 | 56050 | 0.281250 | 0.123426 | 206 | 0.128406 |
| batch | 6 | 42244 | 18944 | 30 | 42274 | 0.212120 | 0.126872 | 180 | 0.131372 |
| stable-batch | 6 | 42527 | 24064 | 30 | 42557 | 0.213535 | 0.105247 | 177 | 0.109657 |
| preview | 4 | 28074 | 1408 | 20 | 28094 | 0.140970 | 0.134634 | 95 | 0.136884 |
| stable-preview | 4 | 28250 | 12032 | 20 | 28270 | 0.141850 | 0.087706 | 95 | 0.089956 |
| all | 32 | 228190 | 103552 | 160 | 228350 | 1.145750 | 0.679766 | 848 | 0.700406 |
| ocr-en.code.eager | 2 | 13510 | 4480 | 10 | 13520 | 0.067850 | 0.047690 | 66 | 0.049370 |
| ocr-en.code.serial | 4 | 23096 | 11008 | 20 | 23116 | 0.116080 | 0.066544 | 124 | 0.069664 |
| ocr-en.code.batch | 3 | 17392 | 9984 | 15 | 17407 | 0.087410 | 0.042482 | 109 | 0.045302 |
| ocr-en.code.stable-batch | 3 | 17532 | 8960 | 15 | 17547 | 0.088110 | 0.047790 | 107 | 0.050550 |
| ocr-en.code.preview | 2 | 11489 | 0 | 10 | 11499 | 0.057745 | 0.057745 | 66 | 0.059425 |
| ocr-en.code.stable-preview | 2 | 11576 | 4480 | 10 | 11586 | 0.058180 | 0.038020 | 66 | 0.039700 |
| pdf-three.direct.eager | 2 | 17575 | 7552 | 10 | 17585 | 0.088175 | 0.054191 | 29 | 0.054761 |
| pdf-three.direct.serial | 4 | 32914 | 24064 | 20 | 32934 | 0.165170 | 0.056882 | 82 | 0.058742 |
| pdf-three.direct.batch | 3 | 24852 | 8960 | 15 | 24867 | 0.124710 | 0.084390 | 71 | 0.086070 |
| pdf-three.direct.stable-batch | 3 | 24995 | 15104 | 15 | 25010 | 0.125425 | 0.057457 | 70 | 0.059107 |
| pdf-three.direct.preview | 2 | 16585 | 1408 | 10 | 16595 | 0.083225 | 0.076889 | 29 | 0.077459 |
| pdf-three.direct.stable-preview | 2 | 16674 | 7552 | 10 | 16684 | 0.083670 | 0.049686 | 29 | 0.050256 |

## Reprice first requests without any cache benefit

All later steps retain their observed hits. This changes only the price assumption.

| Plan | First-step cached tokens | Replay USD with first steps cold |
| --- | ---: | ---: |
| eager | 0 | 0.101881 |
| serial | 7552 | 0.157410 |
| batch | 4480 | 0.147032 |
| stable-batch | 0 | 0.105247 |
| preview | 0 | 0.134634 |
| stable-preview | 0 | 0.087706 |

## Individual requests in replay order

| Case, plan and step | Input | Cached | Output | Replay USD |
| --- | ---: | ---: | ---: | ---: |
| ocr-en.code.eager.0 | 5513 | 0 | 5 | 0.027715 |
| ocr-en.code.eager.1 | 7997 | 4480 | 5 | 0.019975 |
| ocr-en.code.serial.0 | 5513 | 0 | 5 | 0.027715 |
| ocr-en.code.serial.1 | 5738 | 0 | 5 | 0.028840 |
| ocr-en.code.serial.2 | 5789 | 5504 | 5 | 0.004327 |
| ocr-en.code.serial.3 | 6056 | 5504 | 5 | 0.005662 |
| ocr-en.code.batch.0 | 5513 | 4480 | 5 | 0.007555 |
| ocr-en.code.batch.1 | 5799 | 0 | 5 | 0.029145 |
| ocr-en.code.batch.2 | 6080 | 5504 | 5 | 0.005782 |
| ocr-en.code.stable-batch.0 | 5659 | 0 | 5 | 0.028445 |
| ocr-en.code.stable-batch.1 | 5797 | 3456 | 5 | 0.013583 |
| ocr-en.code.stable-batch.2 | 6076 | 5504 | 5 | 0.005762 |
| ocr-en.code.preview.0 | 5513 | 0 | 5 | 0.027715 |
| ocr-en.code.preview.1 | 5976 | 0 | 5 | 0.030030 |
| ocr-en.code.stable-preview.0 | 5599 | 0 | 5 | 0.028145 |
| ocr-en.code.stable-preview.1 | 5977 | 4480 | 5 | 0.009875 |
| pdf-three.direct.eager.0 | 7925 | 0 | 5 | 0.039775 |
| pdf-three.direct.eager.1 | 9650 | 7552 | 5 | 0.014416 |
| pdf-three.direct.serial.0 | 7925 | 7552 | 5 | 0.005791 |
| pdf-three.direct.serial.1 | 8105 | 1408 | 5 | 0.034339 |
| pdf-three.direct.serial.2 | 8153 | 7552 | 5 | 0.006931 |
| pdf-three.direct.serial.3 | 8731 | 7552 | 5 | 0.009821 |
| pdf-three.direct.batch.0 | 7925 | 0 | 5 | 0.039775 |
| pdf-three.direct.batch.1 | 8167 | 1408 | 5 | 0.034649 |
| pdf-three.direct.batch.2 | 8760 | 7552 | 5 | 0.009966 |
| pdf-three.direct.stable-batch.0 | 8071 | 0 | 5 | 0.040505 |
| pdf-three.direct.stable-batch.1 | 8166 | 7552 | 5 | 0.006996 |
| pdf-three.direct.stable-batch.2 | 8758 | 7552 | 5 | 0.009956 |
| pdf-three.direct.preview.0 | 7925 | 0 | 5 | 0.039775 |
| pdf-three.direct.preview.1 | 8660 | 1408 | 5 | 0.037114 |
| pdf-three.direct.stable-preview.0 | 8011 | 0 | 5 | 0.040205 |
| pdf-three.direct.stable-preview.1 | 8663 | 7552 | 5 | 0.009481 |
