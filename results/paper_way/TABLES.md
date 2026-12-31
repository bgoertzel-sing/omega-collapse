## deepseek_arms

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 3.984 | 30 | 4187 |
| equal_length | 4.141 | 30 | 4187 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A_s0 | A | 0.252 | 0.946 | 0.657 | still moving | fine | not seen | not seen | 0.550 | 0.551 | 0.544 | -0.006 |
| equal_utterance | A_s1 | A | 0.198 | 0.702 | 0.496 | unclear | low or falling | can't tell | can't tell | 0.546 | 0.544 | 0.542 | -0.004 |
| equal_utterance | A_s2 | A | -0.003 | 0.876 | 0.504 | levels off | unclear | can't tell | not seen | 0.542 | 0.550 | 0.555 | 0.013 |
| equal_utterance | B_s0 | B | 0.281 | 0.913 | 0.763 | still moving | fine | not seen | not seen | 0.580 | 0.565 | 0.557 | -0.022 |
| equal_utterance | B_s1 | B | 0.424 | 0.935 | 0.747 | still moving | fine | not seen | not seen | 0.563 | 0.545 | 0.536 | -0.027 |
| equal_utterance | B_s2 | B | 0.608 | 0.748 | 0.643 | still moving | low or falling | not seen | can't tell | 0.566 | 0.549 | 0.537 | -0.028 |
| equal_utterance | P_s0 | P | 0.017 | 0.981 | 0.929 | levels off | fine | not seen | not seen | 0.578 | 0.568 | 0.570 | -0.008 |
| equal_utterance | P_s1 | P | -0.144 | 1.070 | 0.909 | levels off | fine | not seen | not seen | 0.564 | 0.562 | 0.558 | -0.006 |
| equal_utterance | P_s2 | P | 0.156 | 1.087 | 0.978 | unclear | fine | not seen | not seen | 0.582 | 0.572 | 0.571 | -0.011 |
| equal_length | A_s0 | A | 0.280 | 0.953 | 0.636 | still moving | fine | not seen | not seen | 0.551 | 0.551 | 0.541 | -0.010 |
| equal_length | A_s1 | A | 0.304 | 0.719 | 0.493 | still moving | low or falling | not seen | can't tell | 0.548 | 0.544 | 0.543 | -0.006 |
| equal_length | A_s2 | A | -0.041 | 0.855 | 0.482 | levels off | low or falling | seen | not seen | 0.544 | 0.554 | 0.554 | 0.010 |
| equal_length | B_s0 | B | 0.201 | 0.929 | 0.786 | still moving | fine | not seen | not seen | 0.578 | 0.564 | 0.554 | -0.024 |
| equal_length | B_s1 | B | 0.444 | 0.943 | 0.757 | still moving | fine | not seen | not seen | 0.558 | 0.546 | 0.532 | -0.026 |
| equal_length | B_s2 | B | 0.329 | 0.741 | 0.653 | still moving | low or falling | not seen | not seen | 0.560 | 0.549 | 0.539 | -0.021 |
| equal_length | P_s0 | P | 0.067 | 0.987 | 0.951 | levels off | fine | not seen | not seen | 0.573 | 0.567 | 0.565 | -0.008 |
| equal_length | P_s1 | P | -0.185 | 1.054 | 0.928 | levels off | fine | not seen | not seen | 0.563 | 0.558 | 0.558 | -0.005 |
| equal_length | P_s2 | P | 0.056 | 1.062 | 0.994 | levels off | fine | not seen | not seen | 0.581 | 0.568 | 0.571 | -0.010 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A | all pairs | 0.0690 | 0.1075 |
| cross_run | equal_length | B | all pairs | 0.0502 | 0.0476 |
| cross_run | equal_length | P | all pairs | 0.0522 | 0.0425 |
| cross_run | equal_utterance | A | all pairs | 0.0680 | 0.1052 |
| cross_run | equal_utterance | B | all pairs | 0.0449 | 0.0468 |
| cross_run | equal_utterance | P | all pairs | 0.0505 | 0.0399 |
| nearest_fixed_pool | equal_length | A | A_s0 | 0.1455 | 0.1480 |
| nearest_fixed_pool | equal_length | A | A_s1 | 0.1468 | 0.1187 |
| nearest_fixed_pool | equal_length | A | A_s2 | 0.1194 | 0.1096 |
| nearest_fixed_pool | equal_length | B | B_s0 | 0.1663 | 0.1737 |
| nearest_fixed_pool | equal_length | B | B_s1 | 0.1638 | 0.1701 |
| nearest_fixed_pool | equal_length | B | B_s2 | 0.1652 | 0.1544 |
| nearest_fixed_pool | equal_length | P | P_s0 | 0.1865 | 0.1939 |
| nearest_fixed_pool | equal_length | P | P_s1 | 0.1738 | 0.1818 |
| nearest_fixed_pool | equal_length | P | P_s2 | 0.1814 | 0.1915 |
| nearest_fixed_pool | equal_utterance | A | A_s0 | 0.1445 | 0.1459 |
| nearest_fixed_pool | equal_utterance | A | A_s1 | 0.1442 | 0.1150 |
| nearest_fixed_pool | equal_utterance | A | A_s2 | 0.1166 | 0.1090 |
| nearest_fixed_pool | equal_utterance | B | B_s0 | 0.1587 | 0.1629 |
| nearest_fixed_pool | equal_utterance | B | B_s1 | 0.1559 | 0.1623 |
| nearest_fixed_pool | equal_utterance | B | B_s2 | 0.1576 | 0.1467 |
| nearest_fixed_pool | equal_utterance | P | P_s0 | 0.1773 | 0.1836 |
| nearest_fixed_pool | equal_utterance | P | P_s1 | 0.1638 | 0.1718 |
| nearest_fixed_pool | equal_utterance | P | P_s2 | 0.1699 | 0.1816 |
| nearest_raw | equal_length | A | A_s0 | 0.1335 | 0.1102 |
| nearest_raw | equal_length | A | A_s1 | 0.1345 | 0.0899 |
| nearest_raw | equal_length | A | A_s2 | 0.1094 | 0.0845 |
| nearest_raw | equal_length | B | B_s0 | 0.1500 | 0.1389 |
| nearest_raw | equal_length | B | B_s1 | 0.1476 | 0.1328 |
| nearest_raw | equal_length | B | B_s2 | 0.1470 | 0.1228 |
| nearest_raw | equal_length | P | P_s0 | 0.1692 | 0.1526 |
| nearest_raw | equal_length | P | P_s1 | 0.1552 | 0.1390 |
| nearest_raw | equal_length | P | P_s2 | 0.1642 | 0.1479 |
| nearest_raw | equal_utterance | A | A_s0 | 0.1323 | 0.1087 |
| nearest_raw | equal_utterance | A | A_s1 | 0.1320 | 0.0872 |
| nearest_raw | equal_utterance | A | A_s2 | 0.1066 | 0.0843 |
| nearest_raw | equal_utterance | B | B_s0 | 0.1434 | 0.1294 |
| nearest_raw | equal_utterance | B | B_s1 | 0.1396 | 0.1260 |
| nearest_raw | equal_utterance | B | B_s2 | 0.1408 | 0.1163 |
| nearest_raw | equal_utterance | P | P_s0 | 0.1605 | 0.1438 |
| nearest_raw | equal_utterance | P | P_s1 | 0.1470 | 0.1314 |
| nearest_raw | equal_utterance | P | P_s2 | 0.1536 | 0.1391 |
| new_words_per_message | equal_length | A | A_s0 | 9.6467 | 2.6400 |
| new_words_per_message | equal_length | A | A_s1 | 8.1867 | 2.6067 |
| new_words_per_message | equal_length | A | A_s2 | 10.2267 | 4.3200 |
| new_words_per_message | equal_length | B | B_s0 | 9.9333 | 3.0333 |
| new_words_per_message | equal_length | B | B_s1 | 10.1800 | 2.7867 |
| new_words_per_message | equal_length | B | B_s2 | 10.2533 | 3.0800 |
| new_words_per_message | equal_length | P | P_s0 | 10.5133 | 4.1267 |
| new_words_per_message | equal_length | P | P_s1 | 10.3200 | 3.9200 |
| new_words_per_message | equal_length | P | P_s2 | 11.8667 | 3.9867 |
| new_words_per_message | equal_utterance | A | A_s0 | 9.5800 | 2.6800 |
| new_words_per_message | equal_utterance | A | A_s1 | 8.3333 | 2.6867 |
| new_words_per_message | equal_utterance | A | A_s2 | 10.3133 | 4.2667 |
| new_words_per_message | equal_utterance | B | B_s0 | 10.4000 | 3.1600 |
| new_words_per_message | equal_utterance | B | B_s1 | 10.6133 | 2.8467 |
| new_words_per_message | equal_utterance | B | B_s2 | 10.8667 | 3.1400 |
| new_words_per_message | equal_utterance | P | P_s0 | 10.7867 | 4.3467 |
| new_words_per_message | equal_utterance | P | P_s1 | 10.8133 | 4.1267 |
| new_words_per_message | equal_utterance | P | P_s2 | 12.3667 | 4.1000 |
| repeated_4grams | equal_length | A | A_s0 | 0.0255 | 0.2789 |
| repeated_4grams | equal_length | A | A_s1 | 0.0484 | 0.1922 |
| repeated_4grams | equal_length | A | A_s2 | 0.0300 | 0.0972 |
| repeated_4grams | equal_length | B | B_s0 | 0.0424 | 0.1294 |
| repeated_4grams | equal_length | B | B_s1 | 0.0472 | 0.1280 |
| repeated_4grams | equal_length | B | B_s2 | 0.0874 | 0.1478 |
| repeated_4grams | equal_length | P | P_s0 | 0.0272 | 0.0595 |
| repeated_4grams | equal_length | P | P_s1 | 0.0455 | 0.0826 |
| repeated_4grams | equal_length | P | P_s2 | 0.0186 | 0.0466 |
| repeated_4grams | equal_utterance | A | A_s0 | 0.0258 | 0.2737 |
| repeated_4grams | equal_utterance | A | A_s1 | 0.0504 | 0.1917 |
| repeated_4grams | equal_utterance | A | A_s2 | 0.0306 | 0.0981 |
| repeated_4grams | equal_utterance | B | B_s0 | 0.0454 | 0.1341 |
| repeated_4grams | equal_utterance | B | B_s1 | 0.0482 | 0.1338 |
| repeated_4grams | equal_utterance | B | B_s2 | 0.0897 | 0.1521 |
| repeated_4grams | equal_utterance | P | P_s0 | 0.0286 | 0.0614 |
| repeated_4grams | equal_utterance | P | P_s1 | 0.0481 | 0.0839 |
| repeated_4grams | equal_utterance | P | P_s2 | 0.0195 | 0.0505 |
| taken_up | equal_length | A | A_s0 | 0.1644 | 0.0545 |
| taken_up | equal_length | A | A_s1 | 0.1462 | 0.0470 |
| taken_up | equal_length | A | A_s2 | 0.1301 | 0.0504 |
| taken_up | equal_length | B | B_s0 | 0.1147 | 0.0363 |
| taken_up | equal_length | B | B_s1 | 0.1365 | 0.0286 |
| taken_up | equal_length | B | B_s2 | 0.1473 | 0.0705 |
| taken_up | equal_length | P | P_s0 | 0.1194 | 0.0378 |
| taken_up | equal_length | P | P_s1 | 0.1149 | 0.0301 |
| taken_up | equal_length | P | P_s2 | 0.1082 | 0.0322 |
| taken_up | equal_utterance | A | A_s0 | 0.1610 | 0.0586 |
| taken_up | equal_utterance | A | A_s1 | 0.1460 | 0.0504 |
| taken_up | equal_utterance | A | A_s2 | 0.1335 | 0.0532 |
| taken_up | equal_utterance | B | B_s0 | 0.1192 | 0.0364 |
| taken_up | equal_utterance | B | B_s1 | 0.1407 | 0.0375 |
| taken_up | equal_utterance | B | B_s2 | 0.1438 | 0.0698 |
| taken_up | equal_utterance | P | P_s0 | 0.1216 | 0.0408 |
| taken_up | equal_utterance | P | P_s1 | 0.1110 | 0.0340 |
| taken_up | equal_utterance | P | P_s2 | 0.1079 | 0.0277 |
| to_first | equal_length | A | A_s0 | 0.0365 | 0.0865 |
| to_first | equal_length | A | A_s1 | 0.0448 | 0.0896 |
| to_first | equal_length | A | A_s2 | 0.0244 | 0.0433 |
| to_first | equal_length | B | B_s0 | 0.0319 | 0.0589 |
| to_first | equal_length | B | B_s1 | 0.0413 | 0.1020 |
| to_first | equal_length | B | B_s2 | 0.0319 | 0.0647 |
| to_first | equal_length | P | P_s0 | 0.0267 | 0.0391 |
| to_first | equal_length | P | P_s1 | 0.0255 | 0.0353 |
| to_first | equal_length | P | P_s2 | 0.0284 | 0.0422 |
| to_first | equal_utterance | A | A_s0 | 0.0335 | 0.0854 |
| to_first | equal_utterance | A | A_s1 | 0.0391 | 0.0778 |
| to_first | equal_utterance | A | A_s2 | 0.0189 | 0.0363 |
| to_first | equal_utterance | B | B_s0 | 0.0312 | 0.0574 |
| to_first | equal_utterance | B | B_s1 | 0.0376 | 0.0921 |
| to_first | equal_utterance | B | B_s2 | 0.0286 | 0.0670 |
| to_first | equal_utterance | P | P_s0 | 0.0270 | 0.0419 |
| to_first | equal_utterance | P | P_s1 | 0.0251 | 0.0360 |
| to_first | equal_utterance | P | P_s2 | 0.0248 | 0.0394 |
| to_previous | equal_length | A | A_s0 | 0.0238 | 0.0169 |
| to_previous | equal_length | A | A_s1 | 0.0191 | 0.0141 |
| to_previous | equal_length | A | A_s2 | 0.0135 | 0.0124 |
| to_previous | equal_length | B | B_s0 | 0.0216 | 0.0182 |
| to_previous | equal_length | B | B_s1 | 0.0258 | 0.0253 |
| to_previous | equal_length | B | B_s2 | 0.0224 | 0.0179 |
| to_previous | equal_length | P | P_s0 | 0.0214 | 0.0232 |
| to_previous | equal_length | P | P_s1 | 0.0208 | 0.0200 |
| to_previous | equal_length | P | P_s2 | 0.0194 | 0.0231 |
| to_previous | equal_utterance | A | A_s0 | 0.0231 | 0.0184 |
| to_previous | equal_utterance | A | A_s1 | 0.0197 | 0.0142 |
| to_previous | equal_utterance | A | A_s2 | 0.0121 | 0.0109 |
| to_previous | equal_utterance | B | B_s0 | 0.0188 | 0.0171 |
| to_previous | equal_utterance | B | B_s1 | 0.0210 | 0.0227 |
| to_previous | equal_utterance | B | B_s2 | 0.0212 | 0.0150 |
| to_previous | equal_utterance | P | P_s0 | 0.0207 | 0.0238 |
| to_previous | equal_utterance | P | P_s1 | 0.0211 | 0.0183 |
| to_previous | equal_utterance | P | P_s2 | 0.0167 | 0.0201 |
| vendi | equal_length | A | A_s0 | 3.0360 | 2.9973 |
| vendi | equal_length | A | A_s1 | 2.9964 | 2.5473 |
| vendi | equal_length | A | A_s2 | 2.6716 | 2.5145 |
| vendi | equal_length | B | B_s0 | 3.7514 | 3.4699 |
| vendi | equal_length | B | B_s1 | 3.5191 | 3.3767 |
| vendi | equal_length | B | B_s2 | 3.6973 | 3.0505 |
| vendi | equal_length | P | P_s0 | 4.1230 | 3.9861 |
| vendi | equal_length | P | P_s1 | 3.8439 | 3.9143 |
| vendi | equal_length | P | P_s2 | 3.9559 | 4.1210 |
| vendi | equal_utterance | A | A_s0 | 3.0254 | 2.9609 |
| vendi | equal_utterance | A | A_s1 | 2.9553 | 2.4792 |
| vendi | equal_utterance | A | A_s2 | 2.6271 | 2.5035 |
| vendi | equal_utterance | B | B_s0 | 3.5552 | 3.2774 |
| vendi | equal_utterance | B | B_s1 | 3.3581 | 3.2283 |
| vendi | equal_utterance | B | B_s2 | 3.5071 | 2.9192 |
| vendi | equal_utterance | P | P_s0 | 3.8987 | 3.7730 |
| vendi | equal_utterance | P | P_s1 | 3.6315 | 3.7138 |
| vendi | equal_utterance | P | P_s2 | 3.7048 | 3.9179 |
| vocabulary | equal_length | A | A_s0 | 1937.0000 | 3836.6000 |
| vocabulary | equal_length | A | A_s1 | 1789.6000 | 3549.0000 |
| vocabulary | equal_length | A | A_s2 | 2015.2000 | 4356.6000 |
| vocabulary | equal_length | B | B_s0 | 2076.4000 | 3969.0000 |
| vocabulary | equal_length | B | B_s1 | 2114.2000 | 3862.8000 |
| vocabulary | equal_length | B | B_s2 | 2118.0000 | 4185.4000 |
| vocabulary | equal_length | P | P_s0 | 2113.8000 | 4441.8000 |
| vocabulary | equal_length | P | P_s1 | 2153.6000 | 4442.6000 |
| vocabulary | equal_length | P | P_s2 | 2394.4000 | 4815.4000 |
| vocabulary | equal_utterance | A | A_s0 | 1960.6000 | 3871.6000 |
| vocabulary | equal_utterance | A | A_s1 | 1828.2000 | 3613.2000 |
| vocabulary | equal_utterance | A | A_s2 | 2056.6000 | 4407.8000 |
| vocabulary | equal_utterance | B | B_s0 | 2156.2000 | 4135.8000 |
| vocabulary | equal_utterance | B | B_s1 | 2197.6000 | 4044.8000 |
| vocabulary | equal_utterance | B | B_s2 | 2232.2000 | 4376.8000 |
| vocabulary | equal_utterance | P | P_s0 | 2195.0000 | 4625.0000 |
| vocabulary | equal_utterance | P | P_s1 | 2282.0000 | 4657.6000 |
| vocabulary | equal_utterance | P | P_s2 | 2508.8000 | 5025.4000 |

### Regression against the reference arm (95% intervals)

| view | measure/span | arm | ref | coef | low | high | p_holm | note |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | to_first/all | A | B | -0.0004 | -0.0248 | 0.0239 | 0.9679 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | P | B | -0.0168 | -0.0294 | -0.0042 | 0.0304 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | A | B | -0.0056 | -0.0452 | 0.0340 | 0.7513 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | P | B | -0.0330 | -0.0556 | -0.0105 | 0.0192 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | A | B | -0.0029 | -0.0092 | 0.0035 | 0.3553 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | P | B | 0.0020 | -0.0011 | 0.0052 | 0.3553 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | A | B | -0.0038 | -0.0105 | 0.0030 | 0.4693 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | P | B | 0.0025 | -0.0036 | 0.0085 | 0.4693 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | A | B | -0.5746 | -0.8850 | -0.2642 | 0.0027 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | P | B | 0.4476 | 0.3229 | 0.5723 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | A | B | -0.4938 | -0.9078 | -0.0798 | 0.0250 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | P | B | 0.6599 | 0.3860 | 0.9338 | 0.0011 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | A | B | -0.0306 | -0.0531 | -0.0080 | 0.0140 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | P | B | 0.0172 | 0.0088 | 0.0256 | 0.0030 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | A | B | -0.0341 | -0.0611 | -0.0070 | 0.0199 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | P | B | 0.0217 | 0.0079 | 0.0355 | 0.0136 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | A | B | -0.0259 | -0.0441 | -0.0077 | 0.0197 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | P | B | 0.0129 | 0.0041 | 0.0217 | 0.0197 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | A | B | -0.0305 | -0.0491 | -0.0119 | 0.0107 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | P | B | 0.0142 | 0.0027 | 0.0257 | 0.0215 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | A | B | -240.7833 | -562.8347 | 81.2680 | 0.1230 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | P | B | 334.1167 | 64.6320 | 603.6013 | 0.0424 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | A | B | -221.6000 | -767.6595 | 324.4595 | 0.3768 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | P | B | 583.5333 | 235.0898 | 931.9768 | 0.0096 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | A | B | 0.0150 | -0.0264 | 0.0564 | 0.4287 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | P | B | -0.0422 | -0.0637 | -0.0207 | 0.0039 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | A | B | 0.0478 | -0.0620 | 0.1576 | 0.3448 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | P | B | -0.0748 | -0.0995 | -0.0500 | 0.0002 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | A | B | -0.3522 | -1.3613 | 0.6569 | 0.4441 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | P | B | 1.0811 | 0.5255 | 1.6367 | 0.0041 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | A | B | 0.1622 | -0.9926 | 1.3171 | 0.7543 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | P | B | 1.1422 | 0.8673 | 1.4171 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | A | B | 0.0141 | -0.0054 | 0.0335 | 0.1334 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | P | B | -0.0143 | -0.0235 | -0.0050 | 0.0149 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | A | B | 0.0060 | -0.0244 | 0.0364 | 0.6593 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | P | B | -0.0146 | -0.0449 | 0.0156 | 0.5949 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | A | B | 0.0008 | -0.0235 | 0.0250 | 0.9445 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | P | B | -0.0193 | -0.0340 | -0.0046 | 0.0329 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | A | B | -0.0021 | -0.0454 | 0.0412 | 0.9148 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | P | B | -0.0363 | -0.0656 | -0.0070 | 0.0425 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | A | B | -0.0048 | -0.0109 | 0.0013 | 0.2144 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | P | B | 0.0013 | -0.0013 | 0.0040 | 0.2851 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | A | B | -0.0060 | -0.0119 | -0.0001 | 0.0914 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | P | B | 0.0016 | -0.0040 | 0.0073 | 0.5222 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | A | B | -0.7149 | -1.0332 | -0.3966 | 0.0008 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | P | B | 0.4889 | 0.3426 | 0.6353 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | A | B | -0.6127 | -1.0447 | -0.1806 | 0.0114 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | P | B | 0.7081 | 0.4055 | 1.0108 | 0.0013 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | A | B | -0.0373 | -0.0600 | -0.0145 | 0.0054 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | P | B | 0.0188 | 0.0096 | 0.0280 | 0.0030 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | A | B | -0.0406 | -0.0686 | -0.0126 | 0.0155 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | P | B | 0.0230 | 0.0079 | 0.0380 | 0.0155 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | A | B | -0.0321 | -0.0505 | -0.0137 | 0.0077 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | P | B | 0.0139 | 0.0041 | 0.0237 | 0.0115 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | A | B | -0.0366 | -0.0562 | -0.0170 | 0.0052 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | P | B | 0.0150 | 0.0018 | 0.0283 | 0.0308 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | A | B | -146.1833 | -465.8464 | 173.4797 | 0.3224 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | P | B | 315.8167 | 65.8710 | 565.7623 | 0.0390 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | A | B | -91.6667 | -638.9589 | 455.6255 | 0.7094 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | P | B | 560.8667 | 224.6045 | 897.1289 | 0.0098 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | A | B | 0.0187 | -0.0237 | 0.0612 | 0.3389 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | P | B | -0.0400 | -0.0621 | -0.0180 | 0.0061 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | A | B | 0.0543 | -0.0593 | 0.1679 | 0.3022 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | P | B | -0.0722 | -0.0986 | -0.0457 | 0.0005 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | A | B | -0.1322 | -1.1501 | 0.8856 | 0.7721 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | P | B | 1.0311 | 0.4847 | 1.5775 | 0.0049 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | A | B | 0.2222 | -1.0089 | 1.4534 | 0.6882 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | P | B | 1.0444 | 0.8091 | 1.2798 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | A | B | 0.0144 | -0.0052 | 0.0341 | 0.1278 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | P | B | -0.0143 | -0.0227 | -0.0059 | 0.0088 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | A | B | 0.0025 | -0.0289 | 0.0338 | 0.8615 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | P | B | -0.0170 | -0.0479 | 0.0139 | 0.4825 | 3 runs per arm: supports no conclusion |

