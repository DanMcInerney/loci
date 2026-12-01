# G-TRI1 and G-TRI2: majority minus all boxes, truth resolve, as_written

| set | scene | loop | n | all | majority | majority - all [90%] | w/l | cw all -> majority | cw rows differing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| medium | car | digest | 142 | 0.955 | 0.955 | +0.000 [+0.000, +0.000] | w0/l0 | 2 -> 2 | 0 |
| medium | car | header | 142 | 0.878 | 0.878 | +0.000 [+0.000, +0.000] | w0/l0 | 9 -> 9 | 0 |
| medium | car | header+digest | 142 | 0.927 | 0.927 | +0.000 [+0.000, +0.000] | w0/l0 | 7 -> 7 | 0 |
| medium | car | plain | 142 | 0.968 | 0.968 | +0.000 [+0.000, +0.000] | w0/l0 | 0 -> 0 | 0 |
| medium | car | pooled | 568 | 0.932 | 0.932 | +0.000 [+0.000, +0.000] | w0/l0 | 18 -> 18 | 0 |
| medium | home | digest | 196 | 0.471 | 0.555 | +0.084 [+0.018, +0.157] | w25/l3 | 16 -> 16 | 45 |
| medium | home | header | 196 | 0.569 | 0.564 | -0.005 [-0.016, +0.008] | w4/l7 | 18 -> 18 | 29 |
| medium | home | header+digest | 196 | 0.601 | 0.607 | +0.007 [-0.048, +0.068] | w14/l11 | 18 -> 18 | 65 |
| medium | home | plain | 196 | 0.425 | 0.543 | +0.118 [+0.038, +0.216] | w32/l4 | 14 -> 14 | 61 |
| medium | home | pooled | 784 | 0.516 | 0.567 | +0.051 [+0.020, +0.085] | w75/l25 | 66 -> 66 | 200 |
| haiku-v3 | home | plain | 196 | 0.383 | 0.355 | -0.029 [-0.058, -0.006] | w1/l12 | 29 -> 29 | 18 |
| haiku-v3 | home | pooled | 392 | 0.273 | 0.266 | -0.007 [-0.023, +0.007] | w7/l13 | 62 -> 62 | 39 |
| haiku-v3 | home | recall | 196 | 0.163 | 0.177 | +0.014 [+0.001, +0.041] | w6/l1 | 33 -> 33 | 21 |
| sonnet-high-v3 | home | plain | 196 | 0.628 | 0.622 | -0.006 [-0.019, +0.008] | w8/l11 | 16 -> 16 | 45 |
| sonnet-high-v3 | home | pooled | 392 | 0.629 | 0.622 | -0.007 [-0.020, +0.004] | w16/l17 | 34 -> 34 | 83 |
| sonnet-high-v3 | home | recall | 196 | 0.630 | 0.621 | -0.009 [-0.024, +0.003] | w8/l6 | 18 -> 18 | 38 |