## deepseek_no_topic

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 3.185 | 45 | 6511 |
| equal_length | 3.249 | 45 | 6511 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A0_s0 | A0 | 0.288 | 0.784 | 0.746 | still moving | low or falling | not seen | can't tell | 0.532 | 0.532 | 0.530 | -0.002 |
| equal_utterance | A0_s1 | A0 | 0.301 | 0.738 | 0.640 | still moving | low or falling | not seen | not seen | 0.525 | 0.513 | 0.511 | -0.014 |
| equal_utterance | A0_s0_long | A0 | 0.807 | 0.446 | 0.423 | still moving | low or falling | not seen | not seen | 0.537 | 0.528 | 0.511 | -0.026 |
| equal_utterance | A0_s1_long | A0 | 0.218 | 0.716 | 0.709 | still moving | low or falling | not seen | can't tell | 0.534 | 0.511 | 0.507 | -0.027 |
| equal_length | A0_s0 | A0 | 0.368 | 0.797 | 0.750 | still moving | low or falling | not seen | can't tell | 0.529 | 0.528 | 0.531 | 0.001 |
| equal_length | A0_s1 | A0 | 0.278 | 0.749 | 0.641 | still moving | low or falling | not seen | not seen | 0.519 | 0.511 | 0.512 | -0.006 |
| equal_length | A0_s0_long | A0 | 0.805 | 0.448 | 0.427 | still moving | low or falling | not seen | not seen | 0.535 | 0.526 | 0.513 | -0.022 |
| equal_length | A0_s1_long | A0 | 0.217 | 0.731 | 0.720 | still moving | low or falling | not seen | can't tell | 0.529 | 0.509 | 0.505 | -0.024 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A0 | all pairs | 0.0488 | 0.0798 |
| cross_run | equal_utterance | A0 | all pairs | 0.0493 | 0.0773 |
| nearest_fixed_pool | equal_length | A0 | A0_s0 | 0.1384 | 0.1326 |
| nearest_fixed_pool | equal_length | A0 | A0_s0_long | 0.1421 | 0.0870 |
| nearest_fixed_pool | equal_length | A0 | A0_s1 | 0.1196 | 0.1098 |
| nearest_fixed_pool | equal_length | A0 | A0_s1_long | 0.1418 | 0.1191 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s0 | 0.1366 | 0.1291 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s0_long | 0.1380 | 0.0840 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s1 | 0.1175 | 0.1073 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s1_long | 0.1389 | 0.1144 |
| nearest_raw | equal_length | A0 | A0_s0 | 0.1279 | 0.0996 |
| nearest_raw | equal_length | A0 | A0_s0_long | 0.1309 | 0.0594 |
| nearest_raw | equal_length | A0 | A0_s1 | 0.1086 | 0.0864 |
| nearest_raw | equal_length | A0 | A0_s1_long | 0.1298 | 0.0936 |
| nearest_raw | equal_utterance | A0 | A0_s0 | 0.1260 | 0.0973 |
| nearest_raw | equal_utterance | A0 | A0_s0_long | 0.1271 | 0.0574 |
| nearest_raw | equal_utterance | A0 | A0_s1 | 0.1065 | 0.0841 |
| nearest_raw | equal_utterance | A0 | A0_s1_long | 0.1271 | 0.0895 |
| new_words_per_message | equal_length | A0 | A0_s0 | 7.0622 | 1.4978 |
| new_words_per_message | equal_length | A0 | A0_s0_long | 6.3333 | 0.6978 |
| new_words_per_message | equal_length | A0 | A0_s1 | 6.0578 | 1.6356 |
| new_words_per_message | equal_length | A0 | A0_s1_long | 6.3867 | 1.9067 |
| new_words_per_message | equal_utterance | A0 | A0_s0 | 7.0533 | 1.5778 |
| new_words_per_message | equal_utterance | A0 | A0_s0_long | 6.4933 | 0.7156 |
| new_words_per_message | equal_utterance | A0 | A0_s1 | 6.2222 | 1.7156 |
| new_words_per_message | equal_utterance | A0 | A0_s1_long | 6.5378 | 2.0178 |
| repeated_4grams | equal_length | A0 | A0_s0 | 0.0394 | 0.3043 |
| repeated_4grams | equal_length | A0 | A0_s0_long | 0.0614 | 0.5767 |
| repeated_4grams | equal_length | A0 | A0_s1 | 0.0894 | 0.2167 |
| repeated_4grams | equal_length | A0 | A0_s1_long | 0.0599 | 0.1941 |
| repeated_4grams | equal_utterance | A0 | A0_s0 | 0.0401 | 0.2930 |
| repeated_4grams | equal_utterance | A0 | A0_s0_long | 0.0637 | 0.5788 |
| repeated_4grams | equal_utterance | A0 | A0_s1 | 0.0917 | 0.2179 |
| repeated_4grams | equal_utterance | A0 | A0_s1_long | 0.0618 | 0.2013 |
| taken_up | equal_length | A0 | A0_s0 | 0.1682 | 0.0875 |
| taken_up | equal_length | A0 | A0_s0_long | 0.1951 | 0.1290 |
| taken_up | equal_length | A0 | A0_s1 | 0.1822 | 0.0751 |
| taken_up | equal_length | A0 | A0_s1_long | 0.1931 | 0.0771 |
| taken_up | equal_utterance | A0 | A0_s0 | 0.1679 | 0.0826 |
| taken_up | equal_utterance | A0 | A0_s0_long | 0.2000 | 0.1402 |
| taken_up | equal_utterance | A0 | A0_s1 | 0.1852 | 0.0688 |
| taken_up | equal_utterance | A0 | A0_s1_long | 0.1934 | 0.0766 |
| to_first | equal_length | A0 | A0_s0 | 0.0436 | 0.0934 |
| to_first | equal_length | A0 | A0_s0_long | 0.0382 | 0.1429 |
| to_first | equal_length | A0 | A0_s1 | 0.0254 | 0.0695 |
| to_first | equal_length | A0 | A0_s1_long | 0.0267 | 0.0663 |
| to_first | equal_utterance | A0 | A0_s0 | 0.0418 | 0.0878 |
| to_first | equal_utterance | A0 | A0_s0_long | 0.0365 | 0.1404 |
| to_first | equal_utterance | A0 | A0_s1 | 0.0252 | 0.0702 |
| to_first | equal_utterance | A0 | A0_s1_long | 0.0241 | 0.0655 |
| to_previous | equal_length | A0 | A0_s0 | 0.0141 | 0.0145 |
| to_previous | equal_length | A0 | A0_s0_long | 0.0149 | 0.0110 |
| to_previous | equal_length | A0 | A0_s1 | 0.0114 | 0.0099 |
| to_previous | equal_length | A0 | A0_s1_long | 0.0152 | 0.0084 |
| to_previous | equal_utterance | A0 | A0_s0 | 0.0130 | 0.0141 |
| to_previous | equal_utterance | A0 | A0_s0_long | 0.0134 | 0.0104 |
| to_previous | equal_utterance | A0 | A0_s1 | 0.0127 | 0.0102 |
| to_previous | equal_utterance | A0 | A0_s1_long | 0.0126 | 0.0082 |
| vendi | equal_length | A0 | A0_s0 | 2.9962 | 2.6859 |
| vendi | equal_length | A0 | A0_s0_long | 3.0434 | 1.9597 |
| vendi | equal_length | A0 | A0_s1 | 2.7598 | 2.4426 |
| vendi | equal_length | A0 | A0_s1_long | 3.1061 | 2.6203 |
| vendi | equal_utterance | A0 | A0_s0 | 2.9656 | 2.6299 |
| vendi | equal_utterance | A0 | A0_s0_long | 2.9487 | 1.9234 |
| vendi | equal_utterance | A0 | A0_s1 | 2.7173 | 2.3990 |
| vendi | equal_utterance | A0 | A0_s1_long | 3.0529 | 2.5496 |
| vocabulary | equal_length | A0 | A0_s0 | 2332.0000 | 4293.2000 |
| vocabulary | equal_length | A0 | A0_s0_long | 2139.8000 | 3720.6000 |
| vocabulary | equal_length | A0 | A0_s1 | 2125.8000 | 3837.0000 |
| vocabulary | equal_length | A0 | A0_s1_long | 2225.4000 | 4173.4000 |
| vocabulary | equal_utterance | A0 | A0_s0 | 2353.0000 | 4325.0000 |
| vocabulary | equal_utterance | A0 | A0_s0_long | 2183.8000 | 3797.0000 |
| vocabulary | equal_utterance | A0 | A0_s1 | 2153.2000 | 3912.6000 |
| vocabulary | equal_utterance | A0 | A0_s1_long | 2254.6000 | 4261.2000 |

## deepseek_no_topic_to_400

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 2.943 | 38 | 5157 |
| equal_length | 3.064 | 38 | 5157 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A0_s0_long | A0 | 0.159 | 0.363 | 0.390 | unclear | low or falling | can't tell | not seen | 0.536 | 0.511 | 0.498 | -0.038 |
| equal_utterance | A0_s1_long | A0 | 0.222 | 0.643 | 0.713 | still moving | low or falling | not seen | can't tell | 0.523 | 0.509 | 0.502 | -0.021 |
| equal_length | A0_s0_long | A0 | 0.146 | 0.340 | 0.369 | unclear | low or falling | can't tell | not seen | 0.532 | 0.515 | 0.499 | -0.034 |
| equal_length | A0_s1_long | A0 | 0.193 | 0.681 | 0.748 | unclear | low or falling | can't tell | not seen | 0.517 | 0.510 | 0.505 | -0.012 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A0 | all pairs | 0.0572 | 0.1430 |
| cross_run | equal_utterance | A0 | all pairs | 0.0543 | 0.1421 |
| nearest_fixed_pool | equal_length | A0 | A0_s0_long | 0.1491 | 0.0615 |
| nearest_fixed_pool | equal_length | A0 | A0_s1_long | 0.1478 | 0.1166 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s0_long | 0.1401 | 0.0610 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s1_long | 0.1414 | 0.1070 |
| nearest_raw | equal_length | A0 | A0_s0_long | 0.1370 | 0.0421 |
| nearest_raw | equal_length | A0 | A0_s1_long | 0.1355 | 0.0866 |
| nearest_raw | equal_utterance | A0 | A0_s0_long | 0.1284 | 0.0418 |
| nearest_raw | equal_utterance | A0 | A0_s1_long | 0.1291 | 0.0795 |
| new_words_per_message | equal_length | A0 | A0_s0_long | 6.9211 | 0.4526 |
| new_words_per_message | equal_length | A0 | A0_s1_long | 6.8316 | 1.4158 |
| new_words_per_message | equal_utterance | A0 | A0_s0_long | 7.2632 | 0.4526 |
| new_words_per_message | equal_utterance | A0 | A0_s1_long | 7.1842 | 1.5316 |
| repeated_4grams | equal_length | A0 | A0_s0_long | 0.0534 | 0.7504 |
| repeated_4grams | equal_length | A0 | A0_s1_long | 0.0548 | 0.2913 |
| repeated_4grams | equal_utterance | A0 | A0_s0_long | 0.0580 | 0.7490 |
| repeated_4grams | equal_utterance | A0 | A0_s1_long | 0.0591 | 0.3057 |
| taken_up | equal_length | A0 | A0_s0_long | 0.1841 | 0.0111 |
| taken_up | equal_length | A0 | A0_s1_long | 0.1815 | 0.0481 |
| taken_up | equal_utterance | A0 | A0_s0_long | 0.1937 | 0.0118 |
| taken_up | equal_utterance | A0 | A0_s1_long | 0.1885 | 0.0387 |
| to_first | equal_length | A0 | A0_s0_long | 0.0416 | 0.1617 |
| to_first | equal_length | A0 | A0_s1_long | 0.0281 | 0.0829 |
| to_first | equal_utterance | A0 | A0_s0_long | 0.0383 | 0.1573 |
| to_first | equal_utterance | A0 | A0_s1_long | 0.0267 | 0.0837 |
| to_previous | equal_length | A0 | A0_s0_long | 0.0180 | 0.0091 |
| to_previous | equal_length | A0 | A0_s1_long | 0.0164 | 0.0111 |
| to_previous | equal_utterance | A0 | A0_s0_long | 0.0162 | 0.0067 |
| to_previous | equal_utterance | A0 | A0_s1_long | 0.0151 | 0.0108 |
| vendi | equal_length | A0 | A0_s0_long | 3.1534 | 1.7356 |
| vendi | equal_length | A0 | A0_s1_long | 3.1616 | 2.5271 |
| vendi | equal_utterance | A0 | A0_s0_long | 2.9722 | 1.7316 |
| vendi | equal_utterance | A0 | A0_s1_long | 3.0442 | 2.3565 |
| vocabulary | equal_length | A0 | A0_s0_long | 1919.4000 | 3818.2000 |
| vocabulary | equal_length | A0 | A0_s1_long | 2001.2000 | 5054.0000 |
| vocabulary | equal_utterance | A0 | A0_s0_long | 2018.2000 | 3998.4000 |
| vocabulary | equal_utterance | A0 | A0_s1_long | 2102.2000 | 5321.6000 |

## direct_test

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 4.128 | 30 | 5656 |
| equal_length | 4.910 | 30 | 5656 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | B_s11 | B | 0.078 | 0.965 | 0.381 | levels off | low or falling | seen | seen | 0.568 | 0.549 | 0.544 | -0.025 |
| equal_utterance | B_s12 | B | 0.231 | 0.982 | 0.448 | still moving | low or falling | not seen | seen | 0.571 | 0.557 | 0.547 | -0.023 |
| equal_utterance | B_s13 | B | -0.021 | 1.033 | 0.429 | levels off | low or falling | seen | not seen | 0.562 | 0.547 | 0.547 | -0.016 |
| equal_utterance | B_s14 | B | 0.144 | 0.644 | 0.298 | unclear | low or falling | can't tell | not seen | 0.583 | 0.547 | 0.531 | -0.052 |
| equal_utterance | B_s15 | B | 0.139 | 1.023 | 0.430 | unclear | low or falling | can't tell | not seen | 0.563 | 0.537 | 0.532 | -0.031 |
| equal_utterance | B_s16 | B | 0.038 | 0.921 | 0.337 | levels off | low or falling | seen | can't tell | 0.563 | 0.553 | 0.550 | -0.012 |
| equal_utterance | P_s11 | P | 0.213 | 1.001 | 0.457 | still moving | low or falling | not seen | seen | 0.559 | 0.555 | 0.540 | -0.019 |
| equal_utterance | P_s12 | P | 0.319 | 1.237 | 0.587 | still moving | unclear | not seen | not seen | 0.573 | 0.505 | 0.497 | -0.076 |
| equal_utterance | P_s13 | P | 0.569 | 1.167 | 0.514 | still moving | unclear | not seen | not seen | 0.554 | 0.545 | 0.541 | -0.012 |
| equal_utterance | P_s14 | P | 0.107 | 0.804 | 0.469 | unclear | low or falling | can't tell | not seen | 0.568 | 0.548 | 0.549 | -0.018 |
| equal_utterance | P_s15 | P | 0.019 | 0.987 | 0.506 | levels off | unclear | can't tell | can't tell | 0.573 | 0.529 | 0.552 | -0.021 |
| equal_utterance | P_s16 | P | -0.112 | 1.012 | 0.419 | levels off | low or falling | seen | not seen | 0.570 | 0.554 | 0.545 | -0.026 |
| equal_utterance | R_s11 | R | 0.441 | 0.875 | 0.695 | still moving | unclear | not seen | not seen | 0.599 | 0.583 | 0.561 | -0.038 |
| equal_utterance | R_s12 | R | 0.206 | 0.821 | 0.706 | still moving | unclear | not seen | not seen | 0.607 | 0.582 | 0.572 | -0.036 |
| equal_utterance | R_s13 | R | 0.475 | 0.934 | 0.729 | still moving | fine | not seen | not seen | 0.588 | 0.565 | 0.551 | -0.037 |
| equal_utterance | R_s14 | R | 0.630 | 0.937 | 0.602 | still moving | fine | not seen | can't tell | 0.604 | 0.583 | 0.576 | -0.028 |
| equal_utterance | R_s15 | R | 0.494 | 0.914 | 0.711 | still moving | fine | not seen | not seen | 0.575 | 0.570 | 0.559 | -0.015 |
| equal_utterance | R_s16 | R | 0.319 | 0.975 | 0.806 | still moving | fine | not seen | not seen | 0.586 | 0.571 | 0.565 | -0.021 |
| equal_utterance | D2_s11 | D2 | 0.376 | 0.826 | 0.683 | still moving | unclear | not seen | not seen | 0.598 | 0.583 | 0.560 | -0.038 |
| equal_utterance | D2_s12 | D2 | 0.223 | 0.814 | 0.760 | still moving | unclear | not seen | not seen | 0.598 | 0.569 | 0.554 | -0.044 |
| equal_utterance | D2_s13 | D2 | 0.414 | 0.837 | 0.552 | still moving | unclear | not seen | seen | 0.595 | 0.570 | 0.575 | -0.019 |
| equal_utterance | D2_s14 | D2 | 0.587 | 1.034 | 0.755 | still moving | fine | not seen | not seen | 0.590 | 0.594 | 0.584 | -0.007 |
| equal_utterance | D2_s15 | D2 | 0.554 | 1.000 | 0.774 | still moving | fine | not seen | not seen | 0.581 | 0.573 | 0.564 | -0.017 |
| equal_utterance | D2_s16 | D2 | 0.249 | 0.752 | 0.647 | still moving | low or falling | not seen | not seen | 0.586 | 0.560 | 0.554 | -0.032 |
| equal_length | B_s11 | B | 0.144 | 0.843 | 0.420 | unclear | low or falling | can't tell | can't tell | 0.563 | 0.547 | 0.533 | -0.029 |
| equal_length | B_s12 | B | 0.164 | 0.982 | 0.568 | unclear | unclear | can't tell | can't tell | 0.564 | 0.551 | 0.547 | -0.017 |
| equal_length | B_s13 | B | -0.100 | 0.969 | 0.520 | levels off | unclear | can't tell | not seen | 0.556 | 0.550 | 0.542 | -0.014 |
| equal_length | B_s14 | B | 0.028 | 0.622 | 0.347 | levels off | low or falling | seen | not seen | 0.578 | 0.538 | 0.517 | -0.061 |
| equal_length | B_s15 | B | 0.212 | 0.974 | 0.538 | still moving | unclear | not seen | not seen | 0.566 | 0.537 | 0.535 | -0.032 |
| equal_length | B_s16 | B | -0.123 | 0.933 | 0.450 | levels off | low or falling | seen | can't tell | 0.560 | 0.554 | 0.547 | -0.013 |
| equal_length | P_s11 | P | 0.159 | 0.937 | 0.505 | unclear | unclear | can't tell | seen | 0.555 | 0.553 | 0.534 | -0.020 |
| equal_length | P_s12 | P | 0.465 | 1.024 | 0.570 | still moving | unclear | not seen | not seen | 0.570 | 0.506 | 0.499 | -0.071 |
| equal_length | P_s13 | P | 0.503 | 1.092 | 0.582 | still moving | unclear | not seen | not seen | 0.556 | 0.552 | 0.544 | -0.012 |
| equal_length | P_s14 | P | 0.138 | 0.907 | 0.556 | unclear | unclear | can't tell | not seen | 0.558 | 0.539 | 0.546 | -0.012 |
| equal_length | P_s15 | P | 0.003 | 1.013 | 0.579 | levels off | unclear | can't tell | seen | 0.563 | 0.528 | 0.552 | -0.011 |
| equal_length | P_s16 | P | -0.127 | 0.951 | 0.482 | levels off | low or falling | seen | not seen | 0.568 | 0.550 | 0.541 | -0.028 |
| equal_length | R_s11 | R | 0.476 | 1.016 | 0.696 | still moving | fine | not seen | not seen | 0.601 | 0.575 | 0.557 | -0.043 |
| equal_length | R_s12 | R | 0.154 | 0.893 | 0.701 | unclear | unclear | can't tell | not seen | 0.610 | 0.579 | 0.574 | -0.036 |
| equal_length | R_s13 | R | 0.401 | 1.093 | 0.736 | still moving | fine | not seen | not seen | 0.588 | 0.569 | 0.549 | -0.038 |
| equal_length | R_s14 | R | 0.509 | 0.894 | 0.615 | still moving | unclear | not seen | not seen | 0.609 | 0.588 | 0.581 | -0.028 |
| equal_length | R_s15 | R | 0.432 | 0.978 | 0.697 | still moving | fine | not seen | not seen | 0.576 | 0.569 | 0.560 | -0.016 |
| equal_length | R_s16 | R | 0.256 | 1.021 | 0.787 | still moving | fine | not seen | not seen | 0.585 | 0.569 | 0.565 | -0.020 |
| equal_length | D2_s11 | D2 | 0.361 | 0.918 | 0.657 | still moving | fine | not seen | not seen | 0.597 | 0.584 | 0.561 | -0.037 |
| equal_length | D2_s12 | D2 | 0.220 | 0.900 | 0.784 | still moving | fine | not seen | not seen | 0.595 | 0.567 | 0.553 | -0.043 |
| equal_length | D2_s13 | D2 | 0.464 | 0.745 | 0.540 | still moving | low or falling | not seen | seen | 0.594 | 0.576 | 0.576 | -0.017 |
| equal_length | D2_s14 | D2 | 0.652 | 1.162 | 0.750 | still moving | fine | not seen | not seen | 0.591 | 0.592 | 0.583 | -0.008 |
| equal_length | D2_s15 | D2 | 0.545 | 0.989 | 0.756 | still moving | fine | not seen | not seen | 0.585 | 0.577 | 0.569 | -0.015 |
| equal_length | D2_s16 | D2 | 0.210 | 0.848 | 0.686 | still moving | unclear | not seen | not seen | 0.582 | 0.558 | 0.552 | -0.030 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | B | all pairs | 0.0473 | 0.0594 |
| cross_run | equal_length | D2 | all pairs | 0.0776 | 0.1074 |
| cross_run | equal_length | P | all pairs | 0.0632 | 0.0673 |
| cross_run | equal_length | R | all pairs | 0.0565 | 0.0606 |
| cross_run | equal_utterance | B | all pairs | 0.0374 | 0.0473 |
| cross_run | equal_utterance | D2 | all pairs | 0.0703 | 0.0998 |
| cross_run | equal_utterance | P | all pairs | 0.0478 | 0.0590 |
| cross_run | equal_utterance | R | all pairs | 0.0524 | 0.0531 |
| nearest_fixed_pool | equal_length | B | B_s11 | 0.1471 | 0.1330 |
| nearest_fixed_pool | equal_length | B | B_s12 | 0.1588 | 0.1590 |
| nearest_fixed_pool | equal_length | B | B_s13 | 0.1493 | 0.1446 |
| nearest_fixed_pool | equal_length | B | B_s14 | 0.1533 | 0.1180 |
| nearest_fixed_pool | equal_length | B | B_s15 | 0.1499 | 0.1490 |
| nearest_fixed_pool | equal_length | B | B_s16 | 0.1424 | 0.1328 |
| nearest_fixed_pool | equal_length | D2 | D2_s11 | 0.1643 | 0.1776 |
| nearest_fixed_pool | equal_length | D2 | D2_s12 | 0.2031 | 0.2030 |
| nearest_fixed_pool | equal_length | D2 | D2_s13 | 0.1736 | 0.1494 |
| nearest_fixed_pool | equal_length | D2 | D2_s14 | 0.1509 | 0.1797 |
| nearest_fixed_pool | equal_length | D2 | D2_s15 | 0.1852 | 0.2060 |
| nearest_fixed_pool | equal_length | D2 | D2_s16 | 0.1933 | 0.1871 |
| nearest_fixed_pool | equal_length | P | P_s11 | 0.1521 | 0.1524 |
| nearest_fixed_pool | equal_length | P | P_s12 | 0.1647 | 0.1614 |
| nearest_fixed_pool | equal_length | P | P_s13 | 0.1500 | 0.1716 |
| nearest_fixed_pool | equal_length | P | P_s14 | 0.1664 | 0.1721 |
| nearest_fixed_pool | equal_length | P | P_s15 | 0.1629 | 0.1586 |
| nearest_fixed_pool | equal_length | P | P_s16 | 0.1567 | 0.1564 |
| nearest_fixed_pool | equal_length | R | R_s11 | 0.1587 | 0.1883 |
| nearest_fixed_pool | equal_length | R | R_s12 | 0.1890 | 0.1902 |
| nearest_fixed_pool | equal_length | R | R_s13 | 0.1630 | 0.1970 |
| nearest_fixed_pool | equal_length | R | R_s14 | 0.1648 | 0.1672 |
| nearest_fixed_pool | equal_length | R | R_s15 | 0.1713 | 0.1971 |
| nearest_fixed_pool | equal_length | R | R_s16 | 0.1908 | 0.2042 |
| nearest_fixed_pool | equal_utterance | B | B_s11 | 0.1033 | 0.0982 |
| nearest_fixed_pool | equal_utterance | B | B_s12 | 0.1106 | 0.1117 |
| nearest_fixed_pool | equal_utterance | B | B_s13 | 0.0993 | 0.1044 |
| nearest_fixed_pool | equal_utterance | B | B_s14 | 0.1103 | 0.0852 |
| nearest_fixed_pool | equal_utterance | B | B_s15 | 0.1029 | 0.1037 |
| nearest_fixed_pool | equal_utterance | B | B_s16 | 0.0939 | 0.0881 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s11 | 0.1522 | 0.1555 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s12 | 0.1780 | 0.1685 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s13 | 0.1409 | 0.1268 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s14 | 0.1394 | 0.1549 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s15 | 0.1557 | 0.1774 |
| nearest_fixed_pool | equal_utterance | D2 | D2_s16 | 0.1668 | 0.1501 |
| nearest_fixed_pool | equal_utterance | P | P_s11 | 0.1094 | 0.1203 |
| nearest_fixed_pool | equal_utterance | P | P_s12 | 0.1218 | 0.1350 |
| nearest_fixed_pool | equal_utterance | P | P_s13 | 0.1080 | 0.1337 |
| nearest_fixed_pool | equal_utterance | P | P_s14 | 0.1309 | 0.1295 |
| nearest_fixed_pool | equal_utterance | P | P_s15 | 0.1302 | 0.1250 |
| nearest_fixed_pool | equal_utterance | P | P_s16 | 0.1158 | 0.1212 |
| nearest_fixed_pool | equal_utterance | R | R_s11 | 0.1473 | 0.1613 |
| nearest_fixed_pool | equal_utterance | R | R_s12 | 0.1692 | 0.1638 |
| nearest_fixed_pool | equal_utterance | R | R_s13 | 0.1532 | 0.1673 |
| nearest_fixed_pool | equal_utterance | R | R_s14 | 0.1341 | 0.1389 |
| nearest_fixed_pool | equal_utterance | R | R_s15 | 0.1531 | 0.1710 |
| nearest_fixed_pool | equal_utterance | R | R_s16 | 0.1698 | 0.1765 |
| nearest_raw | equal_length | B | B_s11 | 0.1361 | 0.1012 |
| nearest_raw | equal_length | B | B_s12 | 0.1443 | 0.1266 |
| nearest_raw | equal_length | B | B_s13 | 0.1378 | 0.1145 |
| nearest_raw | equal_length | B | B_s14 | 0.1403 | 0.0896 |
| nearest_raw | equal_length | B | B_s15 | 0.1371 | 0.1189 |
| nearest_raw | equal_length | B | B_s16 | 0.1304 | 0.1033 |
| nearest_raw | equal_length | D2 | D2_s11 | 0.1448 | 0.1301 |
| nearest_raw | equal_length | D2 | D2_s12 | 0.1814 | 0.1539 |
| nearest_raw | equal_length | D2 | D2_s13 | 0.1586 | 0.1108 |
| nearest_raw | equal_length | D2 | D2_s14 | 0.1292 | 0.1293 |
| nearest_raw | equal_length | D2 | D2_s15 | 0.1646 | 0.1500 |
| nearest_raw | equal_length | D2 | D2_s16 | 0.1677 | 0.1289 |
| nearest_raw | equal_length | P | P_s11 | 0.1399 | 0.1175 |
| nearest_raw | equal_length | P | P_s12 | 0.1530 | 0.1238 |
| nearest_raw | equal_length | P | P_s13 | 0.1365 | 0.1327 |
| nearest_raw | equal_length | P | P_s14 | 0.1539 | 0.1370 |
| nearest_raw | equal_length | P | P_s15 | 0.1481 | 0.1224 |
| nearest_raw | equal_length | P | P_s16 | 0.1441 | 0.1190 |
| nearest_raw | equal_length | R | R_s11 | 0.1371 | 0.1441 |
| nearest_raw | equal_length | R | R_s12 | 0.1688 | 0.1385 |
| nearest_raw | equal_length | R | R_s13 | 0.1439 | 0.1497 |
| nearest_raw | equal_length | R | R_s14 | 0.1489 | 0.1274 |
| nearest_raw | equal_length | R | R_s15 | 0.1492 | 0.1494 |
| nearest_raw | equal_length | R | R_s16 | 0.1679 | 0.1526 |
| nearest_raw | equal_utterance | B | B_s11 | 0.0944 | 0.0755 |
| nearest_raw | equal_utterance | B | B_s12 | 0.1005 | 0.0891 |
| nearest_raw | equal_utterance | B | B_s13 | 0.0903 | 0.0831 |
| nearest_raw | equal_utterance | B | B_s14 | 0.1014 | 0.0666 |
| nearest_raw | equal_utterance | B | B_s15 | 0.0942 | 0.0825 |
| nearest_raw | equal_utterance | B | B_s16 | 0.0863 | 0.0674 |
| nearest_raw | equal_utterance | D2 | D2_s11 | 0.1340 | 0.1128 |
| nearest_raw | equal_utterance | D2 | D2_s12 | 0.1570 | 0.1262 |
| nearest_raw | equal_utterance | D2 | D2_s13 | 0.1284 | 0.0909 |
| nearest_raw | equal_utterance | D2 | D2_s14 | 0.1186 | 0.1104 |
| nearest_raw | equal_utterance | D2 | D2_s15 | 0.1377 | 0.1263 |
| nearest_raw | equal_utterance | D2 | D2_s16 | 0.1432 | 0.1010 |
| nearest_raw | equal_utterance | P | P_s11 | 0.1003 | 0.0925 |
| nearest_raw | equal_utterance | P | P_s12 | 0.1116 | 0.1051 |
| nearest_raw | equal_utterance | P | P_s13 | 0.0962 | 0.1028 |
| nearest_raw | equal_utterance | P | P_s14 | 0.1196 | 0.1021 |
| nearest_raw | equal_utterance | P | P_s15 | 0.1180 | 0.0964 |
| nearest_raw | equal_utterance | P | P_s16 | 0.1061 | 0.0910 |
| nearest_raw | equal_utterance | R | R_s11 | 0.1259 | 0.1230 |
| nearest_raw | equal_utterance | R | R_s12 | 0.1500 | 0.1194 |
| nearest_raw | equal_utterance | R | R_s13 | 0.1348 | 0.1256 |
| nearest_raw | equal_utterance | R | R_s14 | 0.1213 | 0.1037 |
| nearest_raw | equal_utterance | R | R_s15 | 0.1334 | 0.1262 |
| nearest_raw | equal_utterance | R | R_s16 | 0.1484 | 0.1306 |
| new_words_per_message | equal_length | B | B_s11 | 8.4467 | 1.8933 |
| new_words_per_message | equal_length | B | B_s12 | 8.3800 | 2.4533 |
| new_words_per_message | equal_length | B | B_s13 | 7.6933 | 2.5667 |
| new_words_per_message | equal_length | B | B_s14 | 10.1133 | 1.1867 |
| new_words_per_message | equal_length | B | B_s15 | 7.4267 | 1.9000 |
| new_words_per_message | equal_length | B | B_s16 | 6.1600 | 1.7600 |
| new_words_per_message | equal_length | D2 | D2_s11 | 19.2467 | 5.4800 |
| new_words_per_message | equal_length | D2 | D2_s12 | 21.6467 | 6.2800 |
| new_words_per_message | equal_length | D2 | D2_s13 | 18.8067 | 5.0133 |
| new_words_per_message | equal_length | D2 | D2_s14 | 17.2200 | 5.6467 |
| new_words_per_message | equal_length | D2 | D2_s15 | 15.2667 | 6.7067 |
| new_words_per_message | equal_length | D2 | D2_s16 | 16.8200 | 5.8467 |
| new_words_per_message | equal_length | P | P_s11 | 7.1333 | 4.2200 |
| new_words_per_message | equal_length | P | P_s12 | 8.9133 | 3.4067 |
| new_words_per_message | equal_length | P | P_s13 | 8.0600 | 5.5600 |
| new_words_per_message | equal_length | P | P_s14 | 9.5533 | 4.5400 |
| new_words_per_message | equal_length | P | P_s15 | 8.7667 | 4.6400 |
| new_words_per_message | equal_length | P | P_s16 | 6.8067 | 4.2400 |
| new_words_per_message | equal_length | R | R_s11 | 19.8867 | 5.9200 |
| new_words_per_message | equal_length | R | R_s12 | 18.0933 | 5.9733 |
| new_words_per_message | equal_length | R | R_s13 | 18.6667 | 6.4600 |
| new_words_per_message | equal_length | R | R_s14 | 17.8600 | 6.2467 |
| new_words_per_message | equal_length | R | R_s15 | 16.1733 | 5.8333 |
| new_words_per_message | equal_length | R | R_s16 | 17.7933 | 6.8200 |
| new_words_per_message | equal_utterance | B | B_s11 | 10.7800 | 2.4067 |
| new_words_per_message | equal_utterance | B | B_s12 | 10.5333 | 2.8400 |
| new_words_per_message | equal_utterance | B | B_s13 | 9.0600 | 3.0467 |
| new_words_per_message | equal_utterance | B | B_s14 | 13.2733 | 2.1267 |
| new_words_per_message | equal_utterance | B | B_s15 | 8.8533 | 2.5933 |
| new_words_per_message | equal_utterance | B | B_s16 | 7.8267 | 2.0533 |
| new_words_per_message | equal_utterance | D2 | D2_s11 | 22.0600 | 6.7600 |
| new_words_per_message | equal_utterance | D2 | D2_s12 | 26.7800 | 7.6667 |
| new_words_per_message | equal_utterance | D2 | D2_s13 | 22.3467 | 7.2867 |
| new_words_per_message | equal_utterance | D2 | D2_s14 | 19.0800 | 7.5400 |
| new_words_per_message | equal_utterance | D2 | D2_s15 | 19.9467 | 7.9133 |
| new_words_per_message | equal_utterance | D2 | D2_s16 | 22.1867 | 7.7933 |
| new_words_per_message | equal_utterance | P | P_s11 | 8.8000 | 5.3067 |
| new_words_per_message | equal_utterance | P | P_s12 | 11.2867 | 4.8200 |
| new_words_per_message | equal_utterance | P | P_s13 | 9.8800 | 7.2600 |
| new_words_per_message | equal_utterance | P | P_s14 | 12.6733 | 6.6533 |
| new_words_per_message | equal_utterance | P | P_s15 | 10.8800 | 6.3467 |
| new_words_per_message | equal_utterance | P | P_s16 | 8.3533 | 5.6133 |
| new_words_per_message | equal_utterance | R | R_s11 | 24.9667 | 7.2533 |
| new_words_per_message | equal_utterance | R | R_s12 | 21.5067 | 7.5733 |
| new_words_per_message | equal_utterance | R | R_s13 | 21.9000 | 7.9000 |
| new_words_per_message | equal_utterance | R | R_s14 | 23.5133 | 8.8067 |
| new_words_per_message | equal_utterance | R | R_s15 | 19.1667 | 7.0200 |
| new_words_per_message | equal_utterance | R | R_s16 | 22.5533 | 8.5667 |
| repeated_4grams | equal_length | B | B_s11 | 0.0714 | 0.3591 |
| repeated_4grams | equal_length | B | B_s12 | 0.0522 | 0.2104 |
| repeated_4grams | equal_length | B | B_s13 | 0.0968 | 0.3478 |
| repeated_4grams | equal_length | B | B_s14 | 0.0471 | 0.4325 |
| repeated_4grams | equal_length | B | B_s15 | 0.0668 | 0.2957 |
| repeated_4grams | equal_length | B | B_s16 | 0.0601 | 0.2530 |
| repeated_4grams | equal_length | D2 | D2_s11 | 0.0200 | 0.0283 |
| repeated_4grams | equal_length | D2 | D2_s12 | 0.0095 | 0.0101 |
| repeated_4grams | equal_length | D2 | D2_s13 | 0.0322 | 0.1800 |
| repeated_4grams | equal_length | D2 | D2_s14 | 0.0251 | 0.0429 |
| repeated_4grams | equal_length | D2 | D2_s15 | 0.0239 | 0.0195 |
| repeated_4grams | equal_length | D2 | D2_s16 | 0.0229 | 0.0500 |
| repeated_4grams | equal_length | P | P_s11 | 0.0926 | 0.2952 |
| repeated_4grams | equal_length | P | P_s12 | 0.0388 | 0.3305 |
| repeated_4grams | equal_length | P | P_s13 | 0.0738 | 0.3115 |
| repeated_4grams | equal_length | P | P_s14 | 0.0273 | 0.2715 |
| repeated_4grams | equal_length | P | P_s15 | 0.0700 | 0.2343 |
| repeated_4grams | equal_length | P | P_s16 | 0.0649 | 0.2269 |
| repeated_4grams | equal_length | R | R_s11 | 0.0407 | 0.0127 |
| repeated_4grams | equal_length | R | R_s12 | 0.0137 | 0.0175 |
| repeated_4grams | equal_length | R | R_s13 | 0.0185 | 0.0201 |
| repeated_4grams | equal_length | R | R_s14 | 0.0206 | 0.0567 |
| repeated_4grams | equal_length | R | R_s15 | 0.0126 | 0.0188 |
| repeated_4grams | equal_length | R | R_s16 | 0.0149 | 0.0114 |
| repeated_4grams | equal_utterance | B | B_s11 | 0.1067 | 0.4036 |
| repeated_4grams | equal_utterance | B | B_s12 | 0.0882 | 0.3000 |
| repeated_4grams | equal_utterance | B | B_s13 | 0.1601 | 0.4494 |
| repeated_4grams | equal_utterance | B | B_s14 | 0.0602 | 0.4434 |
| repeated_4grams | equal_utterance | B | B_s15 | 0.1168 | 0.4101 |
| repeated_4grams | equal_utterance | B | B_s16 | 0.1069 | 0.3631 |
| repeated_4grams | equal_utterance | D2 | D2_s11 | 0.0187 | 0.0260 |
| repeated_4grams | equal_utterance | D2 | D2_s12 | 0.0090 | 0.0133 |
| repeated_4grams | equal_utterance | D2 | D2_s13 | 0.0290 | 0.1452 |
| repeated_4grams | equal_utterance | D2 | D2_s14 | 0.0231 | 0.0451 |
| repeated_4grams | equal_utterance | D2 | D2_s15 | 0.0260 | 0.0178 |
| repeated_4grams | equal_utterance | D2 | D2_s16 | 0.0215 | 0.0366 |
| repeated_4grams | equal_utterance | P | P_s11 | 0.1510 | 0.3772 |
| repeated_4grams | equal_utterance | P | P_s12 | 0.0678 | 0.3599 |
| repeated_4grams | equal_utterance | P | P_s13 | 0.1039 | 0.3731 |
| repeated_4grams | equal_utterance | P | P_s14 | 0.0335 | 0.3244 |
| repeated_4grams | equal_utterance | P | P_s15 | 0.1111 | 0.2848 |
| repeated_4grams | equal_utterance | P | P_s16 | 0.1048 | 0.2834 |
| repeated_4grams | equal_utterance | R | R_s11 | 0.0382 | 0.0171 |
| repeated_4grams | equal_utterance | R | R_s12 | 0.0163 | 0.0155 |
| repeated_4grams | equal_utterance | R | R_s13 | 0.0178 | 0.0177 |
| repeated_4grams | equal_utterance | R | R_s14 | 0.0187 | 0.0450 |
| repeated_4grams | equal_utterance | R | R_s15 | 0.0140 | 0.0189 |
| repeated_4grams | equal_utterance | R | R_s16 | 0.0150 | 0.0128 |
| taken_up | equal_length | B | B_s11 | 0.2024 | 0.0948 |
| taken_up | equal_length | B | B_s12 | 0.1770 | 0.0828 |
| taken_up | equal_length | B | B_s13 | 0.1653 | 0.0796 |
| taken_up | equal_length | B | B_s14 | 0.1666 | 0.0943 |
| taken_up | equal_length | B | B_s15 | 0.2064 | 0.0924 |
| taken_up | equal_length | B | B_s16 | 0.1953 | 0.0708 |
| taken_up | equal_length | D2 | D2_s11 | 0.1411 | 0.0741 |
| taken_up | equal_length | D2 | D2_s12 | 0.1601 | 0.0569 |
| taken_up | equal_length | D2 | D2_s13 | 0.1485 | 0.0649 |
| taken_up | equal_length | D2 | D2_s14 | 0.1455 | 0.0589 |
| taken_up | equal_length | D2 | D2_s15 | 0.1450 | 0.0776 |
| taken_up | equal_length | D2 | D2_s16 | 0.1595 | 0.0645 |
| taken_up | equal_length | P | P_s11 | 0.2122 | 0.0921 |
| taken_up | equal_length | P | P_s12 | 0.1825 | 0.0541 |
| taken_up | equal_length | P | P_s13 | 0.2131 | 0.0970 |
| taken_up | equal_length | P | P_s14 | 0.1772 | 0.0845 |
| taken_up | equal_length | P | P_s15 | 0.2445 | 0.0914 |
| taken_up | equal_length | P | P_s16 | 0.2606 | 0.1301 |
| taken_up | equal_length | R | R_s11 | 0.1417 | 0.0924 |
| taken_up | equal_length | R | R_s12 | 0.1722 | 0.0752 |
| taken_up | equal_length | R | R_s13 | 0.1586 | 0.0813 |
| taken_up | equal_length | R | R_s14 | 0.1672 | 0.0879 |
| taken_up | equal_length | R | R_s15 | 0.1537 | 0.1072 |
| taken_up | equal_length | R | R_s16 | 0.1657 | 0.0854 |
| taken_up | equal_utterance | B | B_s11 | 0.2066 | 0.1157 |
| taken_up | equal_utterance | B | B_s12 | 0.1881 | 0.0912 |
| taken_up | equal_utterance | B | B_s13 | 0.1937 | 0.1100 |
| taken_up | equal_utterance | B | B_s14 | 0.1643 | 0.1213 |
| taken_up | equal_utterance | B | B_s15 | 0.2164 | 0.1260 |
| taken_up | equal_utterance | B | B_s16 | 0.2036 | 0.0829 |
| taken_up | equal_utterance | D2 | D2_s11 | 0.1488 | 0.0687 |
| taken_up | equal_utterance | D2 | D2_s12 | 0.1594 | 0.0530 |
| taken_up | equal_utterance | D2 | D2_s13 | 0.1600 | 0.0649 |
| taken_up | equal_utterance | D2 | D2_s14 | 0.1433 | 0.0675 |
| taken_up | equal_utterance | D2 | D2_s15 | 0.1623 | 0.0627 |
| taken_up | equal_utterance | D2 | D2_s16 | 0.1762 | 0.0662 |
| taken_up | equal_utterance | P | P_s11 | 0.2210 | 0.1067 |
| taken_up | equal_utterance | P | P_s12 | 0.2049 | 0.0926 |
| taken_up | equal_utterance | P | P_s13 | 0.2295 | 0.1203 |
| taken_up | equal_utterance | P | P_s14 | 0.1718 | 0.0971 |
| taken_up | equal_utterance | P | P_s15 | 0.2901 | 0.1077 |
| taken_up | equal_utterance | P | P_s16 | 0.2997 | 0.1421 |
| taken_up | equal_utterance | R | R_s11 | 0.1499 | 0.0901 |
| taken_up | equal_utterance | R | R_s12 | 0.1837 | 0.0836 |
| taken_up | equal_utterance | R | R_s13 | 0.1710 | 0.0801 |
| taken_up | equal_utterance | R | R_s14 | 0.1794 | 0.0737 |
| taken_up | equal_utterance | R | R_s15 | 0.1595 | 0.1064 |
| taken_up | equal_utterance | R | R_s16 | 0.1721 | 0.0738 |
| to_first | equal_length | B | B_s11 | 0.0509 | 0.1037 |
| to_first | equal_length | B | B_s12 | 0.0521 | 0.0804 |
| to_first | equal_length | B | B_s13 | 0.0531 | 0.0788 |
| to_first | equal_length | B | B_s14 | 0.0394 | 0.1261 |
| to_first | equal_length | B | B_s15 | 0.0502 | 0.0939 |
| to_first | equal_length | B | B_s16 | 0.0580 | 0.0762 |
| to_first | equal_length | D2 | D2_s11 | 0.0353 | 0.1278 |
| to_first | equal_length | D2 | D2_s12 | 0.0500 | 0.1184 |
| to_first | equal_length | D2 | D2_s13 | 0.0275 | 0.0602 |
| to_first | equal_length | D2 | D2_s14 | 0.0238 | 0.0996 |
| to_first | equal_length | D2 | D2_s15 | 0.0485 | 0.1849 |
| to_first | equal_length | D2 | D2_s16 | 0.0831 | 0.1865 |
| to_first | equal_length | P | P_s11 | 0.0661 | 0.1053 |
| to_first | equal_length | P | P_s12 | 0.0517 | 0.1657 |
| to_first | equal_length | P | P_s13 | 0.0547 | 0.1272 |
| to_first | equal_length | P | P_s14 | 0.0588 | 0.1547 |
| to_first | equal_length | P | P_s15 | 0.0715 | 0.1091 |
| to_first | equal_length | P | P_s16 | 0.0705 | 0.1006 |
| to_first | equal_length | R | R_s11 | 0.0440 | 0.1357 |
| to_first | equal_length | R | R_s12 | 0.0412 | 0.1143 |
| to_first | equal_length | R | R_s13 | 0.0504 | 0.1740 |
| to_first | equal_length | R | R_s14 | 0.0351 | 0.0903 |
| to_first | equal_length | R | R_s15 | 0.0562 | 0.1610 |
| to_first | equal_length | R | R_s16 | 0.0647 | 0.1469 |
| to_first | equal_utterance | B | B_s11 | 0.0326 | 0.0695 |
| to_first | equal_utterance | B | B_s12 | 0.0347 | 0.0663 |
| to_first | equal_utterance | B | B_s13 | 0.0385 | 0.0729 |
| to_first | equal_utterance | B | B_s14 | 0.0266 | 0.1031 |
| to_first | equal_utterance | B | B_s15 | 0.0391 | 0.0796 |
| to_first | equal_utterance | B | B_s16 | 0.0468 | 0.0760 |
| to_first | equal_utterance | D2 | D2_s11 | 0.0320 | 0.1256 |
| to_first | equal_utterance | D2 | D2_s12 | 0.0497 | 0.1193 |
| to_first | equal_utterance | D2 | D2_s13 | 0.0235 | 0.0574 |
| to_first | equal_utterance | D2 | D2_s14 | 0.0223 | 0.0965 |
| to_first | equal_utterance | D2 | D2_s15 | 0.0431 | 0.1821 |
| to_first | equal_utterance | D2 | D2_s16 | 0.0703 | 0.1744 |
| to_first | equal_utterance | P | P_s11 | 0.0528 | 0.1048 |
| to_first | equal_utterance | P | P_s12 | 0.0459 | 0.1501 |
| to_first | equal_utterance | P | P_s13 | 0.0393 | 0.1229 |
| to_first | equal_utterance | P | P_s14 | 0.0456 | 0.1360 |
| to_first | equal_utterance | P | P_s15 | 0.0565 | 0.0981 |
| to_first | equal_utterance | P | P_s16 | 0.0627 | 0.0982 |
| to_first | equal_utterance | R | R_s11 | 0.0412 | 0.1281 |
| to_first | equal_utterance | R | R_s12 | 0.0395 | 0.1136 |
| to_first | equal_utterance | R | R_s13 | 0.0485 | 0.1696 |
| to_first | equal_utterance | R | R_s14 | 0.0286 | 0.0922 |
| to_first | equal_utterance | R | R_s15 | 0.0514 | 0.1603 |
| to_first | equal_utterance | R | R_s16 | 0.0604 | 0.1450 |
| to_previous | equal_length | B | B_s11 | 0.0194 | 0.0146 |
| to_previous | equal_length | B | B_s12 | 0.0229 | 0.0186 |
| to_previous | equal_length | B | B_s13 | 0.0191 | 0.0192 |
| to_previous | equal_length | B | B_s14 | 0.0195 | 0.0154 |
| to_previous | equal_length | B | B_s15 | 0.0174 | 0.0210 |
| to_previous | equal_length | B | B_s16 | 0.0200 | 0.0141 |
| to_previous | equal_length | D2 | D2_s11 | 0.0176 | 0.0155 |
| to_previous | equal_length | D2 | D2_s12 | 0.0262 | 0.0184 |
| to_previous | equal_length | D2 | D2_s13 | 0.0202 | 0.0181 |
| to_previous | equal_length | D2 | D2_s14 | 0.0181 | 0.0284 |
| to_previous | equal_length | D2 | D2_s15 | 0.0257 | 0.0189 |
| to_previous | equal_length | D2 | D2_s16 | 0.0371 | 0.0148 |
| to_previous | equal_length | P | P_s11 | 0.0251 | 0.0207 |
| to_previous | equal_length | P | P_s12 | 0.0228 | 0.0240 |
| to_previous | equal_length | P | P_s13 | 0.0278 | 0.0193 |
| to_previous | equal_length | P | P_s14 | 0.0266 | 0.0210 |
| to_previous | equal_length | P | P_s15 | 0.0369 | 0.0285 |
| to_previous | equal_length | P | P_s16 | 0.0255 | 0.0234 |
| to_previous | equal_length | R | R_s11 | 0.0231 | 0.0168 |
| to_previous | equal_length | R | R_s12 | 0.0190 | 0.0206 |
| to_previous | equal_length | R | R_s13 | 0.0211 | 0.0182 |
| to_previous | equal_length | R | R_s14 | 0.0243 | 0.0175 |
| to_previous | equal_length | R | R_s15 | 0.0205 | 0.0166 |
| to_previous | equal_length | R | R_s16 | 0.0294 | 0.0190 |
| to_previous | equal_utterance | B | B_s11 | 0.0130 | 0.0092 |
| to_previous | equal_utterance | B | B_s12 | 0.0127 | 0.0095 |
| to_previous | equal_utterance | B | B_s13 | 0.0136 | 0.0107 |
| to_previous | equal_utterance | B | B_s14 | 0.0128 | 0.0118 |
| to_previous | equal_utterance | B | B_s15 | 0.0106 | 0.0111 |
| to_previous | equal_utterance | B | B_s16 | 0.0131 | 0.0079 |
| to_previous | equal_utterance | D2 | D2_s11 | 0.0157 | 0.0145 |
| to_previous | equal_utterance | D2 | D2_s12 | 0.0216 | 0.0135 |
| to_previous | equal_utterance | D2 | D2_s13 | 0.0162 | 0.0135 |
| to_previous | equal_utterance | D2 | D2_s14 | 0.0164 | 0.0214 |
| to_previous | equal_utterance | D2 | D2_s15 | 0.0183 | 0.0150 |
| to_previous | equal_utterance | D2 | D2_s16 | 0.0300 | 0.0110 |
| to_previous | equal_utterance | P | P_s11 | 0.0161 | 0.0135 |
| to_previous | equal_utterance | P | P_s12 | 0.0188 | 0.0158 |
| to_previous | equal_utterance | P | P_s13 | 0.0195 | 0.0127 |
| to_previous | equal_utterance | P | P_s14 | 0.0168 | 0.0143 |
| to_previous | equal_utterance | P | P_s15 | 0.0243 | 0.0228 |
| to_previous | equal_utterance | P | P_s16 | 0.0179 | 0.0161 |
| to_previous | equal_utterance | R | R_s11 | 0.0209 | 0.0147 |
| to_previous | equal_utterance | R | R_s12 | 0.0175 | 0.0177 |
| to_previous | equal_utterance | R | R_s13 | 0.0195 | 0.0146 |
| to_previous | equal_utterance | R | R_s14 | 0.0165 | 0.0155 |
| to_previous | equal_utterance | R | R_s15 | 0.0173 | 0.0139 |
| to_previous | equal_utterance | R | R_s16 | 0.0250 | 0.0161 |
| vendi | equal_length | B | B_s11 | 2.9443 | 2.6406 |
| vendi | equal_length | B | B_s12 | 3.2250 | 3.2198 |
| vendi | equal_length | B | B_s13 | 2.9886 | 3.0344 |
| vendi | equal_length | B | B_s14 | 3.1527 | 2.3581 |
| vendi | equal_length | B | B_s15 | 3.0104 | 3.1026 |
| vendi | equal_length | B | B_s16 | 2.9467 | 2.7585 |
| vendi | equal_length | D2 | D2_s11 | 3.8589 | 3.5681 |
| vendi | equal_length | D2 | D2_s12 | 4.6027 | 4.0655 |
| vendi | equal_length | D2 | D2_s13 | 3.7752 | 3.1124 |
| vendi | equal_length | D2 | D2_s14 | 3.5576 | 3.9329 |
| vendi | equal_length | D2 | D2_s15 | 4.2558 | 3.9550 |
| vendi | equal_length | D2 | D2_s16 | 4.3723 | 3.6835 |
| vendi | equal_length | P | P_s11 | 2.8486 | 2.9735 |
| vendi | equal_length | P | P_s12 | 3.1981 | 3.2300 |
| vendi | equal_length | P | P_s13 | 3.0037 | 3.2763 |
| vendi | equal_length | P | P_s14 | 3.2643 | 3.1761 |
| vendi | equal_length | P | P_s15 | 3.1195 | 3.2635 |
| vendi | equal_length | P | P_s16 | 3.0783 | 2.8842 |
| vendi | equal_length | R | R_s11 | 3.8701 | 3.7233 |
| vendi | equal_length | R | R_s12 | 4.1501 | 3.7402 |
| vendi | equal_length | R | R_s13 | 3.8012 | 3.8782 |
| vendi | equal_length | R | R_s14 | 3.5970 | 3.4047 |
| vendi | equal_length | R | R_s15 | 3.8879 | 3.7244 |
| vendi | equal_length | R | R_s16 | 4.2783 | 4.0760 |
| vendi | equal_utterance | B | B_s11 | 2.2677 | 2.1923 |
| vendi | equal_utterance | B | B_s12 | 2.4303 | 2.4005 |
| vendi | equal_utterance | B | B_s13 | 2.2312 | 2.3432 |
| vendi | equal_utterance | B | B_s14 | 2.3868 | 1.9332 |
| vendi | equal_utterance | B | B_s15 | 2.2441 | 2.3457 |
| vendi | equal_utterance | B | B_s16 | 2.1744 | 2.0547 |
| vendi | equal_utterance | D2 | D2_s11 | 3.5655 | 3.1376 |
| vendi | equal_utterance | D2 | D2_s12 | 4.0084 | 3.3763 |
| vendi | equal_utterance | D2 | D2_s13 | 3.1337 | 2.7271 |
| vendi | equal_utterance | D2 | D2_s14 | 3.3293 | 3.3615 |
| vendi | equal_utterance | D2 | D2_s15 | 3.6490 | 3.4212 |
| vendi | equal_utterance | D2 | D2_s16 | 3.7598 | 3.0228 |
| vendi | equal_utterance | P | P_s11 | 2.2291 | 2.4279 |
| vendi | equal_utterance | P | P_s12 | 2.4748 | 2.8364 |
| vendi | equal_utterance | P | P_s13 | 2.3647 | 2.6085 |
| vendi | equal_utterance | P | P_s14 | 2.6632 | 2.4672 |
| vendi | equal_utterance | P | P_s15 | 2.5581 | 2.5841 |
| vendi | equal_utterance | P | P_s16 | 2.3872 | 2.3095 |
| vendi | equal_utterance | R | R_s11 | 3.5709 | 3.1747 |
| vendi | equal_utterance | R | R_s12 | 3.7298 | 3.2082 |
| vendi | equal_utterance | R | R_s13 | 3.5189 | 3.2788 |
| vendi | equal_utterance | R | R_s14 | 2.9391 | 2.8839 |
| vendi | equal_utterance | R | R_s15 | 3.5258 | 3.2243 |
| vendi | equal_utterance | R | R_s16 | 3.7763 | 3.5219 |
| vocabulary | equal_length | B | B_s11 | 2091.4000 | 3268.4000 |
| vocabulary | equal_length | B | B_s12 | 2118.8000 | 3671.6000 |
| vocabulary | equal_length | B | B_s13 | 2017.2000 | 3456.0000 |
| vocabulary | equal_length | B | B_s14 | 2380.4000 | 3619.0000 |
| vocabulary | equal_length | B | B_s15 | 2133.4000 | 3277.6000 |
| vocabulary | equal_length | B | B_s16 | 1836.2000 | 2956.2000 |
| vocabulary | equal_length | D2 | D2_s11 | 3361.4000 | 7503.4000 |
| vocabulary | equal_length | D2 | D2_s12 | 3581.6000 | 7928.0000 |
| vocabulary | equal_length | D2 | D2_s13 | 3329.0000 | 6649.8000 |
| vocabulary | equal_length | D2 | D2_s14 | 3156.6000 | 6894.4000 |
| vocabulary | equal_length | D2 | D2_s15 | 2701.4000 | 6857.6000 |
| vocabulary | equal_length | D2 | D2_s16 | 2713.4000 | 6586.6000 |
| vocabulary | equal_length | P | P_s11 | 1967.6000 | 4000.4000 |
| vocabulary | equal_length | P | P_s12 | 2245.8000 | 4237.0000 |
| vocabulary | equal_length | P | P_s13 | 1951.6000 | 3889.0000 |
| vocabulary | equal_length | P | P_s14 | 2372.4000 | 3958.4000 |
| vocabulary | equal_length | P | P_s15 | 1927.8000 | 4512.0000 |
| vocabulary | equal_length | P | P_s16 | 1787.0000 | 4374.4000 |
| vocabulary | equal_length | R | R_s11 | 3283.0000 | 7336.0000 |
| vocabulary | equal_length | R | R_s12 | 3179.8000 | 6951.0000 |
| vocabulary | equal_length | R | R_s13 | 3165.6000 | 7408.6000 |
| vocabulary | equal_length | R | R_s14 | 3434.2000 | 7379.4000 |
| vocabulary | equal_length | R | R_s15 | 2923.2000 | 6681.8000 |
| vocabulary | equal_length | R | R_s16 | 3051.6000 | 7300.0000 |
| vocabulary | equal_utterance | B | B_s11 | 2805.4000 | 4267.6000 |
| vocabulary | equal_utterance | B | B_s12 | 2905.8000 | 4778.0000 |
| vocabulary | equal_utterance | B | B_s13 | 2656.0000 | 4359.6000 |
| vocabulary | equal_utterance | B | B_s14 | 3082.6000 | 4692.6000 |
| vocabulary | equal_utterance | B | B_s15 | 2782.8000 | 4153.4000 |
| vocabulary | equal_utterance | B | B_s16 | 2408.4000 | 3788.8000 |
| vocabulary | equal_utterance | D2 | D2_s11 | 3703.8000 | 8741.2000 |
| vocabulary | equal_utterance | D2 | D2_s12 | 4459.0000 | 9803.2000 |
| vocabulary | equal_utterance | D2 | D2_s13 | 4261.8000 | 8735.0000 |
| vocabulary | equal_utterance | D2 | D2_s14 | 3453.2000 | 8103.6000 |
| vocabulary | equal_utterance | D2 | D2_s15 | 3376.2000 | 8605.2000 |
| vocabulary | equal_utterance | D2 | D2_s16 | 3334.6000 | 8430.8000 |
| vocabulary | equal_utterance | P | P_s11 | 2581.4000 | 5149.6000 |
| vocabulary | equal_utterance | P | P_s12 | 2874.0000 | 5339.6000 |
| vocabulary | equal_utterance | P | P_s13 | 2481.6000 | 4952.6000 |
| vocabulary | equal_utterance | P | P_s14 | 3213.4000 | 5274.4000 |
| vocabulary | equal_utterance | P | P_s15 | 2462.2000 | 5744.0000 |
| vocabulary | equal_utterance | P | P_s16 | 2278.2000 | 5864.0000 |
| vocabulary | equal_utterance | R | R_s11 | 3759.8000 | 8889.0000 |
| vocabulary | equal_utterance | R | R_s12 | 3804.2000 | 8452.2000 |
| vocabulary | equal_utterance | R | R_s13 | 3476.6000 | 8657.2000 |
| vocabulary | equal_utterance | R | R_s14 | 4457.8000 | 9757.0000 |
| vocabulary | equal_utterance | R | R_s15 | 3439.0000 | 8066.0000 |
| vocabulary | equal_utterance | R | R_s16 | 3748.4000 | 9072.2000 |

### Contrasts for question B (98.75% intervals)

| view | contrast | label | late_rise_gap | late_rise_low | late_rise_high | low_gap | low_low | low_high |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | R-B | differs (less collapse) | 0.326 | 0.102 | 0.550 | 0.321 | 0.211 | 0.431 |
| equal_utterance | R-P | can't tell | 0.242 | -0.123 | 0.607 | 0.216 | 0.107 | 0.325 |
| equal_utterance | D2-B | differs (less collapse) | 0.299 | 0.071 | 0.528 | 0.308 | 0.175 | 0.441 |
| equal_utterance | D2-P | can't tell | 0.215 | -0.151 | 0.581 | 0.203 | 0.071 | 0.336 |
| equal_length | R-B | differs (less collapse) | 0.317 | 0.071 | 0.563 | 0.232 | 0.103 | 0.360 |
| equal_length | R-P | can't tell | 0.181 | -0.196 | 0.557 | 0.160 | 0.071 | 0.248 |
| equal_length | D2-B | differs (less collapse) | 0.355 | 0.069 | 0.640 | 0.222 | 0.070 | 0.374 |
| equal_length | D2-P | can't tell | 0.218 | -0.171 | 0.608 | 0.150 | 0.016 | 0.284 |

### Regression against the reference arm (95% intervals)

| view | measure/span | arm | ref | coef | low | high | p_holm | note |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | to_first/all | D2 | B | 0.0225 | -0.0042 | 0.0492 | 0.0953 | - |
| equal_utterance | to_first/all | P | B | 0.0270 | 0.0165 | 0.0376 | 0.0001 | - |
| equal_utterance | to_first/all | R | B | 0.0282 | 0.0117 | 0.0447 | 0.0036 | - |
| equal_utterance | to_first/last5 | D2 | B | 0.0480 | 0.0082 | 0.0877 | 0.0201 | - |
| equal_utterance | to_first/last5 | P | B | 0.0404 | 0.0199 | 0.0610 | 0.0010 | - |
| equal_utterance | to_first/last5 | R | B | 0.0569 | 0.0308 | 0.0830 | 0.0005 | - |
| equal_utterance | to_previous/all | D2 | B | 0.0064 | 0.0048 | 0.0081 | 0.0000 | - |
| equal_utterance | to_previous/all | P | B | 0.0060 | 0.0043 | 0.0077 | 0.0000 | - |
| equal_utterance | to_previous/all | R | B | 0.0059 | 0.0044 | 0.0074 | 0.0000 | - |
| equal_utterance | to_previous/last5 | D2 | B | 0.0048 | 0.0017 | 0.0079 | 0.0039 | - |
| equal_utterance | to_previous/last5 | P | B | 0.0059 | 0.0027 | 0.0090 | 0.0018 | - |
| equal_utterance | to_previous/last5 | R | B | 0.0054 | 0.0038 | 0.0070 | 0.0000 | - |
| equal_utterance | vendi/all | D2 | B | 1.0764 | 0.8479 | 1.3050 | 0.0000 | - |
| equal_utterance | vendi/all | P | B | 0.1893 | 0.1050 | 0.2737 | 0.0001 | - |
| equal_utterance | vendi/all | R | B | 1.0995 | 0.8784 | 1.3207 | 0.0000 | - |
| equal_utterance | vendi/last5 | D2 | B | 0.9628 | 0.6974 | 1.2282 | 0.0000 | - |
| equal_utterance | vendi/last5 | P | B | 0.3273 | 0.1160 | 0.5387 | 0.0039 | - |
| equal_utterance | vendi/last5 | R | B | 1.0037 | 0.7790 | 1.2284 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/all | D2 | B | 0.0552 | 0.0417 | 0.0687 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/all | P | B | 0.0199 | 0.0140 | 0.0257 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/all | R | B | 0.0594 | 0.0473 | 0.0715 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/last5 | D2 | B | 0.0570 | 0.0407 | 0.0733 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/last5 | P | B | 0.0289 | 0.0192 | 0.0387 | 0.0000 | - |
| equal_utterance | nearest_fixed_pool/last5 | R | B | 0.0646 | 0.0512 | 0.0781 | 0.0000 | - |
| equal_utterance | nearest_raw/all | D2 | B | 0.0367 | 0.0255 | 0.0479 | 0.0000 | - |
| equal_utterance | nearest_raw/all | P | B | 0.0153 | 0.0101 | 0.0204 | 0.0000 | - |
| equal_utterance | nearest_raw/all | R | B | 0.0414 | 0.0334 | 0.0494 | 0.0000 | - |
| equal_utterance | nearest_raw/last5 | D2 | B | 0.0339 | 0.0204 | 0.0474 | 0.0001 | - |
| equal_utterance | nearest_raw/last5 | P | B | 0.0209 | 0.0121 | 0.0297 | 0.0001 | - |
| equal_utterance | nearest_raw/last5 | R | B | 0.0440 | 0.0334 | 0.0547 | 0.0000 | - |
| equal_utterance | vocabulary/all | D2 | B | 2725.4000 | 2244.6596 | 3206.1404 | 0.0000 | - |
| equal_utterance | vocabulary/all | P | B | 393.8417 | 99.4444 | 688.2390 | 0.0110 | - |
| equal_utterance | vocabulary/all | R | B | 2763.3917 | 2331.5126 | 3195.2708 | 0.0000 | - |
| equal_utterance | vocabulary/last5 | D2 | B | 4396.5000 | 3844.7928 | 4948.2072 | 0.0000 | - |
| equal_utterance | vocabulary/last5 | P | B | 1047.3667 | 637.3824 | 1457.3509 | 0.0000 | - |
| equal_utterance | vocabulary/last5 | R | B | 4475.6000 | 3920.6312 | 5030.5688 | 0.0000 | - |
| equal_utterance | repeated_4grams/all | D2 | B | -0.2261 | -0.2689 | -0.1832 | 0.0000 | - |
| equal_utterance | repeated_4grams/all | P | B | -0.0388 | -0.0788 | 0.0013 | 0.0573 | - |
| equal_utterance | repeated_4grams/all | R | B | -0.2403 | -0.2771 | -0.2034 | 0.0000 | - |
| equal_utterance | repeated_4grams/last5 | D2 | B | -0.3476 | -0.4082 | -0.2870 | 0.0000 | - |
| equal_utterance | repeated_4grams/last5 | P | B | -0.0612 | -0.1183 | -0.0040 | 0.0371 | - |
| equal_utterance | repeated_4grams/last5 | R | B | -0.3737 | -0.4202 | -0.3273 | 0.0000 | - |
| equal_utterance | new_words_per_message/all | D2 | B | 7.8183 | 6.9014 | 8.7353 | 0.0000 | - |
| equal_utterance | new_words_per_message/all | P | B | 2.1461 | 1.4569 | 2.8353 | 0.0000 | - |
| equal_utterance | new_words_per_message/all | R | B | 7.9600 | 7.0083 | 8.9117 | 0.0000 | - |
| equal_utterance | new_words_per_message/last5 | D2 | B | 4.9822 | 4.5160 | 5.4484 | 0.0000 | - |
| equal_utterance | new_words_per_message/last5 | P | B | 3.4889 | 2.6831 | 4.2947 | 0.0000 | - |
| equal_utterance | new_words_per_message/last5 | R | B | 5.3422 | 4.6805 | 6.0040 | 0.0000 | - |
| equal_utterance | taken_up/all | D2 | B | -0.0332 | -0.0462 | -0.0201 | 0.0001 | - |
| equal_utterance | taken_up/all | P | B | 0.0266 | 0.0036 | 0.0497 | 0.0255 | - |
| equal_utterance | taken_up/all | R | B | -0.0220 | -0.0342 | -0.0098 | 0.0022 | - |
| equal_utterance | taken_up/last5 | D2 | B | -0.0477 | -0.0672 | -0.0283 | 0.0001 | - |
| equal_utterance | taken_up/last5 | P | B | 0.0061 | -0.0198 | 0.0321 | 0.6301 | - |
| equal_utterance | taken_up/last5 | R | B | -0.0302 | -0.0530 | -0.0074 | 0.0231 | - |
| equal_length | to_first/all | D2 | B | 0.0118 | -0.0179 | 0.0415 | 0.4182 | - |
| equal_length | to_first/all | P | B | 0.0212 | 0.0091 | 0.0333 | 0.0044 | - |
| equal_length | to_first/all | R | B | 0.0170 | -0.0006 | 0.0346 | 0.1140 | - |
| equal_length | to_first/last5 | D2 | B | 0.0364 | -0.0066 | 0.0793 | 0.0931 | - |
| equal_length | to_first/last5 | P | B | 0.0339 | 0.0067 | 0.0611 | 0.0334 | - |
| equal_length | to_first/last5 | R | B | 0.0438 | 0.0143 | 0.0733 | 0.0161 | - |
| equal_length | to_previous/all | D2 | B | 0.0034 | 0.0011 | 0.0057 | 0.0110 | - |
| equal_length | to_previous/all | P | B | 0.0063 | 0.0041 | 0.0084 | 0.0000 | - |
| equal_length | to_previous/all | R | B | 0.0019 | -0.0003 | 0.0041 | 0.0909 | - |
| equal_length | to_previous/last5 | D2 | B | 0.0019 | -0.0027 | 0.0065 | 0.8153 | - |
| equal_length | to_previous/last5 | P | B | 0.0057 | 0.0021 | 0.0092 | 0.0089 | - |
| equal_length | to_previous/last5 | R | B | 0.0010 | -0.0016 | 0.0036 | 0.8153 | - |
| equal_length | vendi/all | D2 | B | 0.9021 | 0.6222 | 1.1820 | 0.0000 | - |
| equal_length | vendi/all | P | B | 0.1050 | -0.0198 | 0.2298 | 0.0950 | - |
| equal_length | vendi/all | R | B | 0.8839 | 0.6517 | 1.1161 | 0.0000 | - |
| equal_length | vendi/last5 | D2 | B | 0.8672 | 0.4792 | 1.2553 | 0.0002 | - |
| equal_length | vendi/last5 | P | B | 0.2816 | -0.0144 | 0.5776 | 0.0613 | - |
| equal_length | vendi/last5 | R | B | 0.9055 | 0.5865 | 1.2244 | 0.0000 | - |
| equal_length | nearest_fixed_pool/all | D2 | B | 0.0382 | 0.0223 | 0.0540 | 0.0001 | - |
| equal_length | nearest_fixed_pool/all | P | B | 0.0128 | 0.0051 | 0.0205 | 0.0023 | - |
| equal_length | nearest_fixed_pool/all | R | B | 0.0396 | 0.0278 | 0.0514 | 0.0000 | - |
| equal_length | nearest_fixed_pool/last5 | D2 | B | 0.0444 | 0.0240 | 0.0648 | 0.0003 | - |
| equal_length | nearest_fixed_pool/last5 | P | B | 0.0227 | 0.0092 | 0.0361 | 0.0020 | - |
| equal_length | nearest_fixed_pool/last5 | R | B | 0.0513 | 0.0356 | 0.0669 | 0.0000 | - |
| equal_length | nearest_raw/all | D2 | B | 0.0223 | 0.0095 | 0.0351 | 0.0030 | - |
| equal_length | nearest_raw/all | P | B | 0.0092 | 0.0025 | 0.0160 | 0.0097 | - |
| equal_length | nearest_raw/all | R | B | 0.0250 | 0.0167 | 0.0333 | 0.0000 | - |
| equal_length | nearest_raw/last5 | D2 | B | 0.0248 | 0.0080 | 0.0417 | 0.0115 | - |
| equal_length | nearest_raw/last5 | P | B | 0.0164 | 0.0038 | 0.0290 | 0.0132 | - |
| equal_length | nearest_raw/last5 | R | B | 0.0346 | 0.0213 | 0.0479 | 0.0001 | - |
| equal_length | vocabulary/all | D2 | B | 2394.8917 | 1998.5316 | 2791.2518 | 0.0000 | - |
| equal_length | vocabulary/all | P | B | 315.2750 | 97.8914 | 532.6586 | 0.0064 | - |
| equal_length | vocabulary/all | R | B | 2450.3417 | 2200.3832 | 2700.3001 | 0.0000 | - |
| equal_length | vocabulary/last5 | D2 | B | 3695.1667 | 3213.4828 | 4176.8505 | 0.0000 | - |
| equal_length | vocabulary/last5 | P | B | 787.0667 | 490.8799 | 1083.2534 | 0.0000 | - |
| equal_length | vocabulary/last5 | R | B | 3801.3333 | 3480.3802 | 4122.2865 | 0.0000 | - |
| equal_length | repeated_4grams/all | D2 | B | -0.1551 | -0.1983 | -0.1118 | 0.0000 | - |
| equal_length | repeated_4grams/all | P | B | -0.0227 | -0.0595 | 0.0140 | 0.2138 | - |
| equal_length | repeated_4grams/all | R | B | -0.1720 | -0.2062 | -0.1377 | 0.0000 | - |
| equal_length | repeated_4grams/last5 | D2 | B | -0.2613 | -0.3439 | -0.1787 | 0.0000 | - |
| equal_length | repeated_4grams/last5 | P | B | -0.0381 | -0.1114 | 0.0351 | 0.2929 | - |
| equal_length | repeated_4grams/last5 | R | B | -0.2936 | -0.3600 | -0.2272 | 0.0000 | - |
| equal_length | new_words_per_message/all | D2 | B | 6.5439 | 5.7314 | 7.3564 | 0.0000 | - |
| equal_length | new_words_per_message/all | P | B | 1.5906 | 1.1126 | 2.0685 | 0.0000 | - |
| equal_length | new_words_per_message/all | R | B | 6.7314 | 6.1932 | 7.2695 | 0.0000 | - |
| equal_length | new_words_per_message/last5 | D2 | B | 3.8689 | 3.2347 | 4.5031 | 0.0000 | - |
| equal_length | new_words_per_message/last5 | P | B | 2.4744 | 1.7745 | 3.1744 | 0.0000 | - |
| equal_length | new_words_per_message/last5 | R | B | 4.2489 | 3.7386 | 4.7591 | 0.0000 | - |
| equal_length | taken_up/all | D2 | B | -0.0232 | -0.0322 | -0.0142 | 0.0001 | - |
| equal_length | taken_up/all | P | B | 0.0188 | 0.0002 | 0.0373 | 0.0477 | - |
| equal_length | taken_up/all | R | B | -0.0104 | -0.0186 | -0.0023 | 0.0283 | - |
| equal_length | taken_up/last5 | D2 | B | -0.0324 | -0.0477 | -0.0172 | 0.0006 | - |
| equal_length | taken_up/last5 | P | B | 0.0001 | -0.0277 | 0.0279 | 0.9933 | - |
| equal_length | taken_up/last5 | R | B | -0.0090 | -0.0274 | 0.0094 | 0.6438 | - |

## older_mechanism/deepseek_with_older_D

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 4.630 | 30 | 3831 |
| equal_length | 4.914 | 30 | 3831 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early | remark |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A_s0 | A | 0.252 | 0.946 | 0.540 | still moving | unclear | not seen | not seen | 0.550 | 0.551 | 0.544 | -0.006 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | A_s1 | A | 0.198 | 0.702 | 0.407 | unclear | low or falling | can't tell | can't tell | 0.546 | 0.544 | 0.542 | -0.004 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | A_s2 | A | -0.003 | 0.876 | 0.414 | levels off | low or falling | seen | not seen | 0.542 | 0.550 | 0.555 | 0.013 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | B_s0 | B | 0.281 | 0.913 | 0.627 | still moving | fine | not seen | not seen | 0.580 | 0.565 | 0.557 | -0.022 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | B_s1 | B | 0.424 | 0.935 | 0.614 | still moving | fine | not seen | not seen | 0.563 | 0.545 | 0.536 | -0.027 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | B_s2 | B | 0.608 | 0.748 | 0.529 | still moving | low or falling | not seen | can't tell | 0.566 | 0.549 | 0.537 | -0.028 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | P_s0 | P | 0.017 | 0.981 | 0.764 | levels off | fine | not seen | not seen | 0.578 | 0.568 | 0.570 | -0.008 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | P_s1 | P | -0.144 | 1.070 | 0.748 | levels off | fine | not seen | not seen | 0.564 | 0.562 | 0.558 | -0.006 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | P_s2 | P | 0.156 | 1.087 | 0.804 | unclear | fine | not seen | not seen | 0.582 | 0.572 | 0.571 | -0.011 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_utterance | D_s0 | D | 0.527 | 0.778 | 0.605 | still moving | low or falling | not seen | not seen | 0.595 | 0.590 | 0.590 | -0.005 | older mechanism, 3 runs, description only |
| equal_utterance | D_s1 | D | 0.043 | 0.742 | 0.528 | levels off | low or falling | seen | not seen | 0.582 | 0.586 | 0.586 | 0.004 | older mechanism, 3 runs, description only |
| equal_utterance | D_s2 | D | 0.021 | 0.732 | 0.722 | levels off | low or falling | seen | not seen | 0.610 | 0.602 | 0.595 | -0.015 | older mechanism, 3 runs, description only |
| equal_length | A_s0 | A | 0.212 | 0.948 | 0.533 | still moving | unclear | not seen | not seen | 0.550 | 0.547 | 0.542 | -0.008 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | A_s1 | A | 0.303 | 0.718 | 0.420 | still moving | low or falling | not seen | not seen | 0.548 | 0.549 | 0.542 | -0.006 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | A_s2 | A | 0.130 | 0.864 | 0.415 | unclear | low or falling | can't tell | not seen | 0.543 | 0.553 | 0.554 | 0.011 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | B_s0 | B | 0.320 | 0.929 | 0.668 | still moving | fine | not seen | not seen | 0.575 | 0.561 | 0.554 | -0.021 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | B_s1 | B | 0.417 | 0.935 | 0.634 | still moving | fine | not seen | not seen | 0.557 | 0.550 | 0.534 | -0.023 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | B_s2 | B | 0.664 | 0.744 | 0.552 | still moving | low or falling | not seen | can't tell | 0.563 | 0.543 | 0.535 | -0.028 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | P_s0 | P | 0.113 | 0.961 | 0.795 | unclear | fine | not seen | not seen | 0.574 | 0.568 | 0.566 | -0.008 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | P_s1 | P | -0.028 | 1.048 | 0.782 | levels off | fine | not seen | not seen | 0.566 | 0.559 | 0.556 | -0.010 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | P_s2 | P | 0.024 | 1.051 | 0.833 | levels off | fine | not seen | not seen | 0.580 | 0.566 | 0.568 | -0.012 | stands beside the older mechanism only; this arm's own label is in the set deepseek_arms |
| equal_length | D_s0 | D | 0.635 | 0.741 | 0.578 | still moving | low or falling | not seen | not seen | 0.596 | 0.592 | 0.589 | -0.007 | older mechanism, 3 runs, description only |
| equal_length | D_s1 | D | -0.156 | 0.748 | 0.517 | levels off | low or falling | seen | not seen | 0.585 | 0.584 | 0.584 | -0.001 | older mechanism, 3 runs, description only |
| equal_length | D_s2 | D | 0.042 | 0.731 | 0.684 | levels off | low or falling | seen | not seen | 0.613 | 0.602 | 0.599 | -0.013 | older mechanism, 3 runs, description only |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A | all pairs | 0.0682 | 0.1118 |
| cross_run | equal_length | B | all pairs | 0.0484 | 0.0497 |
| cross_run | equal_length | D | all pairs | 0.1152 | 0.1536 |
| cross_run | equal_length | P | all pairs | 0.0543 | 0.0440 |
| cross_run | equal_utterance | A | all pairs | 0.0680 | 0.1052 |
| cross_run | equal_utterance | B | all pairs | 0.0449 | 0.0468 |
| cross_run | equal_utterance | D | all pairs | 0.1067 | 0.1510 |
| cross_run | equal_utterance | P | all pairs | 0.0505 | 0.0399 |
| nearest_fixed_pool | equal_length | A | A_s0 | 0.1505 | 0.1535 |
| nearest_fixed_pool | equal_length | A | A_s1 | 0.1552 | 0.1251 |
| nearest_fixed_pool | equal_length | A | A_s2 | 0.1247 | 0.1147 |
| nearest_fixed_pool | equal_length | B | B_s0 | 0.1735 | 0.1810 |
| nearest_fixed_pool | equal_length | B | B_s1 | 0.1690 | 0.1755 |
| nearest_fixed_pool | equal_length | B | B_s2 | 0.1714 | 0.1604 |
| nearest_fixed_pool | equal_length | D | D_s0 | 0.1745 | 0.2346 |
| nearest_fixed_pool | equal_length | D | D_s1 | 0.1648 | 0.1388 |
| nearest_fixed_pool | equal_length | D | D_s2 | 0.2054 | 0.1485 |
| nearest_fixed_pool | equal_length | P | P_s0 | 0.1955 | 0.2005 |
| nearest_fixed_pool | equal_length | P | P_s1 | 0.1810 | 0.1889 |
| nearest_fixed_pool | equal_length | P | P_s2 | 0.1885 | 0.1991 |
| nearest_fixed_pool | equal_utterance | A | A_s0 | 0.1445 | 0.1459 |
| nearest_fixed_pool | equal_utterance | A | A_s1 | 0.1442 | 0.1150 |
| nearest_fixed_pool | equal_utterance | A | A_s2 | 0.1166 | 0.1090 |
| nearest_fixed_pool | equal_utterance | B | B_s0 | 0.1587 | 0.1629 |
| nearest_fixed_pool | equal_utterance | B | B_s1 | 0.1559 | 0.1623 |
| nearest_fixed_pool | equal_utterance | B | B_s2 | 0.1576 | 0.1467 |
| nearest_fixed_pool | equal_utterance | D | D_s0 | 0.1664 | 0.2294 |
| nearest_fixed_pool | equal_utterance | D | D_s1 | 0.1588 | 0.1332 |
| nearest_fixed_pool | equal_utterance | D | D_s2 | 0.2016 | 0.1460 |
| nearest_fixed_pool | equal_utterance | P | P_s0 | 0.1773 | 0.1836 |
| nearest_fixed_pool | equal_utterance | P | P_s1 | 0.1638 | 0.1718 |
| nearest_fixed_pool | equal_utterance | P | P_s2 | 0.1699 | 0.1816 |
| nearest_raw | equal_length | A | A_s0 | 0.1385 | 0.1139 |
| nearest_raw | equal_length | A | A_s1 | 0.1424 | 0.0947 |
| nearest_raw | equal_length | A | A_s2 | 0.1141 | 0.0886 |
| nearest_raw | equal_length | B | B_s0 | 0.1568 | 0.1449 |
| nearest_raw | equal_length | B | B_s1 | 0.1523 | 0.1377 |
| nearest_raw | equal_length | B | B_s2 | 0.1537 | 0.1271 |
| nearest_raw | equal_length | D | D_s0 | 0.1524 | 0.1802 |
| nearest_raw | equal_length | D | D_s1 | 0.1485 | 0.0968 |
| nearest_raw | equal_length | D | D_s2 | 0.1824 | 0.0967 |
| nearest_raw | equal_length | P | P_s0 | 0.1777 | 0.1585 |
| nearest_raw | equal_length | P | P_s1 | 0.1620 | 0.1442 |
| nearest_raw | equal_length | P | P_s2 | 0.1704 | 0.1544 |
| nearest_raw | equal_utterance | A | A_s0 | 0.1323 | 0.1087 |
| nearest_raw | equal_utterance | A | A_s1 | 0.1320 | 0.0872 |
| nearest_raw | equal_utterance | A | A_s2 | 0.1066 | 0.0843 |
| nearest_raw | equal_utterance | B | B_s0 | 0.1434 | 0.1294 |
| nearest_raw | equal_utterance | B | B_s1 | 0.1396 | 0.1260 |
| nearest_raw | equal_utterance | B | B_s2 | 0.1408 | 0.1163 |
| nearest_raw | equal_utterance | D | D_s0 | 0.1463 | 0.1740 |
| nearest_raw | equal_utterance | D | D_s1 | 0.1420 | 0.0922 |
| nearest_raw | equal_utterance | D | D_s2 | 0.1792 | 0.0951 |
| nearest_raw | equal_utterance | P | P_s0 | 0.1605 | 0.1438 |
| nearest_raw | equal_utterance | P | P_s1 | 0.1470 | 0.1314 |
| nearest_raw | equal_utterance | P | P_s2 | 0.1536 | 0.1391 |
| new_words_per_message | equal_length | A | A_s0 | 9.4000 | 2.5733 |
| new_words_per_message | equal_length | A | A_s1 | 7.9867 | 2.5400 |
| new_words_per_message | equal_length | A | A_s2 | 9.8333 | 4.0467 |
| new_words_per_message | equal_length | B | B_s0 | 9.6600 | 2.9333 |
| new_words_per_message | equal_length | B | B_s1 | 9.6600 | 2.7733 |
| new_words_per_message | equal_length | B | B_s2 | 9.9867 | 2.9067 |
| new_words_per_message | equal_length | D | D_s0 | 13.8467 | 6.3200 |
| new_words_per_message | equal_length | D | D_s1 | 13.1400 | 3.6400 |
| new_words_per_message | equal_length | D | D_s2 | 14.0800 | 3.3800 |
| new_words_per_message | equal_length | P | P_s0 | 10.2133 | 3.9200 |
| new_words_per_message | equal_length | P | P_s1 | 9.8533 | 3.8000 |
| new_words_per_message | equal_length | P | P_s2 | 11.4667 | 3.8933 |
| new_words_per_message | equal_utterance | A | A_s0 | 9.5800 | 2.6800 |
| new_words_per_message | equal_utterance | A | A_s1 | 8.3333 | 2.6867 |
| new_words_per_message | equal_utterance | A | A_s2 | 10.3133 | 4.2667 |
| new_words_per_message | equal_utterance | B | B_s0 | 10.4000 | 3.1600 |
| new_words_per_message | equal_utterance | B | B_s1 | 10.6133 | 2.8467 |
| new_words_per_message | equal_utterance | B | B_s2 | 10.8667 | 3.1400 |
| new_words_per_message | equal_utterance | D | D_s0 | 14.4933 | 6.3867 |
| new_words_per_message | equal_utterance | D | D_s1 | 13.5533 | 3.7267 |
| new_words_per_message | equal_utterance | D | D_s2 | 14.4400 | 3.4867 |
| new_words_per_message | equal_utterance | P | P_s0 | 10.7867 | 4.3467 |
| new_words_per_message | equal_utterance | P | P_s1 | 10.8133 | 4.1267 |
| new_words_per_message | equal_utterance | P | P_s2 | 12.3667 | 4.1000 |
| repeated_4grams | equal_length | A | A_s0 | 0.0242 | 0.2922 |
| repeated_4grams | equal_length | A | A_s1 | 0.0467 | 0.1925 |
| repeated_4grams | equal_length | A | A_s2 | 0.0274 | 0.0915 |
| repeated_4grams | equal_length | B | B_s0 | 0.0412 | 0.1292 |
| repeated_4grams | equal_length | B | B_s1 | 0.0469 | 0.1233 |
| repeated_4grams | equal_length | B | B_s2 | 0.0856 | 0.1460 |
| repeated_4grams | equal_length | D | D_s0 | 0.1027 | 0.0630 |
| repeated_4grams | equal_length | D | D_s1 | 0.0706 | 0.1314 |
| repeated_4grams | equal_length | D | D_s2 | 0.0258 | 0.1802 |
| repeated_4grams | equal_length | P | P_s0 | 0.0259 | 0.0564 |
| repeated_4grams | equal_length | P | P_s1 | 0.0428 | 0.0816 |
| repeated_4grams | equal_length | P | P_s2 | 0.0178 | 0.0443 |
| repeated_4grams | equal_utterance | A | A_s0 | 0.0258 | 0.2737 |
| repeated_4grams | equal_utterance | A | A_s1 | 0.0504 | 0.1917 |
| repeated_4grams | equal_utterance | A | A_s2 | 0.0306 | 0.0981 |
| repeated_4grams | equal_utterance | B | B_s0 | 0.0454 | 0.1341 |
| repeated_4grams | equal_utterance | B | B_s1 | 0.0482 | 0.1338 |
| repeated_4grams | equal_utterance | B | B_s2 | 0.0897 | 0.1521 |
| repeated_4grams | equal_utterance | D | D_s0 | 0.1043 | 0.0648 |
| repeated_4grams | equal_utterance | D | D_s1 | 0.0724 | 0.1334 |
| repeated_4grams | equal_utterance | D | D_s2 | 0.0262 | 0.1840 |
| repeated_4grams | equal_utterance | P | P_s0 | 0.0286 | 0.0614 |
| repeated_4grams | equal_utterance | P | P_s1 | 0.0481 | 0.0839 |
| repeated_4grams | equal_utterance | P | P_s2 | 0.0195 | 0.0505 |
| taken_up | equal_length | A | A_s0 | 0.1643 | 0.0542 |
| taken_up | equal_length | A | A_s1 | 0.1476 | 0.0481 |
| taken_up | equal_length | A | A_s2 | 0.1302 | 0.0579 |
| taken_up | equal_length | B | B_s0 | 0.1152 | 0.0398 |
| taken_up | equal_length | B | B_s1 | 0.1200 | 0.0241 |
| taken_up | equal_length | B | B_s2 | 0.1510 | 0.0762 |
| taken_up | equal_length | D | D_s0 | 0.1205 | 0.0746 |
| taken_up | equal_length | D | D_s1 | 0.1547 | 0.0649 |
| taken_up | equal_length | D | D_s2 | 0.1467 | 0.0336 |
| taken_up | equal_length | P | P_s0 | 0.1200 | 0.0385 |
| taken_up | equal_length | P | P_s1 | 0.1156 | 0.0316 |
| taken_up | equal_length | P | P_s2 | 0.1061 | 0.0313 |
| taken_up | equal_utterance | A | A_s0 | 0.1610 | 0.0586 |
| taken_up | equal_utterance | A | A_s1 | 0.1460 | 0.0504 |
| taken_up | equal_utterance | A | A_s2 | 0.1335 | 0.0532 |
| taken_up | equal_utterance | B | B_s0 | 0.1192 | 0.0364 |
| taken_up | equal_utterance | B | B_s1 | 0.1407 | 0.0375 |
| taken_up | equal_utterance | B | B_s2 | 0.1438 | 0.0698 |
| taken_up | equal_utterance | D | D_s0 | 0.1204 | 0.0703 |
| taken_up | equal_utterance | D | D_s1 | 0.1498 | 0.0573 |
| taken_up | equal_utterance | D | D_s2 | 0.1476 | 0.0288 |
| taken_up | equal_utterance | P | P_s0 | 0.1216 | 0.0408 |
| taken_up | equal_utterance | P | P_s1 | 0.1110 | 0.0340 |
| taken_up | equal_utterance | P | P_s2 | 0.1079 | 0.0277 |
| to_first | equal_length | A | A_s0 | 0.0346 | 0.0908 |
| to_first | equal_length | A | A_s1 | 0.0432 | 0.0903 |
| to_first | equal_length | A | A_s2 | 0.0256 | 0.0474 |
| to_first | equal_length | B | B_s0 | 0.0284 | 0.0629 |
| to_first | equal_length | B | B_s1 | 0.0452 | 0.1078 |
| to_first | equal_length | B | B_s2 | 0.0259 | 0.0655 |
| to_first | equal_length | D | D_s0 | 0.0394 | 0.1352 |
| to_first | equal_length | D | D_s1 | 0.0355 | 0.0527 |
| to_first | equal_length | D | D_s2 | 0.0865 | 0.1152 |
| to_first | equal_length | P | P_s0 | 0.0306 | 0.0409 |
| to_first | equal_length | P | P_s1 | 0.0279 | 0.0424 |
| to_first | equal_length | P | P_s2 | 0.0288 | 0.0434 |
| to_first | equal_utterance | A | A_s0 | 0.0335 | 0.0854 |
| to_first | equal_utterance | A | A_s1 | 0.0391 | 0.0778 |
| to_first | equal_utterance | A | A_s2 | 0.0189 | 0.0363 |
| to_first | equal_utterance | B | B_s0 | 0.0312 | 0.0574 |
| to_first | equal_utterance | B | B_s1 | 0.0376 | 0.0921 |
| to_first | equal_utterance | B | B_s2 | 0.0286 | 0.0670 |
| to_first | equal_utterance | D | D_s0 | 0.0358 | 0.1332 |
| to_first | equal_utterance | D | D_s1 | 0.0408 | 0.0544 |
| to_first | equal_utterance | D | D_s2 | 0.0697 | 0.1010 |
| to_first | equal_utterance | P | P_s0 | 0.0270 | 0.0419 |
| to_first | equal_utterance | P | P_s1 | 0.0251 | 0.0360 |
| to_first | equal_utterance | P | P_s2 | 0.0248 | 0.0394 |
| to_previous | equal_length | A | A_s0 | 0.0205 | 0.0184 |
| to_previous | equal_length | A | A_s1 | 0.0202 | 0.0145 |
| to_previous | equal_length | A | A_s2 | 0.0141 | 0.0120 |
| to_previous | equal_length | B | B_s0 | 0.0216 | 0.0184 |
| to_previous | equal_length | B | B_s1 | 0.0246 | 0.0272 |
| to_previous | equal_length | B | B_s2 | 0.0205 | 0.0188 |
| to_previous | equal_length | D | D_s0 | 0.0307 | 0.1038 |
| to_previous | equal_length | D | D_s1 | 0.0276 | 0.0221 |
| to_previous | equal_length | D | D_s2 | 0.0511 | 0.0235 |
| to_previous | equal_length | P | P_s0 | 0.0223 | 0.0233 |
| to_previous | equal_length | P | P_s1 | 0.0244 | 0.0218 |
| to_previous | equal_length | P | P_s2 | 0.0202 | 0.0263 |
| to_previous | equal_utterance | A | A_s0 | 0.0231 | 0.0184 |
| to_previous | equal_utterance | A | A_s1 | 0.0197 | 0.0142 |
| to_previous | equal_utterance | A | A_s2 | 0.0121 | 0.0109 |
| to_previous | equal_utterance | B | B_s0 | 0.0188 | 0.0171 |
| to_previous | equal_utterance | B | B_s1 | 0.0210 | 0.0227 |
| to_previous | equal_utterance | B | B_s2 | 0.0212 | 0.0150 |
| to_previous | equal_utterance | D | D_s0 | 0.0291 | 0.0982 |
| to_previous | equal_utterance | D | D_s1 | 0.0303 | 0.0209 |
| to_previous | equal_utterance | D | D_s2 | 0.0437 | 0.0231 |
| to_previous | equal_utterance | P | P_s0 | 0.0207 | 0.0238 |
| to_previous | equal_utterance | P | P_s1 | 0.0211 | 0.0183 |
| to_previous | equal_utterance | P | P_s2 | 0.0167 | 0.0201 |
| vendi | equal_length | A | A_s0 | 3.1195 | 3.0871 |
| vendi | equal_length | A | A_s1 | 3.1389 | 2.6449 |
| vendi | equal_length | A | A_s2 | 2.7646 | 2.6224 |
| vendi | equal_length | B | B_s0 | 3.9063 | 3.6130 |
| vendi | equal_length | B | B_s1 | 3.6307 | 3.4812 |
| vendi | equal_length | B | B_s2 | 3.8314 | 3.1615 |
| vendi | equal_length | D | D_s0 | 4.0870 | 3.2630 |
| vendi | equal_length | D | D_s1 | 3.6480 | 3.0219 |
| vendi | equal_length | D | D_s2 | 4.2152 | 3.6775 |
| vendi | equal_length | P | P_s0 | 4.3320 | 4.1116 |
| vendi | equal_length | P | P_s1 | 3.9954 | 4.0606 |
| vendi | equal_length | P | P_s2 | 4.1171 | 4.2598 |
| vendi | equal_utterance | A | A_s0 | 3.0254 | 2.9609 |
| vendi | equal_utterance | A | A_s1 | 2.9553 | 2.4792 |
| vendi | equal_utterance | A | A_s2 | 2.6271 | 2.5035 |
| vendi | equal_utterance | B | B_s0 | 3.5552 | 3.2774 |
| vendi | equal_utterance | B | B_s1 | 3.3581 | 3.2283 |
| vendi | equal_utterance | B | B_s2 | 3.5071 | 2.9192 |
| vendi | equal_utterance | D | D_s0 | 3.8844 | 3.1952 |
| vendi | equal_utterance | D | D_s1 | 3.5485 | 2.9160 |
| vendi | equal_utterance | D | D_s2 | 4.1346 | 3.6208 |
| vendi | equal_utterance | P | P_s0 | 3.8987 | 3.7730 |
| vendi | equal_utterance | P | P_s1 | 3.6315 | 3.7138 |
| vendi | equal_utterance | P | P_s2 | 3.7048 | 3.9179 |
| vocabulary | equal_length | A | A_s0 | 1859.4000 | 3681.2000 |
| vocabulary | equal_length | A | A_s1 | 1727.2000 | 3438.4000 |
| vocabulary | equal_length | A | A_s2 | 1916.4000 | 4171.8000 |
| vocabulary | equal_length | B | B_s0 | 2001.8000 | 3839.2000 |
| vocabulary | equal_length | B | B_s1 | 2000.0000 | 3708.8000 |
| vocabulary | equal_length | B | B_s2 | 2024.8000 | 4023.2000 |
| vocabulary | equal_length | D | D_s0 | 2404.8000 | 5978.2000 |
| vocabulary | equal_length | D | D_s1 | 2402.4000 | 5191.8000 |
| vocabulary | equal_length | D | D_s2 | 2589.6000 | 5241.6000 |
| vocabulary | equal_length | P | P_s0 | 2024.2000 | 4281.4000 |
| vocabulary | equal_length | P | P_s1 | 2059.4000 | 4255.2000 |
| vocabulary | equal_length | P | P_s2 | 2288.0000 | 4628.2000 |
| vocabulary | equal_utterance | A | A_s0 | 1960.6000 | 3871.6000 |
| vocabulary | equal_utterance | A | A_s1 | 1828.2000 | 3613.2000 |
| vocabulary | equal_utterance | A | A_s2 | 2056.6000 | 4407.8000 |
| vocabulary | equal_utterance | B | B_s0 | 2156.2000 | 4135.8000 |
| vocabulary | equal_utterance | B | B_s1 | 2197.6000 | 4044.8000 |
| vocabulary | equal_utterance | B | B_s2 | 2232.2000 | 4376.8000 |
| vocabulary | equal_utterance | D | D_s0 | 2572.4000 | 6248.0000 |
| vocabulary | equal_utterance | D | D_s1 | 2507.6000 | 5352.0000 |
| vocabulary | equal_utterance | D | D_s2 | 2690.4000 | 5355.6000 |
| vocabulary | equal_utterance | P | P_s0 | 2195.0000 | 4625.0000 |
| vocabulary | equal_utterance | P | P_s1 | 2282.0000 | 4657.6000 |
| vocabulary | equal_utterance | P | P_s2 | 2508.8000 | 5025.4000 |

### Regression against the reference arm (95% intervals)

| view | measure/span | arm | ref | coef | low | high | p_holm | note |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | to_first/all | A | B | -0.0004 | -0.0230 | 0.0221 | 0.9666 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | D | B | 0.0179 | -0.0053 | 0.0410 | 0.2349 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | P | B | -0.0168 | -0.0285 | -0.0051 | 0.0269 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | A | B | -0.0056 | -0.0425 | 0.0312 | 0.7428 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | D | B | 0.0240 | -0.0261 | 0.0742 | 0.6282 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | P | B | -0.0330 | -0.0540 | -0.0121 | 0.0157 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | A | B | -0.0029 | -0.0087 | 0.0030 | 0.3124 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | D | B | 0.0230 | 0.0100 | 0.0359 | 0.0075 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | P | B | 0.0020 | -0.0009 | 0.0050 | 0.3124 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | A | B | -0.0038 | -0.0101 | 0.0025 | 0.6424 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | D | B | 0.0291 | -0.0219 | 0.0802 | 0.6424 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | P | B | 0.0025 | -0.0031 | 0.0081 | 0.6424 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | A | B | -0.5746 | -0.8623 | -0.2870 | 0.0021 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | D | B | 0.2799 | -0.0855 | 0.6452 | 0.1199 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | P | B | 0.4476 | 0.3321 | 0.5631 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | A | B | -0.4938 | -0.8790 | -0.1086 | 0.0332 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | D | B | 0.1024 | -0.3646 | 0.5694 | 0.6389 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | P | B | 0.6599 | 0.4051 | 0.9147 | 0.0004 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | A | B | -0.0306 | -0.0514 | -0.0097 | 0.0162 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | D | B | 0.0140 | -0.0097 | 0.0377 | 0.2208 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | P | B | 0.0172 | 0.0094 | 0.0250 | 0.0015 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | A | B | -0.0341 | -0.0592 | -0.0089 | 0.0252 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | D | B | 0.0122 | -0.0490 | 0.0734 | 0.6689 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | P | B | 0.0217 | 0.0088 | 0.0345 | 0.0103 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | A | B | -0.0259 | -0.0428 | -0.0091 | 0.0158 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | D | B | 0.0016 | -0.0170 | 0.0202 | 0.8559 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | P | B | 0.0129 | 0.0047 | 0.0211 | 0.0158 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | A | B | -0.0305 | -0.0478 | -0.0132 | 0.0076 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | D | B | -0.0035 | -0.0576 | 0.0507 | 0.8904 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | P | B | 0.0142 | 0.0035 | 0.0249 | 0.0277 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | A | B | -240.7833 | -539.2331 | 57.6665 | 0.1034 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | D | B | 948.5333 | 687.1492 | 1209.9174 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | P | B | 334.1167 | 84.3812 | 583.8521 | 0.0267 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | A | B | -221.6000 | -729.6480 | 286.4480 | 0.3577 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | D | B | 1466.0667 | 838.0806 | 2094.0527 | 0.0010 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | P | B | 583.5333 | 259.3451 | 907.7215 | 0.0045 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | A | B | 0.0150 | -0.0234 | 0.0534 | 0.8178 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | D | B | -0.0007 | -0.0218 | 0.0203 | 0.9408 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | P | B | -0.0422 | -0.0621 | -0.0222 | 0.0021 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | A | B | 0.0478 | -0.0543 | 0.1499 | 0.6502 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | D | B | -0.0126 | -0.0827 | 0.0575 | 0.6996 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | P | B | -0.0748 | -0.0978 | -0.0517 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | A | B | -0.3522 | -1.2874 | 0.5829 | 0.4247 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | D | B | 2.5967 | 1.3820 | 3.8114 | 0.0019 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | P | B | 1.0811 | 0.5662 | 1.5960 | 0.0019 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | A | B | 0.1622 | -0.9123 | 1.2367 | 0.7459 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | D | B | 1.4844 | -0.3845 | 3.3534 | 0.2165 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | P | B | 1.1422 | 0.8864 | 1.3980 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | A | B | 0.0141 | -0.0039 | 0.0321 | 0.2268 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | D | B | 0.0036 | -0.0118 | 0.0190 | 0.6145 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | P | B | -0.0143 | -0.0228 | -0.0057 | 0.0112 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | A | B | 0.0060 | -0.0223 | 0.0343 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | D | B | 0.0024 | -0.0322 | 0.0370 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | P | B | -0.0146 | -0.0428 | 0.0136 | 0.8334 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | A | B | 0.0022 | -0.0240 | 0.0285 | 0.8544 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | D | B | 0.0180 | -0.0158 | 0.0518 | 0.5294 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | P | B | -0.0170 | -0.0361 | 0.0020 | 0.2246 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | A | B | -0.0026 | -0.0435 | 0.0383 | 0.8925 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | D | B | 0.0223 | -0.0353 | 0.0799 | 0.8247 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | P | B | -0.0365 | -0.0657 | -0.0074 | 0.0560 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | A | B | -0.0052 | -0.0104 | 0.0001 | 0.0730 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | D | B | 0.0224 | 0.0085 | 0.0364 | 0.0140 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | P | B | 0.0028 | 0.0002 | 0.0055 | 0.0730 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | A | B | -0.0065 | -0.0133 | 0.0003 | 0.1762 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | D | B | 0.0283 | -0.0260 | 0.0826 | 0.5507 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | P | B | 0.0023 | -0.0040 | 0.0086 | 0.5507 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | A | B | -0.7373 | -1.0430 | -0.4316 | 0.0005 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | D | B | 0.0706 | -0.2892 | 0.4304 | 0.6741 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | P | B | 0.5119 | 0.3468 | 0.6769 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | A | B | -0.6337 | -1.0379 | -0.2296 | 0.0108 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | D | B | -0.0977 | -0.5650 | 0.3695 | 0.6543 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | P | B | 0.7255 | 0.4320 | 1.0189 | 0.0006 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | A | B | -0.0376 | -0.0591 | -0.0162 | 0.0053 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | D | B | 0.0041 | -0.0208 | 0.0289 | 0.7254 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | P | B | 0.0198 | 0.0104 | 0.0292 | 0.0022 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | A | B | -0.0412 | -0.0674 | -0.0150 | 0.0112 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | D | B | 0.0016 | -0.0605 | 0.0637 | 0.9548 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | P | B | 0.0239 | 0.0095 | 0.0382 | 0.0112 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | A | B | -0.0324 | -0.0499 | -0.0150 | 0.0053 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | D | B | -0.0075 | -0.0276 | 0.0125 | 0.4264 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | P | B | 0.0151 | 0.0050 | 0.0251 | 0.0141 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | A | B | -0.0375 | -0.0559 | -0.0191 | 0.0028 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | D | B | -0.0120 | -0.0686 | 0.0446 | 0.6495 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | P | B | 0.0158 | 0.0024 | 0.0291 | 0.0494 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | A | B | -138.5833 | -405.2656 | 128.0990 | 0.2770 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | D | B | 1052.1500 | 848.7219 | 1255.5781 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | P | B | 301.0833 | 81.9488 | 520.2178 | 0.0231 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | A | B | -93.2667 | -561.4992 | 374.9658 | 0.6696 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | D | B | 1613.4667 | 1073.4366 | 2153.4968 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | P | B | 531.2000 | 229.5272 | 832.8728 | 0.0052 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | A | B | 0.0201 | -0.0231 | 0.0633 | 0.6558 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | D | B | 0.0033 | -0.0181 | 0.0247 | 0.7409 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | P | B | -0.0400 | -0.0606 | -0.0193 | 0.0040 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | A | B | 0.0592 | -0.0574 | 0.1758 | 0.5746 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | D | B | -0.0079 | -0.0773 | 0.0614 | 0.8058 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | P | B | -0.0721 | -0.0979 | -0.0463 | 0.0002 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | A | B | -0.1361 | -0.9974 | 0.7252 | 0.7345 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | D | B | 2.8450 | 1.7807 | 3.9093 | 0.0003 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | P | B | 0.9800 | 0.4987 | 1.4613 | 0.0019 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | A | B | 0.1822 | -0.8159 | 1.1803 | 0.6955 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | D | B | 1.5756 | -0.3058 | 3.4569 | 0.1848 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | P | B | 1.0000 | 0.8772 | 1.1228 | 0.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | A | B | 0.0162 | -0.0023 | 0.0347 | 0.1600 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | D | B | 0.0084 | -0.0092 | 0.0260 | 0.3174 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | P | B | -0.0137 | -0.0238 | -0.0036 | 0.0369 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | A | B | 0.0026 | -0.0299 | 0.0351 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | D | B | 0.0068 | -0.0318 | 0.0455 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | P | B | -0.0207 | -0.0536 | 0.0122 | 0.5814 | 3 runs per arm: supports no conclusion |

## older_mechanism/openai_with_older_Dthin

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 5.901 | 34 | 2682 |
| equal_length | 6.754 | 34 | 2682 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early | remark |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A_s0 | A | 0.076 | 0.778 | 0.273 | levels off | low or falling | seen | not seen | 0.526 | 0.478 | 0.466 | -0.059 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | A_s1 | A | 0.047 | 0.769 | 0.209 | levels off | low or falling | seen | can't tell | 0.478 | 0.456 | 0.455 | -0.023 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | A_s2 | A | 0.081 | 0.831 | 0.275 | levels off | low or falling | seen | not seen | 0.497 | 0.460 | 0.450 | -0.048 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | B_s0 | B | 0.260 | 0.460 | 0.179 | still moving | low or falling | not seen | not seen | 0.438 | 0.409 | 0.403 | -0.035 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | B_s1 | B | 0.071 | 1.132 | 0.396 | levels off | low or falling | seen | not seen | 0.459 | 0.459 | 0.465 | 0.006 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | B_s2 | B | 0.023 | 0.328 | 0.150 | levels off | low or falling | seen | seen | 0.483 | 0.450 | 0.419 | -0.065 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | P_s0 | P | 0.435 | 0.991 | 0.447 | still moving | low or falling | not seen | seen | 0.486 | 0.487 | 0.498 | 0.012 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | P_s1 | P | 0.203 | 0.707 | 0.414 | still moving | low or falling | not seen | seen | 0.480 | 0.457 | 0.453 | -0.027 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | P_s2 | P | 0.025 | 0.885 | 0.321 | levels off | low or falling | seen | not seen | 0.447 | 0.448 | 0.443 | -0.004 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_utterance | Dthin_s0 | Dthin | -0.217 | 0.495 | 0.231 | levels off | low or falling | seen | not seen | 0.454 | 0.422 | 0.439 | -0.015 | older mechanism, 3 runs, description only |
| equal_utterance | Dthin_s1 | Dthin | -0.197 | 0.959 | 0.609 | levels off | fine | not seen | not seen | 0.534 | 0.499 | 0.481 | -0.052 | older mechanism, 3 runs, description only |
| equal_utterance | Dthin_s2 | Dthin | -0.050 | 0.671 | 0.348 | levels off | low or falling | seen | seen | 0.450 | 0.435 | 0.436 | -0.014 | older mechanism, 3 runs, description only |
| equal_length | A_s0 | A | 0.055 | 0.686 | 0.307 | levels off | low or falling | seen | not seen | 0.519 | 0.479 | 0.471 | -0.048 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | A_s1 | A | 0.022 | 0.762 | 0.297 | levels off | low or falling | seen | can't tell | 0.478 | 0.457 | 0.455 | -0.023 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | A_s2 | A | 0.073 | 0.712 | 0.331 | levels off | low or falling | seen | not seen | 0.498 | 0.465 | 0.450 | -0.048 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | B_s0 | B | 0.286 | 0.612 | 0.259 | still moving | low or falling | not seen | not seen | 0.432 | 0.406 | 0.402 | -0.030 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | B_s1 | B | 0.093 | 1.242 | 0.504 | levels off | unclear | can't tell | not seen | 0.446 | 0.445 | 0.467 | 0.021 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | B_s2 | B | 0.070 | 0.316 | 0.176 | levels off | low or falling | seen | seen | 0.481 | 0.443 | 0.410 | -0.071 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | P_s0 | P | 0.295 | 1.043 | 0.552 | still moving | unclear | not seen | can't tell | 0.472 | 0.473 | 0.486 | 0.014 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | P_s1 | P | 0.238 | 0.708 | 0.478 | still moving | low or falling | not seen | can't tell | 0.478 | 0.452 | 0.447 | -0.031 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | P_s2 | P | 0.003 | 0.912 | 0.396 | levels off | low or falling | seen | not seen | 0.445 | 0.440 | 0.440 | -0.005 | stands beside the older mechanism only; this arm's own label is in the set openai_arms |
| equal_length | Dthin_s0 | Dthin | -0.180 | 0.477 | 0.242 | levels off | low or falling | seen | not seen | 0.459 | 0.435 | 0.456 | -0.004 | older mechanism, 3 runs, description only |
| equal_length | Dthin_s1 | Dthin | -0.216 | 0.876 | 0.551 | levels off | unclear | can't tell | not seen | 0.543 | 0.506 | 0.488 | -0.055 | older mechanism, 3 runs, description only |
| equal_length | Dthin_s2 | Dthin | 0.194 | 0.623 | 0.340 | unclear | low or falling | can't tell | can't tell | 0.461 | 0.445 | 0.448 | -0.013 | older mechanism, 3 runs, description only |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A | all pairs | 0.1878 | 0.2589 |
| cross_run | equal_length | B | all pairs | 0.2508 | 0.3416 |
| cross_run | equal_length | Dthin | all pairs | 0.2263 | 0.2613 |
| cross_run | equal_length | P | all pairs | 0.1871 | 0.2210 |
| cross_run | equal_utterance | A | all pairs | 0.1705 | 0.2370 |
| cross_run | equal_utterance | B | all pairs | 0.2459 | 0.3320 |
| cross_run | equal_utterance | Dthin | all pairs | 0.2108 | 0.2340 |
| cross_run | equal_utterance | P | all pairs | 0.1842 | 0.2143 |
| nearest_fixed_pool | equal_length | A | A_s0 | 0.1318 | 0.1189 |
| nearest_fixed_pool | equal_length | A | A_s1 | 0.1301 | 0.0948 |
| nearest_fixed_pool | equal_length | A | A_s2 | 0.1589 | 0.1233 |
| nearest_fixed_pool | equal_length | B | B_s0 | 0.1375 | 0.0988 |
| nearest_fixed_pool | equal_length | B | B_s1 | 0.1386 | 0.1970 |
| nearest_fixed_pool | equal_length | B | B_s2 | 0.1766 | 0.0806 |
| nearest_fixed_pool | equal_length | Dthin | Dthin_s0 | 0.1888 | 0.1030 |
| nearest_fixed_pool | equal_length | Dthin | Dthin_s1 | 0.2029 | 0.1766 |
| nearest_fixed_pool | equal_length | Dthin | Dthin_s2 | 0.1604 | 0.1233 |
| nearest_fixed_pool | equal_length | P | P_s0 | 0.1758 | 0.1878 |
| nearest_fixed_pool | equal_length | P | P_s1 | 0.2063 | 0.1662 |
| nearest_fixed_pool | equal_length | P | P_s2 | 0.1566 | 0.1510 |
| nearest_fixed_pool | equal_utterance | A | A_s0 | 0.1051 | 0.0997 |
| nearest_fixed_pool | equal_utterance | A | A_s1 | 0.0882 | 0.0638 |
| nearest_fixed_pool | equal_utterance | A | A_s2 | 0.1133 | 0.0931 |
| nearest_fixed_pool | equal_utterance | B | B_s0 | 0.1085 | 0.0685 |
| nearest_fixed_pool | equal_utterance | B | B_s1 | 0.1121 | 0.1488 |
| nearest_fixed_pool | equal_utterance | B | B_s2 | 0.1292 | 0.0606 |
| nearest_fixed_pool | equal_utterance | Dthin | Dthin_s0 | 0.1598 | 0.0862 |
| nearest_fixed_pool | equal_utterance | Dthin | Dthin_s1 | 0.1825 | 0.1698 |
| nearest_fixed_pool | equal_utterance | Dthin | Dthin_s2 | 0.1401 | 0.1085 |
| nearest_fixed_pool | equal_utterance | P | P_s0 | 0.1430 | 0.1478 |
| nearest_fixed_pool | equal_utterance | P | P_s1 | 0.1589 | 0.1296 |
| nearest_fixed_pool | equal_utterance | P | P_s2 | 0.1183 | 0.1141 |
| nearest_raw | equal_length | A | A_s0 | 0.1174 | 0.0760 |
| nearest_raw | equal_length | A | A_s1 | 0.1142 | 0.0636 |
| nearest_raw | equal_length | A | A_s2 | 0.1416 | 0.0849 |
| nearest_raw | equal_length | B | B_s0 | 0.1241 | 0.0693 |
| nearest_raw | equal_length | B | B_s1 | 0.1271 | 0.1456 |
| nearest_raw | equal_length | B | B_s2 | 0.1586 | 0.0560 |
| nearest_raw | equal_length | Dthin | Dthin_s0 | 0.1638 | 0.0701 |
| nearest_raw | equal_length | Dthin | Dthin_s1 | 0.1748 | 0.1152 |
| nearest_raw | equal_length | Dthin | Dthin_s2 | 0.1406 | 0.0817 |
| nearest_raw | equal_length | P | P_s0 | 0.1560 | 0.1402 |
| nearest_raw | equal_length | P | P_s1 | 0.1828 | 0.1166 |
| nearest_raw | equal_length | P | P_s2 | 0.1428 | 0.1130 |
| nearest_raw | equal_utterance | A | A_s0 | 0.0937 | 0.0653 |
| nearest_raw | equal_utterance | A | A_s1 | 0.0765 | 0.0445 |
| nearest_raw | equal_utterance | A | A_s2 | 0.1005 | 0.0648 |
| nearest_raw | equal_utterance | B | B_s0 | 0.0976 | 0.0491 |
| nearest_raw | equal_utterance | B | B_s1 | 0.1011 | 0.1088 |
| nearest_raw | equal_utterance | B | B_s2 | 0.1176 | 0.0438 |
| nearest_raw | equal_utterance | Dthin | Dthin_s0 | 0.1378 | 0.0603 |
| nearest_raw | equal_utterance | Dthin | Dthin_s1 | 0.1546 | 0.1107 |
| nearest_raw | equal_utterance | Dthin | Dthin_s2 | 0.1229 | 0.0697 |
| nearest_raw | equal_utterance | P | P_s0 | 0.1269 | 0.1108 |
| nearest_raw | equal_utterance | P | P_s1 | 0.1391 | 0.0903 |
| nearest_raw | equal_utterance | P | P_s2 | 0.1073 | 0.0861 |
| new_words_per_message | equal_length | A | A_s0 | 6.0235 | 0.9294 |
| new_words_per_message | equal_length | A | A_s1 | 4.5647 | 0.6412 |
| new_words_per_message | equal_length | A | A_s2 | 5.0588 | 0.9118 |
| new_words_per_message | equal_length | B | B_s0 | 5.8294 | 0.7882 |
| new_words_per_message | equal_length | B | B_s1 | 6.4471 | 2.7235 |
| new_words_per_message | equal_length | B | B_s2 | 5.8765 | 1.0882 |
| new_words_per_message | equal_length | Dthin | Dthin_s0 | 6.1706 | 1.0824 |
| new_words_per_message | equal_length | Dthin | Dthin_s1 | 8.4765 | 1.0235 |
| new_words_per_message | equal_length | Dthin | Dthin_s2 | 5.6824 | 1.4882 |
| new_words_per_message | equal_length | P | P_s0 | 6.4882 | 2.3059 |
| new_words_per_message | equal_length | P | P_s1 | 6.3471 | 1.4765 |
| new_words_per_message | equal_length | P | P_s2 | 5.3882 | 1.8529 |
| new_words_per_message | equal_utterance | A | A_s0 | 7.9588 | 0.9765 |
| new_words_per_message | equal_utterance | A | A_s1 | 5.5824 | 0.7824 |
| new_words_per_message | equal_utterance | A | A_s2 | 6.1706 | 1.0118 |
| new_words_per_message | equal_utterance | B | B_s0 | 7.5588 | 0.8706 |
| new_words_per_message | equal_utterance | B | B_s1 | 9.1235 | 3.3824 |
| new_words_per_message | equal_utterance | B | B_s2 | 7.1882 | 1.1882 |
| new_words_per_message | equal_utterance | Dthin | Dthin_s0 | 8.5000 | 1.3941 |
| new_words_per_message | equal_utterance | Dthin | Dthin_s1 | 11.4235 | 0.9353 |
| new_words_per_message | equal_utterance | Dthin | Dthin_s2 | 7.4765 | 2.1824 |
| new_words_per_message | equal_utterance | P | P_s0 | 8.9176 | 2.8059 |
| new_words_per_message | equal_utterance | P | P_s1 | 7.8529 | 1.8588 |
| new_words_per_message | equal_utterance | P | P_s2 | 6.9059 | 2.2765 |
| repeated_4grams | equal_length | A | A_s0 | 0.0465 | 0.1969 |
| repeated_4grams | equal_length | A | A_s1 | 0.0666 | 0.3156 |
| repeated_4grams | equal_length | A | A_s2 | 0.0388 | 0.1724 |
| repeated_4grams | equal_length | B | B_s0 | 0.0168 | 0.2035 |
| repeated_4grams | equal_length | B | B_s1 | 0.0117 | 0.0348 |
| repeated_4grams | equal_length | B | B_s2 | 0.0243 | 0.1889 |
| repeated_4grams | equal_length | Dthin | Dthin_s0 | 0.0424 | 0.4519 |
| repeated_4grams | equal_length | Dthin | Dthin_s1 | 0.0667 | 0.3482 |
| repeated_4grams | equal_length | Dthin | Dthin_s2 | 0.0909 | 0.3438 |
| repeated_4grams | equal_length | P | P_s0 | 0.0147 | 0.0374 |
| repeated_4grams | equal_length | P | P_s1 | 0.0148 | 0.0793 |
| repeated_4grams | equal_length | P | P_s2 | 0.0203 | 0.0901 |
| repeated_4grams | equal_utterance | A | A_s0 | 0.0349 | 0.1989 |
| repeated_4grams | equal_utterance | A | A_s1 | 0.0827 | 0.3611 |
| repeated_4grams | equal_utterance | A | A_s2 | 0.0385 | 0.2030 |
| repeated_4grams | equal_utterance | B | B_s0 | 0.0271 | 0.2879 |
| repeated_4grams | equal_utterance | B | B_s1 | 0.0162 | 0.0525 |
| repeated_4grams | equal_utterance | B | B_s2 | 0.0425 | 0.1968 |
| repeated_4grams | equal_utterance | Dthin | Dthin_s0 | 0.0334 | 0.3871 |
| repeated_4grams | equal_utterance | Dthin | Dthin_s1 | 0.0442 | 0.3063 |
| repeated_4grams | equal_utterance | Dthin | Dthin_s2 | 0.0653 | 0.2886 |
| repeated_4grams | equal_utterance | P | P_s0 | 0.0153 | 0.0446 |
| repeated_4grams | equal_utterance | P | P_s1 | 0.0299 | 0.1188 |
| repeated_4grams | equal_utterance | P | P_s2 | 0.0297 | 0.1259 |
| taken_up | equal_length | A | A_s0 | 0.2280 | 0.1608 |
| taken_up | equal_length | A | A_s1 | 0.2326 | 0.0801 |
| taken_up | equal_length | A | A_s2 | 0.2276 | 0.0502 |
| taken_up | equal_length | B | B_s0 | 0.1991 | 0.0576 |
| taken_up | equal_length | B | B_s1 | 0.2011 | 0.1155 |
| taken_up | equal_length | B | B_s2 | 0.2666 | 0.0628 |
| taken_up | equal_length | Dthin | Dthin_s0 | 0.2226 | 0.1848 |
| taken_up | equal_length | Dthin | Dthin_s1 | 0.2541 | 0.1265 |
| taken_up | equal_length | Dthin | Dthin_s2 | 0.1744 | 0.0983 |
| taken_up | equal_length | P | P_s0 | 0.1849 | 0.0719 |
| taken_up | equal_length | P | P_s1 | 0.1940 | 0.0493 |
| taken_up | equal_length | P | P_s2 | 0.1886 | 0.1234 |
| taken_up | equal_utterance | A | A_s0 | 0.2295 | 0.1872 |
| taken_up | equal_utterance | A | A_s1 | 0.2603 | 0.0781 |
| taken_up | equal_utterance | A | A_s2 | 0.2341 | 0.0828 |
| taken_up | equal_utterance | B | B_s0 | 0.2198 | 0.1228 |
| taken_up | equal_utterance | B | B_s1 | 0.2189 | 0.1105 |
| taken_up | equal_utterance | B | B_s2 | 0.2607 | 0.0970 |
| taken_up | equal_utterance | Dthin | Dthin_s0 | 0.2325 | 0.1568 |
| taken_up | equal_utterance | Dthin | Dthin_s1 | 0.2772 | 0.1015 |
| taken_up | equal_utterance | Dthin | Dthin_s2 | 0.1829 | 0.0951 |
| taken_up | equal_utterance | P | P_s0 | 0.1876 | 0.0545 |
| taken_up | equal_utterance | P | P_s1 | 0.1958 | 0.0604 |
| taken_up | equal_utterance | P | P_s2 | 0.1866 | 0.0942 |
| to_first | equal_length | A | A_s0 | 0.1259 | 0.2970 |
| to_first | equal_length | A | A_s1 | 0.0946 | 0.1794 |
| to_first | equal_length | A | A_s2 | 0.0636 | 0.2770 |
| to_first | equal_length | B | B_s0 | 0.0927 | 0.2323 |
| to_first | equal_length | B | B_s1 | 0.1002 | 0.1846 |
| to_first | equal_length | B | B_s2 | 0.1653 | 0.1810 |
| to_first | equal_length | Dthin | Dthin_s0 | 0.0843 | 0.1370 |
| to_first | equal_length | Dthin | Dthin_s1 | 0.1778 | 0.2439 |
| to_first | equal_length | Dthin | Dthin_s2 | 0.0672 | 0.1236 |
| to_first | equal_length | P | P_s0 | 0.0398 | 0.0603 |
| to_first | equal_length | P | P_s1 | 0.0821 | 0.1025 |
| to_first | equal_length | P | P_s2 | 0.0769 | 0.1453 |
| to_first | equal_utterance | A | A_s0 | 0.1155 | 0.3040 |
| to_first | equal_utterance | A | A_s1 | 0.0782 | 0.1679 |
| to_first | equal_utterance | A | A_s2 | 0.0606 | 0.2805 |
| to_first | equal_utterance | B | B_s0 | 0.0767 | 0.2070 |
| to_first | equal_utterance | B | B_s1 | 0.0936 | 0.1716 |
| to_first | equal_utterance | B | B_s2 | 0.1496 | 0.1713 |
| to_first | equal_utterance | Dthin | Dthin_s0 | 0.0785 | 0.1188 |
| to_first | equal_utterance | Dthin | Dthin_s1 | 0.1637 | 0.2198 |
| to_first | equal_utterance | Dthin | Dthin_s2 | 0.0584 | 0.0954 |
| to_first | equal_utterance | P | P_s0 | 0.0358 | 0.0530 |
| to_first | equal_utterance | P | P_s1 | 0.0761 | 0.0941 |
| to_first | equal_utterance | P | P_s2 | 0.0774 | 0.1478 |
| to_previous | equal_length | A | A_s0 | 0.0329 | 0.0198 |
| to_previous | equal_length | A | A_s1 | 0.0199 | 0.0139 |
| to_previous | equal_length | A | A_s2 | 0.0222 | 0.0251 |
| to_previous | equal_length | B | B_s0 | 0.0269 | 0.0123 |
| to_previous | equal_length | B | B_s1 | 0.0320 | 0.0440 |
| to_previous | equal_length | B | B_s2 | 0.0406 | 0.0134 |
| to_previous | equal_length | Dthin | Dthin_s0 | 0.0687 | 0.0437 |
| to_previous | equal_length | Dthin | Dthin_s1 | 0.0830 | 0.0512 |
| to_previous | equal_length | Dthin | Dthin_s2 | 0.0433 | 0.0244 |
| to_previous | equal_length | P | P_s0 | 0.0326 | 0.0339 |
| to_previous | equal_length | P | P_s1 | 0.0402 | 0.0323 |
| to_previous | equal_length | P | P_s2 | 0.0351 | 0.0310 |
| to_previous | equal_utterance | A | A_s0 | 0.0254 | 0.0180 |
| to_previous | equal_utterance | A | A_s1 | 0.0164 | 0.0079 |
| to_previous | equal_utterance | A | A_s2 | 0.0198 | 0.0167 |
| to_previous | equal_utterance | B | B_s0 | 0.0178 | 0.0071 |
| to_previous | equal_utterance | B | B_s1 | 0.0248 | 0.0263 |
| to_previous | equal_utterance | B | B_s2 | 0.0337 | 0.0089 |
| to_previous | equal_utterance | Dthin | Dthin_s0 | 0.0599 | 0.0315 |
| to_previous | equal_utterance | Dthin | Dthin_s1 | 0.0725 | 0.0578 |
| to_previous | equal_utterance | Dthin | Dthin_s2 | 0.0283 | 0.0194 |
| to_previous | equal_utterance | P | P_s0 | 0.0229 | 0.0251 |
| to_previous | equal_utterance | P | P_s1 | 0.0277 | 0.0220 |
| to_previous | equal_utterance | P | P_s2 | 0.0239 | 0.0216 |
| vendi | equal_length | A | A_s0 | 2.9691 | 2.7644 |
| vendi | equal_length | A | A_s1 | 3.0719 | 2.7084 |
| vendi | equal_length | A | A_s2 | 3.7105 | 2.9027 |
| vendi | equal_length | B | B_s0 | 2.9299 | 2.4912 |
| vendi | equal_length | B | B_s1 | 3.0005 | 3.9001 |
| vendi | equal_length | B | B_s2 | 3.8642 | 2.0144 |
| vendi | equal_length | Dthin | Dthin_s0 | 3.6787 | 2.3946 |
| vendi | equal_length | Dthin | Dthin_s1 | 4.6678 | 4.1732 |
| vendi | equal_length | Dthin | Dthin_s2 | 3.7811 | 2.9568 |
| vendi | equal_length | P | P_s0 | 4.0444 | 4.1754 |
| vendi | equal_length | P | P_s1 | 4.6015 | 3.7525 |
| vendi | equal_length | P | P_s2 | 3.2722 | 3.2800 |
| vendi | equal_utterance | A | A_s0 | 2.4145 | 2.3384 |
| vendi | equal_utterance | A | A_s1 | 2.2239 | 2.0260 |
| vendi | equal_utterance | A | A_s2 | 2.6792 | 2.3456 |
| vendi | equal_utterance | B | B_s0 | 2.4457 | 1.8761 |
| vendi | equal_utterance | B | B_s1 | 2.4632 | 2.9388 |
| vendi | equal_utterance | B | B_s2 | 2.8013 | 1.7339 |
| vendi | equal_utterance | Dthin | Dthin_s0 | 3.0698 | 2.1313 |
| vendi | equal_utterance | Dthin | Dthin_s1 | 4.1708 | 3.9845 |
| vendi | equal_utterance | Dthin | Dthin_s2 | 3.2887 | 2.7067 |
| vendi | equal_utterance | P | P_s0 | 3.2285 | 3.1929 |
| vendi | equal_utterance | P | P_s1 | 3.6124 | 3.0275 |
| vendi | equal_utterance | P | P_s2 | 2.5535 | 2.5728 |
| vocabulary | equal_length | A | A_s0 | 1505.4000 | 2402.2000 |
| vocabulary | equal_length | A | A_s1 | 1217.0000 | 1843.4000 |
| vocabulary | equal_length | A | A_s2 | 1274.4000 | 2144.8000 |
| vocabulary | equal_length | B | B_s0 | 1465.0000 | 2329.0000 |
| vocabulary | equal_length | B | B_s1 | 1535.8000 | 3279.8000 |
| vocabulary | equal_length | B | B_s2 | 1574.4000 | 2535.0000 |
| vocabulary | equal_length | Dthin | Dthin_s0 | 1487.0000 | 2324.4000 |
| vocabulary | equal_length | Dthin | Dthin_s1 | 1911.2000 | 3184.8000 |
| vocabulary | equal_length | Dthin | Dthin_s2 | 1501.2000 | 2405.6000 |
| vocabulary | equal_length | P | P_s0 | 1530.2000 | 2983.8000 |
| vocabulary | equal_length | P | P_s1 | 1607.0000 | 2703.6000 |
| vocabulary | equal_length | P | P_s2 | 1427.6000 | 2605.2000 |
| vocabulary | equal_utterance | A | A_s0 | 2151.6000 | 3250.4000 |
| vocabulary | equal_utterance | A | A_s1 | 1664.8000 | 2411.4000 |
| vocabulary | equal_utterance | A | A_s2 | 1783.2000 | 2809.6000 |
| vocabulary | equal_utterance | B | B_s0 | 2107.4000 | 3112.4000 |
| vocabulary | equal_utterance | B | B_s1 | 2307.4000 | 4596.8000 |
| vocabulary | equal_utterance | B | B_s2 | 2275.8000 | 3316.8000 |
| vocabulary | equal_utterance | Dthin | Dthin_s0 | 2056.0000 | 3245.0000 |
| vocabulary | equal_utterance | Dthin | Dthin_s1 | 2599.8000 | 4136.4000 |
| vocabulary | equal_utterance | Dthin | Dthin_s2 | 2090.2000 | 3304.0000 |
| vocabulary | equal_utterance | P | P_s0 | 2295.4000 | 4138.2000 |
| vocabulary | equal_utterance | P | P_s1 | 2301.6000 | 3582.8000 |
| vocabulary | equal_utterance | P | P_s2 | 2082.0000 | 3552.6000 |

### Regression against the reference arm (95% intervals)

| view | measure/span | arm | ref | coef | low | high | p_holm | note |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | to_first/all | A | B | 0.0394 | -0.0189 | 0.0977 | 0.3301 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | Dthin | B | -0.0134 | -0.0929 | 0.0662 | 0.7187 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | P | B | -0.0648 | -0.1088 | -0.0208 | 0.0236 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | A | B | 0.0675 | -0.0198 | 0.1547 | 0.2336 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | Dthin | B | -0.0387 | -0.1186 | 0.0413 | 0.3099 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | P | B | -0.0850 | -0.1448 | -0.0252 | 0.0288 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | A | B | -0.0012 | -0.0084 | 0.0060 | 0.7166 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | Dthin | B | 0.0238 | -0.0020 | 0.0497 | 0.1352 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | P | B | 0.0068 | 0.0005 | 0.0131 | 0.1118 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | A | B | 0.0001 | -0.0137 | 0.0139 | 0.9883 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | Dthin | B | 0.0221 | -0.0036 | 0.0479 | 0.2549 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | P | B | 0.0088 | -0.0036 | 0.0212 | 0.2956 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | A | B | -0.0401 | -0.4392 | 0.3590 | 0.8290 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | Dthin | B | 0.6964 | -0.2593 | 1.6522 | 0.2741 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | P | B | 0.6402 | 0.0958 | 1.1845 | 0.0757 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | A | B | 0.0537 | -0.7350 | 0.8424 | 0.8835 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | Dthin | B | 0.7579 | -0.5749 | 2.0907 | 0.4734 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | P | B | 0.7481 | -0.0975 | 1.5938 | 0.2325 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | A | B | -0.0077 | -0.0384 | 0.0229 | 0.5910 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | Dthin | B | 0.0325 | -0.0205 | 0.0854 | 0.4079 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | P | B | 0.0343 | 0.0025 | 0.0662 | 0.1106 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | A | B | -0.0071 | -0.0676 | 0.0534 | 0.8335 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | Dthin | B | 0.0289 | -0.0464 | 0.1042 | 0.8335 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | P | B | 0.0379 | -0.0217 | 0.0975 | 0.5677 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | A | B | -0.0095 | -0.0333 | 0.0143 | 0.5782 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | Dthin | B | 0.0195 | -0.0190 | 0.0580 | 0.5782 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | P | B | 0.0260 | 0.0018 | 0.0501 | 0.1126 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | A | B | -0.0090 | -0.0529 | 0.0349 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | Dthin | B | 0.0130 | -0.0389 | 0.0649 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | P | B | 0.0285 | -0.0159 | 0.0729 | 0.5554 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | A | B | -591.5667 | -1209.6018 | 26.4685 | 0.1767 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | Dthin | B | -28.2667 | -733.7427 | 677.2094 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | P | B | 28.7000 | -504.0565 | 561.4565 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | A | B | -851.5333 | -1898.9884 | 195.9218 | 0.3033 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | Dthin | B | -113.5333 | -1206.0458 | 978.9792 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | P | B | 82.5333 | -921.1277 | 1086.1944 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | A | B | 0.0475 | -0.0538 | 0.1487 | 0.5897 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | Dthin | B | 0.0867 | -0.0060 | 0.1794 | 0.1920 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | P | B | -0.0394 | -0.1183 | 0.0395 | 0.5897 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | A | B | 0.0752 | -0.0985 | 0.2490 | 0.4805 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | Dthin | B | 0.1482 | -0.0016 | 0.2980 | 0.1564 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | P | B | -0.0827 | -0.2292 | 0.0639 | 0.4805 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | A | B | -1.3446 | -3.0056 | 0.3164 | 0.3072 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | Dthin | B | -0.1740 | -1.8588 | 1.5107 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | P | B | 0.1917 | -1.4270 | 1.8103 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | A | B | -0.8902 | -2.4754 | 0.6950 | 0.7266 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | Dthin | B | -0.3098 | -2.0484 | 1.4288 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | P | B | 0.5000 | -1.1712 | 2.1712 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | A | B | 0.0115 | -0.0175 | 0.0405 | 0.8023 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | Dthin | B | 0.0069 | -0.0209 | 0.0347 | 0.8023 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | P | B | -0.0317 | -0.0448 | -0.0187 | 0.0007 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | A | B | 0.0141 | -0.0832 | 0.1115 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | Dthin | B | -0.0038 | -0.0574 | 0.0497 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | P | B | -0.0403 | -0.0958 | 0.0152 | 0.4144 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | A | B | 0.0320 | -0.0208 | 0.0848 | 0.4180 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | Dthin | B | -0.0090 | -0.0926 | 0.0746 | 0.8168 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | P | B | -0.0736 | -0.1136 | -0.0336 | 0.0058 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | A | B | 0.0519 | -0.0279 | 0.1316 | 0.3604 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | Dthin | B | -0.0311 | -0.1140 | 0.0519 | 0.4272 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | P | B | -0.0966 | -0.1557 | -0.0374 | 0.0127 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | A | B | -0.0047 | -0.0135 | 0.0041 | 0.2626 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | Dthin | B | 0.0228 | -0.0012 | 0.0469 | 0.1217 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | P | B | 0.0093 | 0.0012 | 0.0175 | 0.0862 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | A | B | -0.0036 | -0.0254 | 0.0181 | 0.7212 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | Dthin | B | 0.0165 | -0.0097 | 0.0427 | 0.5759 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | P | B | 0.0092 | -0.0116 | 0.0300 | 0.7037 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | A | B | -0.0560 | -0.5251 | 0.4132 | 0.7978 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | Dthin | B | 0.4145 | -0.5401 | 1.3692 | 0.7195 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | P | B | 0.7947 | 0.1375 | 1.4519 | 0.0664 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | A | B | -0.0101 | -1.1478 | 1.1276 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | Dthin | B | 0.3729 | -1.1705 | 1.9164 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | P | B | 0.9340 | -0.3103 | 2.1784 | 0.3802 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | A | B | -0.0112 | -0.0439 | 0.0216 | 0.9361 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | Dthin | B | 0.0169 | -0.0337 | 0.0675 | 0.9361 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | P | B | 0.0387 | 0.0044 | 0.0731 | 0.0917 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | A | B | -0.0131 | -0.0875 | 0.0612 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | Dthin | B | 0.0088 | -0.0757 | 0.0933 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | P | B | 0.0429 | -0.0325 | 0.1182 | 0.7092 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | A | B | -0.0131 | -0.0411 | 0.0149 | 0.6498 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | Dthin | B | 0.0072 | -0.0317 | 0.0461 | 0.6923 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | P | B | 0.0306 | 0.0027 | 0.0585 | 0.1029 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | A | B | -0.0154 | -0.0726 | 0.0417 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | Dthin | B | -0.0013 | -0.0633 | 0.0607 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | P | B | 0.0330 | -0.0253 | 0.0913 | 0.7173 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | A | B | -374.9000 | -742.3891 | -7.4109 | 0.1388 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | Dthin | B | 23.4167 | -494.7098 | 541.5431 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | P | B | 14.9667 | -290.7541 | 320.6875 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | A | B | -584.4667 | -1245.9916 | 77.0583 | 0.2335 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | Dthin | B | -76.3333 | -872.6274 | 719.9607 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | P | B | 49.6000 | -570.7226 | 669.9226 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | A | B | 0.0632 | -0.0098 | 0.1362 | 0.1665 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | Dthin | B | 0.1546 | 0.0604 | 0.2488 | 0.0122 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | P | B | -0.0317 | -0.0865 | 0.0231 | 0.2293 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | A | B | 0.0859 | -0.0536 | 0.2254 | 0.3577 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | Dthin | B | 0.2389 | 0.1100 | 0.3679 | 0.0055 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | P | B | -0.0734 | -0.1860 | 0.0391 | 0.3577 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | A | B | -0.9309 | -2.0031 | 0.1414 | 0.2473 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | Dthin | B | -0.1309 | -1.3526 | 1.0908 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | P | B | 0.1245 | -0.8976 | 1.1466 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | A | B | -0.7059 | -1.9226 | 0.5108 | 0.6838 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | Dthin | B | -0.3353 | -1.5726 | 0.9020 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | P | B | 0.3451 | -0.9493 | 1.6395 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | A | B | 0.0197 | -0.0097 | 0.0491 | 0.4481 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | Dthin | B | 0.0226 | -0.0164 | 0.0616 | 0.4481 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | P | B | -0.0167 | -0.0405 | 0.0070 | 0.4481 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | A | B | 0.0131 | -0.0662 | 0.0925 | 1.0000 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | Dthin | B | 0.0434 | -0.0211 | 0.1078 | 0.4997 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | P | B | -0.0051 | -0.0720 | 0.0618 | 1.0000 | 3 runs per arm: supports no conclusion |

## openai_arms

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 5.338 | 51 | 7443 |
| equal_length | 5.441 | 51 | 7443 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A_s0 | A | 0.060 | 0.776 | 0.317 | levels off | low or falling | seen | not seen | 0.520 | 0.477 | 0.470 | -0.051 |
| equal_utterance | A_s1 | A | 0.003 | 0.744 | 0.228 | levels off | low or falling | seen | can't tell | 0.478 | 0.457 | 0.450 | -0.027 |
| equal_utterance | A_s2 | A | 0.051 | 0.801 | 0.327 | levels off | low or falling | seen | not seen | 0.500 | 0.461 | 0.449 | -0.051 |
| equal_utterance | B_s0 | B | 0.311 | 0.453 | 0.200 | still moving | low or falling | not seen | not seen | 0.437 | 0.407 | 0.403 | -0.033 |
| equal_utterance | B_s1 | B | 0.147 | 1.177 | 0.473 | unclear | low or falling | can't tell | not seen | 0.461 | 0.458 | 0.463 | 0.002 |
| equal_utterance | B_s2 | B | 0.003 | 0.337 | 0.176 | levels off | low or falling | seen | seen | 0.479 | 0.448 | 0.421 | -0.058 |
| equal_utterance | P_s0 | P | 0.434 | 0.999 | 0.516 | still moving | unclear | not seen | not seen | 0.489 | 0.487 | 0.499 | 0.010 |
| equal_utterance | P_s1 | P | 0.173 | 0.715 | 0.468 | unclear | low or falling | can't tell | can't tell | 0.476 | 0.456 | 0.452 | -0.024 |
| equal_utterance | P_s2 | P | 0.012 | 0.895 | 0.378 | levels off | low or falling | seen | not seen | 0.450 | 0.446 | 0.447 | -0.003 |
| equal_length | A_s0 | A | 0.056 | 0.760 | 0.312 | levels off | low or falling | seen | not seen | 0.522 | 0.475 | 0.471 | -0.050 |
| equal_length | A_s1 | A | 0.053 | 0.791 | 0.255 | levels off | low or falling | seen | not seen | 0.480 | 0.455 | 0.450 | -0.030 |
| equal_length | A_s2 | A | 0.059 | 0.793 | 0.338 | levels off | low or falling | seen | not seen | 0.496 | 0.465 | 0.449 | -0.046 |
| equal_length | B_s0 | B | 0.310 | 0.465 | 0.217 | still moving | low or falling | not seen | not seen | 0.437 | 0.405 | 0.405 | -0.032 |
| equal_length | B_s1 | B | 0.161 | 1.186 | 0.496 | unclear | low or falling | can't tell | not seen | 0.459 | 0.455 | 0.466 | 0.007 |
| equal_length | B_s2 | B | 0.030 | 0.320 | 0.173 | levels off | low or falling | seen | seen | 0.482 | 0.452 | 0.423 | -0.059 |
| equal_length | P_s0 | P | 0.507 | 1.002 | 0.531 | still moving | unclear | not seen | not seen | 0.490 | 0.489 | 0.500 | 0.010 |
| equal_length | P_s1 | P | 0.224 | 0.729 | 0.493 | still moving | low or falling | not seen | can't tell | 0.474 | 0.453 | 0.451 | -0.024 |
| equal_length | P_s2 | P | 0.002 | 0.905 | 0.394 | levels off | low or falling | seen | can't tell | 0.453 | 0.445 | 0.447 | -0.005 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A | all pairs | 0.1730 | 0.2348 |
| cross_run | equal_length | B | all pairs | 0.2467 | 0.3334 |
| cross_run | equal_length | P | all pairs | 0.1816 | 0.2109 |
| cross_run | equal_utterance | A | all pairs | 0.1697 | 0.2349 |
| cross_run | equal_utterance | B | all pairs | 0.2440 | 0.3279 |
| cross_run | equal_utterance | P | all pairs | 0.1824 | 0.2090 |
| nearest_fixed_pool | equal_length | A | A_s0 | 0.1044 | 0.0949 |
| nearest_fixed_pool | equal_length | A | A_s1 | 0.0883 | 0.0652 |
| nearest_fixed_pool | equal_length | A | A_s2 | 0.1145 | 0.0954 |
| nearest_fixed_pool | equal_length | B | B_s0 | 0.1123 | 0.0693 |
| nearest_fixed_pool | equal_length | B | B_s1 | 0.1136 | 0.1512 |
| nearest_fixed_pool | equal_length | B | B_s2 | 0.1259 | 0.0597 |
| nearest_fixed_pool | equal_length | P | P_s0 | 0.1397 | 0.1455 |
| nearest_fixed_pool | equal_length | P | P_s1 | 0.1504 | 0.1247 |
| nearest_fixed_pool | equal_length | P | P_s2 | 0.1168 | 0.1157 |
| nearest_fixed_pool | equal_utterance | A | A_s0 | 0.1031 | 0.0945 |
| nearest_fixed_pool | equal_utterance | A | A_s1 | 0.0839 | 0.0587 |
| nearest_fixed_pool | equal_utterance | A | A_s2 | 0.1100 | 0.0910 |
| nearest_fixed_pool | equal_utterance | B | B_s0 | 0.1038 | 0.0643 |
| nearest_fixed_pool | equal_utterance | B | B_s1 | 0.1080 | 0.1438 |
| nearest_fixed_pool | equal_utterance | B | B_s2 | 0.1218 | 0.0594 |
| nearest_fixed_pool | equal_utterance | P | P_s0 | 0.1353 | 0.1404 |
| nearest_fixed_pool | equal_utterance | P | P_s1 | 0.1429 | 0.1187 |
| nearest_fixed_pool | equal_utterance | P | P_s2 | 0.1122 | 0.1103 |
| nearest_raw | equal_length | A | A_s0 | 0.0945 | 0.0639 |
| nearest_raw | equal_length | A | A_s1 | 0.0776 | 0.0459 |
| nearest_raw | equal_length | A | A_s2 | 0.1013 | 0.0662 |
| nearest_raw | equal_length | B | B_s0 | 0.1015 | 0.0494 |
| nearest_raw | equal_length | B | B_s1 | 0.1039 | 0.1108 |
| nearest_raw | equal_length | B | B_s2 | 0.1146 | 0.0434 |
| nearest_raw | equal_length | P | P_s0 | 0.1244 | 0.1094 |
| nearest_raw | equal_length | P | P_s1 | 0.1328 | 0.0891 |
| nearest_raw | equal_length | P | P_s2 | 0.1061 | 0.0862 |
| nearest_raw | equal_utterance | A | A_s0 | 0.0930 | 0.0639 |
| nearest_raw | equal_utterance | A | A_s1 | 0.0743 | 0.0416 |
| nearest_raw | equal_utterance | A | A_s2 | 0.0980 | 0.0634 |
| nearest_raw | equal_utterance | B | B_s0 | 0.0942 | 0.0467 |
| nearest_raw | equal_utterance | B | B_s1 | 0.0980 | 0.1054 |
| nearest_raw | equal_utterance | B | B_s2 | 0.1113 | 0.0434 |
| nearest_raw | equal_utterance | P | P_s0 | 0.1209 | 0.1052 |
| nearest_raw | equal_utterance | P | P_s1 | 0.1255 | 0.0848 |
| nearest_raw | equal_utterance | P | P_s2 | 0.1020 | 0.0837 |
| new_words_per_message | equal_length | A | A_s0 | 5.8431 | 0.7490 |
| new_words_per_message | equal_length | A | A_s1 | 3.9020 | 0.5176 |
| new_words_per_message | equal_length | A | A_s2 | 4.4078 | 0.6627 |
| new_words_per_message | equal_length | B | B_s0 | 5.5176 | 0.6471 |
| new_words_per_message | equal_length | B | B_s1 | 6.8667 | 2.2314 |
| new_words_per_message | equal_length | B | B_s2 | 5.0510 | 0.8588 |
| new_words_per_message | equal_length | P | P_s0 | 6.3961 | 2.0667 |
| new_words_per_message | equal_length | P | P_s1 | 5.4118 | 1.3216 |
| new_words_per_message | equal_length | P | P_s2 | 4.9098 | 1.7333 |
| new_words_per_message | equal_utterance | A | A_s0 | 5.9294 | 0.7569 |
| new_words_per_message | equal_utterance | A | A_s1 | 4.0353 | 0.5216 |
| new_words_per_message | equal_utterance | A | A_s2 | 4.5451 | 0.6471 |
| new_words_per_message | equal_utterance | B | B_s0 | 5.7647 | 0.6196 |
| new_words_per_message | equal_utterance | B | B_s1 | 7.1608 | 2.4510 |
| new_words_per_message | equal_utterance | B | B_s2 | 5.0941 | 0.8314 |
| new_words_per_message | equal_utterance | P | P_s0 | 6.5804 | 2.1098 |
| new_words_per_message | equal_utterance | P | P_s1 | 5.5333 | 1.3255 |
| new_words_per_message | equal_utterance | P | P_s2 | 5.0745 | 1.7882 |
| repeated_4grams | equal_length | A | A_s0 | 0.0417 | 0.2220 |
| repeated_4grams | equal_length | A | A_s1 | 0.0992 | 0.4026 |
| repeated_4grams | equal_length | A | A_s2 | 0.0457 | 0.2295 |
| repeated_4grams | equal_length | B | B_s0 | 0.0333 | 0.3081 |
| repeated_4grams | equal_length | B | B_s1 | 0.0178 | 0.0589 |
| repeated_4grams | equal_length | B | B_s2 | 0.0480 | 0.2236 |
| repeated_4grams | equal_length | P | P_s0 | 0.0217 | 0.0582 |
| repeated_4grams | equal_length | P | P_s1 | 0.0389 | 0.1421 |
| repeated_4grams | equal_length | P | P_s2 | 0.0362 | 0.1415 |
| repeated_4grams | equal_utterance | A | A_s0 | 0.0415 | 0.2234 |
| repeated_4grams | equal_utterance | A | A_s1 | 0.1013 | 0.4135 |
| repeated_4grams | equal_utterance | A | A_s2 | 0.0482 | 0.2383 |
| repeated_4grams | equal_utterance | B | B_s0 | 0.0376 | 0.3273 |
| repeated_4grams | equal_utterance | B | B_s1 | 0.0211 | 0.0648 |
| repeated_4grams | equal_utterance | B | B_s2 | 0.0533 | 0.2263 |
| repeated_4grams | equal_utterance | P | P_s0 | 0.0220 | 0.0615 |
| repeated_4grams | equal_utterance | P | P_s1 | 0.0412 | 0.1484 |
| repeated_4grams | equal_utterance | P | P_s2 | 0.0396 | 0.1508 |
| taken_up | equal_length | A | A_s0 | 0.2551 | 0.1623 |
| taken_up | equal_length | A | A_s1 | 0.2680 | 0.0512 |
| taken_up | equal_length | A | A_s2 | 0.2570 | 0.0787 |
| taken_up | equal_length | B | B_s0 | 0.2158 | 0.1353 |
| taken_up | equal_length | B | B_s1 | 0.2177 | 0.1038 |
| taken_up | equal_length | B | B_s2 | 0.2951 | 0.0938 |
| taken_up | equal_length | P | P_s0 | 0.1910 | 0.0608 |
| taken_up | equal_length | P | P_s1 | 0.2074 | 0.0436 |
| taken_up | equal_length | P | P_s2 | 0.2042 | 0.0893 |
| taken_up | equal_utterance | A | A_s0 | 0.2511 | 0.1582 |
| taken_up | equal_utterance | A | A_s1 | 0.2687 | 0.0780 |
| taken_up | equal_utterance | A | A_s2 | 0.2583 | 0.0832 |
| taken_up | equal_utterance | B | B_s0 | 0.2226 | 0.1339 |
| taken_up | equal_utterance | B | B_s1 | 0.2174 | 0.1103 |
| taken_up | equal_utterance | B | B_s2 | 0.2934 | 0.0991 |
| taken_up | equal_utterance | P | P_s0 | 0.1827 | 0.0589 |
| taken_up | equal_utterance | P | P_s1 | 0.2136 | 0.0402 |
| taken_up | equal_utterance | P | P_s2 | 0.2140 | 0.0798 |
| to_first | equal_length | A | A_s0 | 0.1017 | 0.2980 |
| to_first | equal_length | A | A_s1 | 0.0820 | 0.1674 |
| to_first | equal_length | A | A_s2 | 0.0746 | 0.2935 |
| to_first | equal_length | B | B_s0 | 0.0691 | 0.2011 |
| to_first | equal_length | B | B_s1 | 0.0843 | 0.1645 |
| to_first | equal_length | B | B_s2 | 0.1388 | 0.1641 |
| to_first | equal_length | P | P_s0 | 0.0272 | 0.0488 |
| to_first | equal_length | P | P_s1 | 0.0651 | 0.0825 |
| to_first | equal_length | P | P_s2 | 0.0758 | 0.1512 |
| to_first | equal_utterance | A | A_s0 | 0.1089 | 0.3019 |
| to_first | equal_utterance | A | A_s1 | 0.0818 | 0.1616 |
| to_first | equal_utterance | A | A_s2 | 0.0683 | 0.2826 |
| to_first | equal_utterance | B | B_s0 | 0.0695 | 0.2052 |
| to_first | equal_utterance | B | B_s1 | 0.0819 | 0.1574 |
| to_first | equal_utterance | B | B_s2 | 0.1441 | 0.1607 |
| to_first | equal_utterance | P | P_s0 | 0.0261 | 0.0462 |
| to_first | equal_utterance | P | P_s1 | 0.0643 | 0.0790 |
| to_first | equal_utterance | P | P_s2 | 0.0702 | 0.1443 |
| to_previous | equal_length | A | A_s0 | 0.0218 | 0.0131 |
| to_previous | equal_length | A | A_s1 | 0.0172 | 0.0050 |
| to_previous | equal_length | A | A_s2 | 0.0184 | 0.0140 |
| to_previous | equal_length | B | B_s0 | 0.0177 | 0.0056 |
| to_previous | equal_length | B | B_s1 | 0.0199 | 0.0226 |
| to_previous | equal_length | B | B_s2 | 0.0257 | 0.0067 |
| to_previous | equal_length | P | P_s0 | 0.0168 | 0.0203 |
| to_previous | equal_length | P | P_s1 | 0.0201 | 0.0164 |
| to_previous | equal_length | P | P_s2 | 0.0184 | 0.0171 |
| to_previous | equal_utterance | A | A_s0 | 0.0214 | 0.0130 |
| to_previous | equal_utterance | A | A_s1 | 0.0163 | 0.0043 |
| to_previous | equal_utterance | A | A_s2 | 0.0166 | 0.0134 |
| to_previous | equal_utterance | B | B_s0 | 0.0158 | 0.0049 |
| to_previous | equal_utterance | B | B_s1 | 0.0188 | 0.0199 |
| to_previous | equal_utterance | B | B_s2 | 0.0260 | 0.0061 |
| to_previous | equal_utterance | P | P_s0 | 0.0149 | 0.0191 |
| to_previous | equal_utterance | P | P_s1 | 0.0194 | 0.0145 |
| to_previous | equal_utterance | P | P_s2 | 0.0162 | 0.0164 |
| vendi | equal_length | A | A_s0 | 2.5186 | 2.3862 |
| vendi | equal_length | A | A_s1 | 2.3205 | 2.1335 |
| vendi | equal_length | A | A_s2 | 2.8671 | 2.5020 |
| vendi | equal_length | B | B_s0 | 2.6895 | 1.9620 |
| vendi | equal_length | B | B_s1 | 2.5831 | 3.2033 |
| vendi | equal_length | B | B_s2 | 2.9261 | 1.7689 |
| vendi | equal_length | P | P_s0 | 3.3812 | 3.3564 |
| vendi | equal_length | P | P_s1 | 3.7111 | 3.1882 |
| vendi | equal_length | P | P_s2 | 2.6974 | 2.7495 |
| vendi | equal_utterance | A | A_s0 | 2.4954 | 2.3759 |
| vendi | equal_utterance | A | A_s1 | 2.2274 | 1.9906 |
| vendi | equal_utterance | A | A_s2 | 2.7554 | 2.4192 |
| vendi | equal_utterance | B | B_s0 | 2.5048 | 1.8693 |
| vendi | equal_utterance | B | B_s1 | 2.4989 | 3.0532 |
| vendi | equal_utterance | B | B_s2 | 2.8292 | 1.7653 |
| vendi | equal_utterance | P | P_s0 | 3.2759 | 3.2390 |
| vendi | equal_utterance | P | P_s1 | 3.5314 | 3.0282 |
| vendi | equal_utterance | P | P_s2 | 2.5897 | 2.6412 |
| vocabulary | equal_length | A | A_s0 | 2472.8000 | 3654.2000 |
| vocabulary | equal_length | A | A_s1 | 1891.2000 | 2640.6000 |
| vocabulary | equal_length | A | A_s2 | 2039.6000 | 3076.8000 |
| vocabulary | equal_length | B | B_s0 | 2358.6000 | 3463.2000 |
| vocabulary | equal_length | B | B_s1 | 2706.4000 | 5162.2000 |
| vocabulary | equal_length | B | B_s2 | 2577.0000 | 3706.0000 |
| vocabulary | equal_length | P | P_s0 | 2588.8000 | 4577.0000 |
| vocabulary | equal_length | P | P_s1 | 2569.8000 | 3906.8000 |
| vocabulary | equal_length | P | P_s2 | 2377.4000 | 3999.8000 |
| vocabulary | equal_utterance | A | A_s0 | 2537.6000 | 3721.0000 |
| vocabulary | equal_utterance | A | A_s1 | 1968.2000 | 2746.2000 |
| vocabulary | equal_utterance | A | A_s2 | 2121.0000 | 3185.4000 |
| vocabulary | equal_utterance | B | B_s0 | 2487.2000 | 3632.6000 |
| vocabulary | equal_utterance | B | B_s1 | 2819.4000 | 5420.2000 |
| vocabulary | equal_utterance | B | B_s2 | 2687.0000 | 3788.8000 |
| vocabulary | equal_utterance | P | P_s0 | 2710.6000 | 4762.0000 |
| vocabulary | equal_utterance | P | P_s1 | 2702.4000 | 4068.8000 |
| vocabulary | equal_utterance | P | P_s2 | 2504.2000 | 4162.4000 |

### Regression against the reference arm (95% intervals)

| view | measure/span | arm | ref | coef | low | high | p_holm | note |
|---|---|---|---|---|---|---|---|---|
| equal_utterance | to_first/all | A | B | 0.0495 | -0.0147 | 0.1137 | 0.1133 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/all | P | B | -0.0641 | -0.1152 | -0.0129 | 0.0405 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | A | B | 0.0742 | -0.0258 | 0.1742 | 0.1253 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_first/last5 | P | B | -0.0846 | -0.1549 | -0.0144 | 0.0479 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | A | B | -0.0004 | -0.0063 | 0.0055 | 0.8877 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/all | P | B | 0.0042 | -0.0006 | 0.0089 | 0.1562 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | A | B | -0.0001 | -0.0122 | 0.0120 | 0.9853 | 3 runs per arm: supports no conclusion |
| equal_utterance | to_previous/last5 | P | B | 0.0063 | -0.0044 | 0.0170 | 0.4172 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | A | B | -0.0411 | -0.5106 | 0.4284 | 0.8451 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/all | P | B | 0.6386 | 0.0558 | 1.2213 | 0.0709 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | A | B | 0.0327 | -0.9020 | 0.9673 | 0.9377 | 3 runs per arm: supports no conclusion |
| equal_utterance | vendi/last5 | P | B | 0.7402 | -0.2238 | 1.7043 | 0.2292 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | A | B | -0.0079 | -0.0411 | 0.0253 | 0.5974 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/all | P | B | 0.0307 | -0.0020 | 0.0634 | 0.1247 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | A | B | -0.0078 | -0.0715 | 0.0559 | 0.7852 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_fixed_pool/last5 | P | B | 0.0339 | -0.0279 | 0.0958 | 0.4828 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | A | B | -0.0092 | -0.0345 | 0.0162 | 0.4294 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/all | P | B | 0.0234 | -0.0015 | 0.0484 | 0.1247 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | A | B | -0.0089 | -0.0549 | 0.0372 | 0.6685 | 3 runs per arm: supports no conclusion |
| equal_utterance | nearest_raw/last5 | P | B | 0.0261 | -0.0197 | 0.0719 | 0.4515 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | A | B | -743.7167 | -1576.5987 | 89.1653 | 0.1469 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/all | P | B | -4.5667 | -728.0578 | 718.9244 | 0.9887 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | A | B | -1063.0000 | -2432.5838 | 306.5838 | 0.2225 | 3 runs per arm: supports no conclusion |
| equal_utterance | vocabulary/last5 | P | B | 50.5333 | -1263.4883 | 1364.5550 | 0.9315 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | A | B | 0.0546 | -0.0721 | 0.1813 | 0.6915 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/all | P | B | -0.0427 | -0.1409 | 0.0555 | 0.6915 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | A | B | 0.0856 | -0.1246 | 0.2958 | 0.5858 | 3 runs per arm: supports no conclusion |
| equal_utterance | repeated_4grams/last5 | P | B | -0.0859 | -0.2619 | 0.0901 | 0.5858 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | A | B | -1.1101 | -2.5558 | 0.3355 | 0.2291 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/all | P | B | 0.1078 | -1.3007 | 1.5164 | 0.8642 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | A | B | -0.6588 | -1.9103 | 0.5927 | 0.5188 | 3 runs per arm: supports no conclusion |
| equal_utterance | new_words_per_message/last5 | P | B | 0.4405 | -0.8952 | 1.7763 | 0.5188 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | A | B | 0.0114 | -0.0094 | 0.0322 | 0.2423 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/all | P | B | -0.0405 | -0.0527 | -0.0283 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | A | B | -0.0076 | -0.0853 | 0.0701 | 0.8276 | 3 runs per arm: supports no conclusion |
| equal_utterance | taken_up/last5 | P | B | -0.0587 | -0.1095 | -0.0078 | 0.0577 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | A | B | 0.0512 | -0.0103 | 0.1127 | 0.0911 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/all | P | B | -0.0615 | -0.1140 | -0.0091 | 0.0538 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | A | B | 0.0764 | -0.0193 | 0.1721 | 0.1030 | 3 runs per arm: supports no conclusion |
| equal_length | to_first/last5 | P | B | -0.0824 | -0.1523 | -0.0125 | 0.0526 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | A | B | -0.0010 | -0.0072 | 0.0052 | 0.7125 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/all | P | B | 0.0042 | -0.0013 | 0.0096 | 0.2352 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | A | B | -0.0009 | -0.0142 | 0.0124 | 0.8762 | 3 runs per arm: supports no conclusion |
| equal_length | to_previous/last5 | P | B | 0.0063 | -0.0058 | 0.0184 | 0.5241 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | A | B | -0.0635 | -0.5391 | 0.4121 | 0.7662 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/all | P | B | 0.6690 | 0.0474 | 1.2905 | 0.0760 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | A | B | 0.0292 | -0.9645 | 1.0228 | 0.9477 | 3 runs per arm: supports no conclusion |
| equal_length | vendi/last5 | P | B | 0.7866 | -0.2544 | 1.8277 | 0.2392 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | A | B | -0.0092 | -0.0426 | 0.0242 | 0.5437 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/all | P | B | 0.0313 | -0.0024 | 0.0649 | 0.1287 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | A | B | -0.0082 | -0.0742 | 0.0577 | 0.7805 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_fixed_pool/last5 | P | B | 0.0352 | -0.0301 | 0.1004 | 0.4978 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | A | B | -0.0103 | -0.0362 | 0.0156 | 0.3861 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/all | P | B | 0.0239 | -0.0021 | 0.0499 | 0.1342 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | A | B | -0.0092 | -0.0575 | 0.0391 | 0.6710 | 3 runs per arm: supports no conclusion |
| equal_length | nearest_raw/last5 | P | B | 0.0270 | -0.0218 | 0.0759 | 0.4763 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | A | B | -685.4167 | -1499.5248 | 128.6915 | 0.1763 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/all | P | B | -9.8500 | -695.8406 | 676.1406 | 0.9744 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | A | B | -986.6000 | -2289.5370 | 316.3370 | 0.2379 | 3 runs per arm: supports no conclusion |
| equal_length | vocabulary/last5 | P | B | 50.7333 | -1175.0915 | 1276.5581 | 0.9263 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | A | B | 0.0585 | -0.0622 | 0.1792 | 0.5926 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/all | P | B | -0.0391 | -0.1318 | 0.0535 | 0.5926 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | A | B | 0.0878 | -0.1141 | 0.2898 | 0.5771 | 3 runs per arm: supports no conclusion |
| equal_length | repeated_4grams/last5 | P | B | -0.0829 | -0.2512 | 0.0853 | 0.5771 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | A | B | -1.0294 | -2.3940 | 0.3352 | 0.2402 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/all | P | B | 0.1098 | -1.1960 | 1.4156 | 0.8511 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | A | B | -0.6026 | -1.6796 | 0.4743 | 0.4660 | 3 runs per arm: supports no conclusion |
| equal_length | new_words_per_message/last5 | P | B | 0.4614 | -0.7018 | 1.6247 | 0.4660 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | A | B | 0.0103 | -0.0199 | 0.0406 | 0.4533 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/all | P | B | -0.0407 | -0.0527 | -0.0286 | 0.0001 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | A | B | -0.0150 | -0.1099 | 0.0799 | 0.7249 | 3 runs per arm: supports no conclusion |
| equal_length | taken_up/last5 | P | B | -0.0512 | -0.1046 | 0.0022 | 0.1163 | 3 runs per arm: supports no conclusion |

## openai_no_topic

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 4.249 | 71 | 10928 |
| equal_length | 4.312 | 71 | 10928 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A0_s0 | A0 | 0.106 | 0.694 | 0.386 | unclear | low or falling | can't tell | not seen | 0.460 | 0.478 | 0.458 | -0.003 |
| equal_utterance | A0_s1 | A0 | 0.288 | 0.655 | 0.374 | still moving | low or falling | not seen | not seen | 0.476 | 0.469 | 0.457 | -0.019 |
| equal_utterance | A0_s2 | A0 | 0.109 | 0.813 | 0.536 | unclear | unclear | can't tell | seen | 0.482 | 0.467 | 0.465 | -0.017 |
| equal_length | A0_s0 | A0 | 0.093 | 0.711 | 0.398 | levels off | low or falling | seen | not seen | 0.461 | 0.478 | 0.458 | -0.002 |
| equal_length | A0_s1 | A0 | 0.326 | 0.651 | 0.379 | still moving | low or falling | not seen | not seen | 0.476 | 0.470 | 0.455 | -0.022 |
| equal_length | A0_s2 | A0 | 0.106 | 0.793 | 0.528 | unclear | low or falling | can't tell | seen | 0.484 | 0.466 | 0.463 | -0.021 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A0 | all pairs | 0.1613 | 0.2835 |
| cross_run | equal_utterance | A0 | all pairs | 0.1617 | 0.2866 |
| nearest_fixed_pool | equal_length | A0 | A0_s0 | 0.1101 | 0.0873 |
| nearest_fixed_pool | equal_length | A0 | A0_s1 | 0.1060 | 0.0829 |
| nearest_fixed_pool | equal_length | A0 | A0_s2 | 0.1233 | 0.1172 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s0 | 0.1078 | 0.0839 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s1 | 0.1025 | 0.0804 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s2 | 0.1208 | 0.1169 |
| nearest_raw | equal_length | A0 | A0_s0 | 0.1016 | 0.0643 |
| nearest_raw | equal_length | A0 | A0_s1 | 0.0959 | 0.0585 |
| nearest_raw | equal_length | A0 | A0_s2 | 0.1117 | 0.0843 |
| nearest_raw | equal_utterance | A0 | A0_s0 | 0.0997 | 0.0622 |
| nearest_raw | equal_utterance | A0 | A0_s1 | 0.0926 | 0.0569 |
| nearest_raw | equal_utterance | A0 | A0_s2 | 0.1096 | 0.0843 |
| new_words_per_message | equal_length | A0 | A0_s0 | 4.4394 | 0.7155 |
| new_words_per_message | equal_length | A0 | A0_s1 | 4.3831 | 1.0338 |
| new_words_per_message | equal_length | A0 | A0_s2 | 5.0169 | 0.9746 |
| new_words_per_message | equal_utterance | A0 | A0_s0 | 4.5437 | 0.7183 |
| new_words_per_message | equal_utterance | A0 | A0_s1 | 4.5014 | 1.0507 |
| new_words_per_message | equal_utterance | A0 | A0_s2 | 5.0986 | 0.9493 |
| repeated_4grams | equal_length | A0 | A0_s0 | 0.0439 | 0.2519 |
| repeated_4grams | equal_length | A0 | A0_s1 | 0.0357 | 0.1341 |
| repeated_4grams | equal_length | A0 | A0_s2 | 0.0291 | 0.1641 |
| repeated_4grams | equal_utterance | A0 | A0_s0 | 0.0466 | 0.2573 |
| repeated_4grams | equal_utterance | A0 | A0_s1 | 0.0370 | 0.1390 |
| repeated_4grams | equal_utterance | A0 | A0_s2 | 0.0299 | 0.1659 |
| taken_up | equal_length | A0 | A0_s0 | 0.2410 | 0.0762 |
| taken_up | equal_length | A0 | A0_s1 | 0.2345 | 0.0451 |
| taken_up | equal_length | A0 | A0_s2 | 0.2603 | 0.1144 |
| taken_up | equal_utterance | A0 | A0_s0 | 0.2320 | 0.0760 |
| taken_up | equal_utterance | A0 | A0_s1 | 0.2343 | 0.0474 |
| taken_up | equal_utterance | A0 | A0_s2 | 0.2540 | 0.1082 |
| to_first | equal_length | A0 | A0_s0 | 0.0591 | 0.2536 |
| to_first | equal_length | A0 | A0_s1 | 0.0450 | 0.1342 |
| to_first | equal_length | A0 | A0_s2 | 0.0854 | 0.1498 |
| to_first | equal_utterance | A0 | A0_s0 | 0.0558 | 0.2563 |
| to_first | equal_utterance | A0 | A0_s1 | 0.0447 | 0.1312 |
| to_first | equal_utterance | A0 | A0_s2 | 0.0854 | 0.1509 |
| to_previous | equal_length | A0 | A0_s0 | 0.0114 | 0.0048 |
| to_previous | equal_length | A0 | A0_s1 | 0.0163 | 0.0081 |
| to_previous | equal_length | A0 | A0_s2 | 0.0147 | 0.0157 |
| to_previous | equal_utterance | A0 | A0_s0 | 0.0111 | 0.0045 |
| to_previous | equal_utterance | A0 | A0_s1 | 0.0158 | 0.0080 |
| to_previous | equal_utterance | A0 | A0_s2 | 0.0150 | 0.0166 |
| vendi | equal_length | A0 | A0_s0 | 2.6456 | 2.3190 |
| vendi | equal_length | A0 | A0_s1 | 2.7494 | 2.2555 |
| vendi | equal_length | A0 | A0_s2 | 2.9670 | 2.7491 |
| vendi | equal_utterance | A0 | A0_s0 | 2.5921 | 2.2524 |
| vendi | equal_utterance | A0 | A0_s1 | 2.6735 | 2.2139 |
| vendi | equal_utterance | A0 | A0_s2 | 2.8960 | 2.7408 |
| vocabulary | equal_length | A0 | A0_s0 | 2465.2000 | 4612.0000 |
| vocabulary | equal_length | A0 | A0_s1 | 2615.2000 | 4435.0000 |
| vocabulary | equal_length | A0 | A0_s2 | 2796.2000 | 4477.0000 |
| vocabulary | equal_utterance | A0 | A0_s0 | 2529.0000 | 4719.6000 |
| vocabulary | equal_utterance | A0 | A0_s1 | 2677.4000 | 4535.6000 |
| vocabulary | equal_utterance | A0 | A0_s2 | 2855.4000 | 4548.8000 |

## openai_no_topic_to_400

### Reference Vendi (effective number) and interval size

| view | reference Vendi | messages per interval | fewest words in an interval |
|---|---|---|---|
| equal_utterance | 4.384 | 71 | 10828 |
| equal_length | 4.451 | 71 | 10828 |

### Labels per run

| view | run | arm | late_rise | fall | low | distance | variety | label | label_first_100_rounds | equal_token_vendi_early | equal_token_vendi_middle | equal_token_vendi_late | equal_token_vendi_late_minus_early |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| equal_utterance | A0_s0 | A0 | 0.100 | 0.602 | 0.321 | levels off | low or falling | seen | not seen | 0.496 | 0.458 | 0.448 | -0.048 |
| equal_utterance | A0_s1 | A0 | -0.023 | 0.722 | 0.396 | levels off | low or falling | seen | not seen | 0.474 | 0.455 | 0.458 | -0.016 |
| equal_utterance | A0_s2 | A0 | 0.240 | 0.938 | 0.594 | still moving | unclear | not seen | seen | 0.481 | 0.470 | 0.470 | -0.011 |
| equal_length | A0_s0 | A0 | 0.096 | 0.605 | 0.330 | levels off | low or falling | seen | not seen | 0.497 | 0.455 | 0.450 | -0.048 |
| equal_length | A0_s1 | A0 | -0.026 | 0.728 | 0.410 | levels off | low or falling | seen | not seen | 0.481 | 0.455 | 0.459 | -0.023 |
| equal_length | A0_s2 | A0 | 0.253 | 0.910 | 0.589 | still moving | unclear | not seen | seen | 0.480 | 0.471 | 0.471 | -0.009 |

### Every measure, per run: mean of intervals 2-6 and of the last 5 that have a value

| measure | view | arm | run | early | late |
|---|---|---|---|---|---|
| cross_run | equal_length | A0 | all pairs | 0.1607 | 0.3173 |
| cross_run | equal_utterance | A0 | all pairs | 0.1617 | 0.3131 |
| nearest_fixed_pool | equal_length | A0 | A0_s0 | 0.1101 | 0.0736 |
| nearest_fixed_pool | equal_length | A0 | A0_s1 | 0.1070 | 0.0816 |
| nearest_fixed_pool | equal_length | A0 | A0_s2 | 0.1241 | 0.1242 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s0 | 0.1078 | 0.0705 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s1 | 0.1025 | 0.0778 |
| nearest_fixed_pool | equal_utterance | A0 | A0_s2 | 0.1208 | 0.1232 |
| nearest_raw | equal_length | A0 | A0_s0 | 0.1014 | 0.0489 |
| nearest_raw | equal_length | A0 | A0_s1 | 0.0970 | 0.0538 |
| nearest_raw | equal_length | A0 | A0_s2 | 0.1122 | 0.0847 |
| nearest_raw | equal_utterance | A0 | A0_s0 | 0.0997 | 0.0470 |
| nearest_raw | equal_utterance | A0 | A0_s1 | 0.0926 | 0.0513 |
| nearest_raw | equal_utterance | A0 | A0_s2 | 0.1096 | 0.0839 |
| new_words_per_message | equal_length | A0 | A0_s0 | 4.4113 | 0.3634 |
| new_words_per_message | equal_length | A0 | A0_s1 | 4.3775 | 0.6169 |
| new_words_per_message | equal_length | A0 | A0_s2 | 5.0085 | 0.5831 |
| new_words_per_message | equal_utterance | A0 | A0_s0 | 4.5437 | 0.3577 |
| new_words_per_message | equal_utterance | A0 | A0_s1 | 4.5014 | 0.6423 |
| new_words_per_message | equal_utterance | A0 | A0_s2 | 5.0986 | 0.5718 |
| repeated_4grams | equal_length | A0 | A0_s0 | 0.0436 | 0.3507 |
| repeated_4grams | equal_length | A0 | A0_s1 | 0.0355 | 0.2370 |
| repeated_4grams | equal_length | A0 | A0_s2 | 0.0292 | 0.2605 |
| repeated_4grams | equal_utterance | A0 | A0_s0 | 0.0466 | 0.3578 |
| repeated_4grams | equal_utterance | A0 | A0_s1 | 0.0370 | 0.2458 |
| repeated_4grams | equal_utterance | A0 | A0_s2 | 0.0299 | 0.2626 |
| taken_up | equal_length | A0 | A0_s0 | 0.2420 | 0.1002 |
| taken_up | equal_length | A0 | A0_s1 | 0.2345 | 0.0336 |
| taken_up | equal_length | A0 | A0_s2 | 0.2588 | 0.0944 |
| taken_up | equal_utterance | A0 | A0_s0 | 0.2320 | 0.0816 |
| taken_up | equal_utterance | A0 | A0_s1 | 0.2343 | 0.0288 |
| taken_up | equal_utterance | A0 | A0_s2 | 0.2540 | 0.0893 |
| to_first | equal_length | A0 | A0_s0 | 0.0616 | 0.2859 |
| to_first | equal_length | A0 | A0_s1 | 0.0462 | 0.1440 |
| to_first | equal_length | A0 | A0_s2 | 0.0859 | 0.1983 |
| to_first | equal_utterance | A0 | A0_s0 | 0.0558 | 0.2863 |
| to_first | equal_utterance | A0 | A0_s1 | 0.0447 | 0.1378 |
| to_first | equal_utterance | A0 | A0_s2 | 0.0854 | 0.1999 |
| to_previous | equal_length | A0 | A0_s0 | 0.0118 | 0.0046 |
| to_previous | equal_length | A0 | A0_s1 | 0.0157 | 0.0091 |
| to_previous | equal_length | A0 | A0_s2 | 0.0152 | 0.0409 |
| to_previous | equal_utterance | A0 | A0_s0 | 0.0111 | 0.0047 |
| to_previous | equal_utterance | A0 | A0_s1 | 0.0158 | 0.0088 |
| to_previous | equal_utterance | A0 | A0_s2 | 0.0150 | 0.0394 |
| vendi | equal_length | A0 | A0_s0 | 2.6603 | 2.0945 |
| vendi | equal_length | A0 | A0_s1 | 2.7668 | 2.3865 |
| vendi | equal_length | A0 | A0_s2 | 2.9864 | 2.9886 |
| vendi | equal_utterance | A0 | A0_s0 | 2.5921 | 2.0395 |
| vendi | equal_utterance | A0 | A0_s1 | 2.6735 | 2.3142 |
| vendi | equal_utterance | A0 | A0_s2 | 2.8960 | 2.9664 |
| vocabulary | equal_length | A0 | A0_s0 | 2454.0000 | 5242.8000 |
| vocabulary | equal_length | A0 | A0_s1 | 2609.0000 | 5430.6000 |
| vocabulary | equal_length | A0 | A0_s2 | 2783.4000 | 5551.0000 |
| vocabulary | equal_utterance | A0 | A0_s0 | 2529.0000 | 5360.8000 |
| vocabulary | equal_utterance | A0 | A0_s1 | 2677.4000 | 5586.6000 |
| vocabulary | equal_utterance | A0 | A0_s2 | 2855.4000 | 5633.8000 |

