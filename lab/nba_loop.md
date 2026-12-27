# NBA lab read

Commit 2b5452b224d6692a40989a38b85e9102811881d5

same props: 74,391

| | Season | Miss books | Miss old | Miss new | Share of gap real, old | new | new above old |
|---|---|---|---|---|---|---|---|
| pts | 2026 | 4.9591 | 5.0623 | 5.0443 | +0.067 | +0.071 (-0.01 to +0.15) | 59% |
| pts | 2027 | 5.0263 | 5.1590 | 5.1510 | +0.006 | -0.039 (-0.18 to +0.10) | 16% |
| reb | 2026 | 2.0071 | 2.0391 | 2.0309 | +0.089 | +0.098 (+0.01 to +0.18) | 65% |
| reb | 2027 | 2.0127 | 2.0465 | 2.0398 | +0.046 | +0.043 (-0.14 to +0.23) | 46% |
| ast | 2026 | 1.6449 | 1.6710 | 1.6677 | +0.048 | +0.016 (-0.08 to +0.12) | 12% |
| ast | 2027 | 1.6564 | 1.6858 | 1.6851 | -0.015 | -0.027 (-0.20 to +0.14) | 37% |
| fg3 | 2026 | 1.1677 | 1.1712 | 1.1690 | +0.264 | +0.298 (+0.17 to +0.43) | 80% |
| fg3 | 2027 | 1.1584 | 1.1752 | 1.1712 | -0.084 | -0.074 (-0.38 to +0.24) | 58% |
| pts+reb | 2026 | 1.1184 | 1.1392 | 1.9898 | +0.087 | +0.932 (+0.92 to +0.94) | 100% |
| pts+reb | 2027 | 1.1265 | 1.1505 | 2.0230 | +0.054 | +0.924 (+0.91 to +0.94) | 100% |
| all | 2026 | 1.0017 | 1.0168 | 1.5982 | +0.095 | +0.932 (+0.92 to +0.94) | 100% |
| all | 2027 | 1.0065 | 1.0256 | 1.6164 | +0.044 | +0.924 (+0.91 to +0.94) | 100% |

Log loss x1000 against the books alone (lower is better), points, rebounds, assists
| Season | Weight | Old | New | New beats old | New beats books |
|---|---|---|---|---|---|
| 2026 | 0.1 | -0.065 | -0.083 | 66% | 87% |
| 2026 | 0.2 | +0.125 | +0.053 | 82% | 36% |
| 2026 | 0.3 | +0.569 | +0.408 | 92% | 3% |
| 2026 | 0.4 | +1.267 | +0.983 | 96% | 0% |
| 2027 | 0.1 | -0.155 | -0.143 | 46% | 87% |
| 2027 | 0.2 | -0.025 | -0.026 | 51% | 53% |
| 2027 | 0.3 | +0.389 | +0.350 | 54% | 18% |
| 2027 | 0.4 | +1.085 | +0.984 | 59% | 3% |
# OLD

props matched: 86,744 on 248 days ({2026: 73359, 2027: 13385})

## How much of the model's gap from the books showed up in results (0 none, 1 all)
| | Season | Props | Share | 95% range |
|---|---|---|---|---|
| pts | 2026 | 18,058 | +0.050 | -0.020 to +0.119 |
| pts | 2027 | 3,647 | -0.011 | -0.152 to +0.142 |
| reb | 2026 | 17,181 | +0.081 | +0.004 to +0.161 |
| reb | 2027 | 3,407 | +0.034 | -0.119 to +0.182 |
| ast | 2026 | 12,954 | +0.044 | -0.049 to +0.140 |
| ast | 2027 | 2,605 | -0.021 | -0.167 to +0.130 |
| fg3 | 2026 | 14,008 | +0.250 | +0.125 to +0.376 |
| fg3 | 2027 | 2,897 | -0.095 | -0.411 to +0.203 |

## Sides that clear the desk's rule, model weight 0.10, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 634-491 | 56.4% (said 55.4%) | +9.9% | +4.0% to +15.8% | 100% |
| points and rebounds only | 456-361 | 55.8% (said 55.5%) | +8.9% | +1.8% to +15.7% | 99% |
| pts | 171-132 | 56.4% (said 55.7%) | +10.1% | -3.8% to +23.2% | 93% |
| reb | 285-229 | 55.4% (said 55.4%) | +8.2% | +0.0% to +16.5% | 98% |
| ast | 178-130 | 57.8% (said 55.3%) | +12.7% | +2.1% to +22.6% | 99% |
| fg3 | 90-52 | 63.4% (said 53.7%) | +28.9% | +12.9% to +45.5% | 100% |
| ast overs | 90-65 | 58.1% (said 54.5%) | +15.0% | +0.2% to +29.8% | 98% |
| ast unders | 88-65 | 57.5% (said 56.2%) | +10.3% | -4.0% to +24.6% | 92% |
| ast first half | 74-67 | 52.5% (said 55.1%) | +2.5% | -13.0% to +17.1% | 62% |
| ast second half | 104-63 | 62.3% (said 55.5%) | +21.2% | +7.6% to +34.7% | 100% |
| three a day, all three markets | 240-201 | 54.4% (said 55.1%) | +8.3% | -1.1% to +17.6% | 96% |
| three a day, no assists | 210-178 | 54.1% (said 55.3%) | +7.1% | -2.3% to +16.2% | 93% |
| three a day, threes in for assists | 226-183 | 55.3% (said 54.8%) | +10.9% | +1.3% to +20.6% | 99% |

## Sides that clear the desk's rule, model weight 0.10, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 21-17 | 55.3% (said 56.0%) | +7.8% | -33.2% to +40.9% | 62% |
| points and rebounds only | 16-13 | 55.2% (said 57.0%) | +6.2% | -35.7% to +40.9% | 60% |
| pts | 11-8 | 57.9% (said 56.7%) | +10.1% | -25.6% to +47.4% | 70% |
| reb | 5-5 | 50.0% (said 57.4%) | -1.2% | -100.0% to +53.7% | 41% |
| ast | 5-4 | 55.6% (said 52.8%) | +12.8% | -56.0% to +79.2% | 64% |
| fg3 | 1-1 | 50.0% (said 53.1%) | +21.0% | -100.0% to +142.0% | 76% |
| ast overs | 2-1 | 66.7% (said 53.6%) | +40.4% | -100.0% to +125.0% | 74% |
| ast unders | 3-3 | 50.0% (said 52.4%) | -1.0% | -67.2% to +65.7% | 35% |
| ast first half | 2-2 | 50.0% (said 53.5%) | -0.7% | -100.0% to +98.5% | 31% |
| ast second half | 3-2 | 60.0% (said 52.2%) | +23.6% | -60.8% to +108.1% | 68% |
| three a day, all three markets | 15-17 | 46.9% (said 55.7%) | -7.0% | -44.6% to +27.5% | 34% |
| three a day, no assists | 14-13 | 51.9% (said 57.2%) | -0.6% | -35.5% to +32.9% | 48% |
| three a day, threes in for assists | 15-14 | 51.7% (said 56.9%) | +0.9% | -36.5% to +35.9% | 52% |
| three a day, no threes | 15-17 | 46.9% (said 55.7%) | -7.0% | -43.9% to +27.7% | 34% |
| three a day, threes added | 16-18 | 47.1% (said 55.6%) | -5.4% | -42.4% to +30.7% | 38% |

## Sides that clear the desk's rule, model weight 0.20, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 1109-896 | 55.3% (said 55.4%) | +8.3% | +3.3% to +13.1% | 100% |
| points and rebounds only | 805-660 | 54.9% (said 55.5%) | +7.4% | +2.3% to +12.5% | 100% |
| pts | 368-287 | 56.2% (said 55.7%) | +9.4% | +0.7% to +17.5% | 98% |
| reb | 437-373 | 54.0% (said 55.3%) | +5.8% | -1.3% to +12.6% | 94% |
| ast | 304-236 | 56.3% (said 55.0%) | +10.6% | +2.3% to +18.8% | 100% |
| fg3 | 135-89 | 60.3% (said 53.4%) | +24.2% | +11.2% to +37.5% | 100% |
| ast overs | 161-136 | 54.2% (said 54.4%) | +7.2% | -4.6% to +18.8% | 89% |
| ast unders | 143-100 | 58.8% (said 55.8%) | +14.7% | +3.1% to +26.2% | 99% |
| ast first half | 146-118 | 55.3% (said 54.9%) | +8.2% | -2.1% to +19.2% | 94% |
| ast second half | 158-118 | 57.2% (said 55.2%) | +12.8% | +0.2% to +24.7% | 98% |
| three a day, all three markets | 286-243 | 54.1% (said 54.8%) | +8.5% | +0.2% to +16.8% | 98% |
| three a day, no assists | 264-243 | 52.1% (said 55.0%) | +4.2% | -4.0% to +12.0% | 84% |
| three a day, threes in for assists | 270-243 | 52.6% (said 54.5%) | +6.6% | -1.4% to +14.9% | 94% |

### Threes checks, weight 0.20
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| first half | 59-44 | 57.3% (said 52.7%) | +21.1% | +1.7% to +40.2% | 98% |
| second half | 76-45 | 62.8% (said 54.0%) | +26.8% | +9.2% to +45.3% | 100% |
| overs | 68-52 | 56.7% (said 52.3%) | +19.9% | +1.9% to +37.4% | 98% |
| unders | 67-37 | 64.4% (said 54.6%) | +29.1% | +10.2% to +47.5% | 100% |
| without betmgm (65 sides) | 96-63 | 60.4% (said 53.4%) | +25.5% | +10.0% to +40.4% | 100% |
| without betrivers (30 sides) | 112-82 | 57.7% (said 53.0%) | +19.4% | +5.0% to +33.7% | 100% |
| without draftkings (24 sides) | 127-73 | 63.5% (said 53.3%) | +31.2% | +18.0% to +45.0% | 100% |
| without fanduel (21 sides) | 119-84 | 58.6% (said 53.9%) | +18.9% | +4.4% to +33.1% | 99% |
| without hardrockbet (77 sides) | 90-57 | 61.2% (said 53.1%) | +26.7% | +9.7% to +43.3% | 100% |
| without williamhill_us (7 sides) | 131-86 | 60.4% (said 53.5%) | +24.3% | +10.8% to +38.1% | 100% |
| same line as the others | 117-77 | 60.3% (said 51.8%) | +27.4% | +12.6% to +41.2% | 100% |
| a different line | 18-12 | 60.0% (said 63.7%) | +3.7% | -27.4% to +34.5% | 59% |
| three a day, no threes | 286-243 | 54.1% (said 54.8%) | +8.5% | +0.3% to +16.7% | 98% |
| three a day, threes added | 284-248 | 53.4% (said 54.5%) | +8.1% | +0.2% to +15.9% | 98% |

## Sides that clear the desk's rule, model weight 0.20, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 99-106 | 48.3% (said 55.2%) | -5.7% | -15.7% to +5.6% | 14% |
| points and rebounds only | 72-77 | 48.3% (said 56.0%) | -7.1% | -21.7% to +7.6% | 17% |
| pts | 41-43 | 48.8% (said 56.2%) | -6.7% | -29.5% to +13.5% | 26% |
| reb | 31-34 | 47.7% (said 55.8%) | -7.6% | -27.9% to +13.1% | 22% |
| ast | 27-29 | 48.2% (said 52.9%) | -2.0% | -24.5% to +21.0% | 43% |
| fg3 | 10-11 | 47.6% (said 53.8%) | -0.3% | -53.8% to +55.4% | 52% |
| ast overs | 17-20 | 45.9% (said 52.4%) | -6.3% | -36.1% to +22.0% | 34% |
| ast unders | 10-9 | 52.6% (said 54.0%) | +6.5% | -33.9% to +42.9% | 63% |
| ast first half | 17-16 | 51.5% (said 52.8%) | +4.2% | -25.4% to +36.7% | 60% |
| ast second half | 10-13 | 43.5% (said 53.2%) | -10.9% | -48.7% to +21.1% | 26% |
| three a day, all three markets | 43-45 | 48.9% (said 54.9%) | -2.4% | -26.1% to +20.0% | 41% |
| three a day, no assists | 39-41 | 48.8% (said 56.2%) | -5.4% | -27.3% to +17.3% | 33% |
| three a day, threes in for assists | 41-41 | 50.0% (said 56.0%) | -1.3% | -20.2% to +18.2% | 44% |
| three a day, no threes | 43-45 | 48.9% (said 54.9%) | -2.4% | -25.7% to +21.3% | 43% |
| three a day, threes added | 45-45 | 50.0% (said 54.8%) | +1.1% | -20.8% to +22.2% | 54% |

## Sides that clear the desk's rule, model weight 0.25, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 1617-1398 | 53.6% (said 55.5%) | +4.6% | +0.7% to +8.4% | 99% |
| points and rebounds only | 1198-1033 | 53.7% (said 55.7%) | +4.4% | +0.4% to +8.4% | 98% |
| pts | 583-500 | 53.8% (said 56.0%) | +4.1% | -1.8% to +10.2% | 91% |
| reb | 615-533 | 53.6% (said 55.5%) | +4.7% | -1.2% to +10.5% | 94% |
| ast | 419-365 | 53.4% (said 54.9%) | +5.3% | -1.2% to +11.8% | 94% |
| fg3 | 180-138 | 56.6% (said 52.9%) | +16.6% | +4.8% to +28.1% | 100% |
| ast overs | 222-216 | 50.7% (said 54.1%) | +1.4% | -8.2% to +10.8% | 61% |
| ast unders | 197-149 | 56.9% (said 55.9%) | +10.2% | +1.2% to +19.7% | 99% |
| ast first half | 219-200 | 52.3% (said 54.6%) | +3.1% | -5.0% to +11.2% | 76% |
| ast second half | 200-165 | 54.8% (said 55.2%) | +7.8% | -3.0% to +17.8% | 92% |
| three a day, all three markets | 316-262 | 54.7% (said 55.2%) | +10.1% | +2.0% to +18.3% | 99% |
| three a day, no assists | 288-266 | 52.0% (said 55.5%) | +3.8% | -3.9% to +11.8% | 83% |
| three a day, threes in for assists | 295-262 | 53.0% (said 55.0%) | +7.1% | -1.5% to +15.0% | 95% |

### Threes checks, weight 0.25
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| first half | 87-70 | 55.4% (said 52.3%) | +16.7% | +0.3% to +32.8% | 98% |
| second half | 93-68 | 57.8% (said 53.5%) | +16.5% | -0.9% to +33.4% | 97% |
| overs | 93-85 | 52.2% (said 52.2%) | +9.6% | -6.8% to +26.0% | 87% |
| unders | 87-53 | 62.1% (said 53.7%) | +25.4% | +9.2% to +42.0% | 100% |
| without betmgm (83 sides) | 131-104 | 55.7% (said 52.8%) | +15.8% | +2.1% to +29.3% | 99% |
| without betrivers (44 sides) | 147-127 | 53.6% (said 52.7%) | +10.4% | -2.3% to +23.1% | 95% |
| without draftkings (40 sides) | 165-113 | 59.4% (said 52.9%) | +22.4% | +10.6% to +34.2% | 100% |
| without fanatics (1 sides) | 179-138 | 56.5% (said 52.9%) | +16.3% | +4.8% to +27.5% | 100% |
| without fanduel (47 sides) | 155-116 | 57.2% (said 53.4%) | +16.5% | +4.0% to +29.0% | 99% |
| without hardrockbet (93 sides) | 129-96 | 57.3% (said 52.6%) | +18.5% | +3.2% to +33.8% | 99% |
| without williamhill_us (10 sides) | 174-134 | 56.5% (said 53.0%) | +16.1% | +3.8% to +28.1% | 100% |
| same line as the others | 159-127 | 55.6% (said 51.7%) | +16.7% | +4.3% to +29.1% | 100% |
| a different line | 21-11 | 65.6% (said 63.2%) | +15.3% | -16.0% to +44.3% | 85% |
| three a day, no threes | 316-262 | 54.7% (said 55.2%) | +10.1% | +2.1% to +18.2% | 99% |
| three a day, threes added | 312-268 | 53.8% (said 54.8%) | +9.3% | +1.2% to +17.4% | 99% |

## Sides that clear the desk's rule, model weight 0.25, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 183-194 | 48.5% (said 55.8%) | -6.1% | -16.9% to +5.6% | 15% |
| points and rebounds only | 138-138 | 50.0% (said 56.2%) | -4.0% | -18.0% to +9.9% | 30% |
| pts | 89-78 | 53.3% (said 56.5%) | +1.5% | -15.3% to +18.0% | 57% |
| reb | 49-60 | 45.0% (said 55.7%) | -12.3% | -26.9% to +6.6% | 9% |
| ast | 45-56 | 44.6% (said 54.6%) | -11.9% | -31.2% to +6.6% | 10% |
| fg3 | 22-15 | 59.5% (said 53.0%) | +24.2% | -9.9% to +56.4% | 92% |
| ast overs | 22-37 | 37.3% (said 54.1%) | -25.6% | -45.5% to -7.2% | 0% |
| ast unders | 23-19 | 54.8% (said 55.4%) | +7.5% | -25.1% to +36.0% | 67% |
| ast first half | 29-37 | 43.9% (said 55.0%) | -13.6% | -36.4% to +9.4% | 10% |
| ast second half | 16-19 | 45.7% (said 54.0%) | -8.5% | -47.1% to +20.3% | 29% |
| three a day, all three markets | 50-54 | 48.1% (said 55.0%) | -2.7% | -21.7% to +18.0% | 40% |
| three a day, no assists | 50-49 | 50.5% (said 56.1%) | -0.6% | -18.1% to +16.9% | 47% |
| three a day, threes in for assists | 53-48 | 52.5% (said 56.0%) | +4.3% | -11.2% to +20.0% | 71% |
| three a day, no threes | 50-54 | 48.1% (said 55.0%) | -2.7% | -22.3% to +16.9% | 40% |
| three a day, threes added | 53-53 | 50.0% (said 54.9%) | +1.7% | -16.3% to +19.7% | 57% |
# NEW

props matched: 86,744 on 248 days ({2026: 73359, 2027: 13385})

## How much of the model's gap from the books showed up in results (0 none, 1 all)
| | Season | Props | Share | 95% range |
|---|---|---|---|---|
| pts | 2026 | 18,083 | +0.067 | -0.013 to +0.145 |
| pts | 2027 | 3,662 | -0.037 | -0.175 to +0.106 |
| reb | 2026 | 17,209 | +0.099 | +0.018 to +0.183 |
| reb | 2027 | 3,419 | +0.057 | -0.128 to +0.225 |
| ast | 2026 | 12,959 | +0.024 | -0.073 to +0.126 |
| ast | 2027 | 2,609 | -0.027 | -0.204 to +0.136 |
| fg3 | 2026 | 14,026 | +0.293 | +0.172 to +0.420 |
| fg3 | 2027 | 2,901 | -0.077 | -0.390 to +0.219 |

## Sides that clear the desk's rule, model weight 0.10, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 636-511 | 55.4% (said 55.7%) | +8.0% | +2.4% to +13.5% | 100% |
| points and rebounds only | 459-379 | 54.8% (said 55.8%) | +6.8% | +0.0% to +13.6% | 98% |
| pts | 160-150 | 51.6% (said 55.8%) | +0.5% | -13.3% to +13.4% | 52% |
| reb | 299-229 | 56.6% (said 55.7%) | +10.4% | +2.1% to +18.5% | 99% |
| ast | 177-132 | 57.3% (said 55.6%) | +11.2% | +0.8% to +21.4% | 98% |
| fg3 | 89-53 | 62.7% (said 53.8%) | +28.0% | +10.8% to +45.4% | 100% |
| ast overs | 84-68 | 55.3% (said 54.6%) | +9.3% | -6.3% to +24.5% | 88% |
| ast unders | 93-64 | 59.2% (said 56.6%) | +13.1% | -1.0% to +27.8% | 96% |
| ast first half | 75-68 | 52.4% (said 55.6%) | +1.6% | -12.8% to +16.5% | 58% |
| ast second half | 102-64 | 61.4% (said 55.6%) | +19.5% | +4.7% to +33.2% | 100% |
| three a day, all three markets | 237-198 | 54.5% (said 55.2%) | +8.3% | -1.6% to +18.3% | 95% |
| three a day, no assists | 214-175 | 55.0% (said 55.5%) | +8.8% | -1.4% to +18.5% | 95% |
| three a day, threes in for assists | 234-176 | 57.1% (said 55.0%) | +14.2% | +4.6% to +24.1% | 100% |

## Sides that clear the desk's rule, model weight 0.10, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 18-28 | 39.1% (said 56.1%) | -24.5% | -54.9% to +2.8% | 4% |
| points and rebounds only | 12-21 | 36.4% (said 57.5%) | -31.8% | -62.5% to -0.6% | 2% |
| pts | 10-8 | 55.6% (said 56.9%) | +4.3% | -31.0% to +42.1% | 58% |
| reb | 2-13 | 13.3% (said 58.3%) | -75.2% | -100.0% to -41.4% | 0% |
| ast | 6-7 | 46.2% (said 52.3%) | -5.7% | -54.5% to +46.2% | 39% |
| fg3 | 1-3 | 25.0% (said 55.1%) | -39.5% | -100.0% to +81.5% | 26% |
| ast overs | 2-4 | 33.3% (said 52.4%) | -29.8% | -100.0% to +45.3% | 31% |
| ast unders | 4-3 | 57.1% (said 52.2%) | +14.9% | -70.0% to +74.9% | 65% |
| ast first half | 2-4 | 33.3% (said 51.5%) | -33.8% | -100.0% to +32.8% | 10% |
| ast second half | 4-3 | 57.1% (said 53.0%) | +18.3% | -67.9% to +84.5% | 66% |
| three a day, all three markets | 13-24 | 35.1% (said 55.6%) | -31.0% | -60.1% to +1.5% | 3% |
| three a day, no assists | 11-17 | 39.3% (said 57.5%) | -26.5% | -60.9% to +9.9% | 7% |
| three a day, threes in for assists | 12-19 | 38.7% (said 57.0%) | -25.8% | -59.0% to +11.1% | 9% |
| three a day, no threes | 13-24 | 35.1% (said 55.6%) | -31.0% | -60.0% to -0.3% | 2% |
| three a day, threes added | 14-25 | 35.9% (said 55.2%) | -28.4% | -56.8% to +2.7% | 4% |

## Sides that clear the desk's rule, model weight 0.20, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 1056-878 | 54.6% (said 55.6%) | +6.6% | +1.3% to +11.9% | 99% |
| points and rebounds only | 756-635 | 54.3% (said 55.7%) | +6.1% | +0.3% to +12.2% | 98% |
| pts | 328-272 | 54.7% (said 55.9%) | +6.0% | -3.7% to +15.6% | 89% |
| reb | 428-363 | 54.1% (said 55.5%) | +6.2% | -1.3% to +13.8% | 94% |
| ast | 300-243 | 55.2% (said 55.3%) | +7.7% | -0.4% to +16.1% | 97% |
| fg3 | 123-83 | 59.7% (said 53.7%) | +21.6% | +7.1% to +35.9% | 100% |
| ast overs | 145-133 | 52.2% (said 54.4%) | +2.9% | -9.7% to +15.2% | 68% |
| ast unders | 155-110 | 58.5% (said 56.3%) | +12.6% | +2.0% to +22.8% | 99% |
| ast first half | 152-127 | 54.5% (said 55.2%) | +5.7% | -4.9% to +17.0% | 86% |
| ast second half | 148-116 | 56.1% (said 55.4%) | +9.7% | -2.8% to +22.2% | 94% |
| three a day, all three markets | 276-241 | 53.4% (said 54.9%) | +7.4% | -1.5% to +16.6% | 95% |
| three a day, no assists | 266-226 | 54.1% (said 55.3%) | +8.1% | -0.7% to +17.1% | 96% |
| three a day, threes in for assists | 268-232 | 53.6% (said 54.7%) | +8.6% | +0.3% to +16.9% | 98% |

### Threes checks, weight 0.20
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| first half | 55-42 | 56.7% (said 52.3%) | +19.2% | +0.8% to +37.2% | 98% |
| second half | 68-41 | 62.4% (said 55.0%) | +23.8% | +2.5% to +45.3% | 98% |
| overs | 62-45 | 57.9% (said 52.1%) | +22.3% | +1.1% to +42.5% | 98% |
| unders | 61-38 | 61.6% (said 55.5%) | +20.9% | +3.0% to +39.0% | 99% |
| without betmgm (59 sides) | 86-61 | 58.5% (said 53.2%) | +21.1% | +4.5% to +38.0% | 99% |
| without betrivers (29 sides) | 102-75 | 57.6% (said 53.6%) | +17.2% | +1.9% to +32.4% | 99% |
| without draftkings (22 sides) | 113-71 | 61.4% (said 53.7%) | +25.6% | +10.9% to +39.8% | 100% |
| without fanduel (28 sides) | 106-72 | 59.6% (said 54.3%) | +19.3% | +3.8% to +33.9% | 99% |
| without hardrockbet (65 sides) | 87-54 | 61.7% (said 53.6%) | +25.9% | +8.7% to +43.4% | 100% |
| without williamhill_us (3 sides) | 121-82 | 59.6% (said 53.8%) | +21.4% | +7.4% to +36.3% | 100% |
| same line as the others | 103-71 | 59.2% (said 51.9%) | +24.2% | +8.5% to +39.6% | 100% |
| a different line | 20-12 | 62.5% (said 63.6%) | +7.7% | -18.8% to +36.2% | 71% |
| three a day, no threes | 276-241 | 53.4% (said 54.9%) | +7.4% | -1.5% to +16.3% | 95% |
| three a day, threes added | 276-246 | 52.9% (said 54.6%) | +7.4% | -0.8% to +16.5% | 96% |

## Sides that clear the desk's rule, model weight 0.20, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 81-99 | 45.0% (said 55.8%) | -13.1% | -32.0% to +5.6% | 8% |
| points and rebounds only | 60-71 | 45.8% (said 56.5%) | -12.1% | -33.0% to +8.2% | 12% |
| pts | 33-38 | 46.5% (said 56.4%) | -12.3% | -34.9% to +13.4% | 16% |
| reb | 27-33 | 45.0% (said 56.5%) | -11.9% | -39.6% to +12.7% | 17% |
| ast | 21-28 | 42.9% (said 54.1%) | -15.8% | -40.4% to +6.2% | 7% |
| fg3 | 6-14 | 30.0% (said 52.6%) | -37.3% | -72.4% to +0.4% | 3% |
| ast overs | 11-20 | 35.5% (said 54.2%) | -31.7% | -56.4% to -6.5% | 1% |
| ast unders | 10-8 | 55.6% (said 53.8%) | +11.6% | -40.0% to +51.4% | 69% |
| ast first half | 13-19 | 40.6% (said 54.2%) | -22.2% | -55.6% to -2.3% | 1% |
| ast second half | 8-9 | 47.1% (said 53.7%) | -3.7% | -52.4% to +40.6% | 42% |
| three a day, all three markets | 33-51 | 39.3% (said 55.1%) | -21.7% | -44.7% to +2.0% | 4% |
| three a day, no assists | 33-42 | 44.0% (said 56.0%) | -14.4% | -42.8% to +15.9% | 16% |
| three a day, threes in for assists | 33-46 | 41.8% (said 55.3%) | -16.8% | -41.3% to +8.3% | 9% |
| three a day, no threes | 33-51 | 39.3% (said 55.1%) | -21.7% | -44.7% to +1.7% | 4% |
| three a day, threes added | 34-54 | 38.6% (said 54.7%) | -22.1% | -43.4% to +0.6% | 3% |

## Sides that clear the desk's rule, model weight 0.25, season 2026
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 1487-1295 | 53.5% (said 55.7%) | +4.1% | -0.4% to +8.5% | 97% |
| points and rebounds only | 1088-941 | 53.6% (said 55.7%) | +4.4% | -0.3% to +9.2% | 97% |
| pts | 523-440 | 54.3% (said 56.0%) | +5.1% | -2.0% to +12.5% | 91% |
| reb | 565-501 | 53.0% (said 55.5%) | +3.8% | -3.1% to +10.7% | 86% |
| ast | 399-354 | 53.0% (said 55.5%) | +3.3% | -4.1% to +10.2% | 81% |
| fg3 | 164-126 | 56.6% (said 53.2%) | +16.1% | +3.6% to +28.7% | 99% |
| ast overs | 185-194 | 48.8% (said 54.6%) | -3.9% | -14.6% to +6.7% | 23% |
| ast unders | 214-160 | 57.2% (said 56.4%) | +10.5% | +0.5% to +20.3% | 98% |
| ast first half | 198-199 | 49.9% (said 55.2%) | -3.0% | -11.4% to +5.8% | 24% |
| ast second half | 201-155 | 56.5% (said 55.8%) | +10.2% | -1.3% to +21.5% | 96% |
| three a day, all three markets | 302-258 | 53.9% (said 55.2%) | +8.6% | +0.1% to +16.9% | 98% |
| three a day, no assists | 298-246 | 54.8% (said 55.3%) | +9.8% | +1.7% to +18.1% | 99% |
| three a day, threes in for assists | 295-253 | 53.8% (said 54.9%) | +9.0% | +0.8% to +17.2% | 98% |

### Threes checks, weight 0.25
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| first half | 79-64 | 55.2% (said 52.3%) | +15.8% | -1.0% to +33.5% | 97% |
| second half | 85-62 | 57.8% (said 54.0%) | +16.3% | -2.6% to +35.2% | 95% |
| overs | 79-68 | 53.7% (said 51.6%) | +14.6% | -3.2% to +33.3% | 94% |
| unders | 85-58 | 59.4% (said 54.7%) | +17.6% | +1.8% to +33.8% | 99% |
| without betmgm (71 sides) | 122-97 | 55.7% (said 52.7%) | +15.9% | +1.8% to +29.9% | 99% |
| without betrivers (42 sides) | 134-114 | 54.0% (said 53.2%) | +10.4% | -3.9% to +23.6% | 93% |
| without draftkings (41 sides) | 147-102 | 59.0% (said 53.1%) | +21.9% | +9.7% to +34.5% | 100% |
| without fanatics (1 sides) | 164-125 | 56.7% (said 53.2%) | +16.5% | +3.5% to +30.1% | 99% |
| without fanduel (48 sides) | 138-104 | 57.0% (said 53.7%) | +15.5% | +1.6% to +29.2% | 99% |
| without hardrockbet (81 sides) | 119-90 | 56.9% (said 52.9%) | +16.9% | +0.7% to +32.6% | 98% |
| without williamhill_us (6 sides) | 160-124 | 56.3% (said 53.2%) | +15.5% | +2.1% to +28.3% | 99% |
| same line as the others | 144-114 | 55.8% (said 51.9%) | +17.1% | +3.2% to +30.7% | 99% |
| a different line | 20-12 | 62.5% (said 63.6%) | +7.8% | -21.0% to +35.7% | 70% |
| three a day, no threes | 302-258 | 53.9% (said 55.2%) | +8.6% | -0.1% to +17.0% | 97% |
| three a day, threes added | 298-265 | 52.9% (said 55.0%) | +7.4% | -1.0% to +15.8% | 96% |

## Sides that clear the desk's rule, model weight 0.25, season 2027
| | Record | Hit | Return a unit | 95% range | Above zero |
|---|---|---|---|---|---|
| points, rebounds, assists | 183-179 | 50.6% (said 55.9%) | -2.8% | -15.1% to +8.3% | 32% |
| points and rebounds only | 135-128 | 51.3% (said 56.5%) | -2.2% | -15.7% to +10.9% | 38% |
| pts | 88-72 | 55.0% (said 56.7%) | +3.8% | -9.9% to +17.0% | 72% |
| reb | 47-56 | 45.6% (said 56.3%) | -11.5% | -31.4% to +7.2% | 10% |
| ast | 48-51 | 48.5% (said 54.4%) | -4.3% | -21.7% to +9.0% | 27% |
| fg3 | 15-17 | 46.9% (said 52.9%) | -0.8% | -32.6% to +29.9% | 48% |
| ast overs | 21-35 | 37.5% (said 54.2%) | -26.1% | -48.2% to -8.8% | 0% |
| ast unders | 27-16 | 62.8% (said 54.8%) | +24.1% | -5.0% to +52.1% | 95% |
| ast first half | 33-33 | 50.0% (said 54.8%) | -2.4% | -24.1% to +14.6% | 39% |
| ast second half | 15-18 | 45.5% (said 53.8%) | -8.0% | -38.4% to +14.8% | 25% |
| three a day, all three markets | 41-60 | 40.6% (said 55.4%) | -19.4% | -40.9% to +2.8% | 5% |
| three a day, no assists | 44-49 | 47.3% (said 56.1%) | -7.7% | -31.3% to +16.2% | 27% |
| three a day, threes in for assists | 43-53 | 44.8% (said 55.8%) | -11.6% | -32.9% to +9.6% | 14% |
| three a day, no threes | 41-60 | 40.6% (said 55.4%) | -19.4% | -41.3% to +2.6% | 4% |
| three a day, threes added | 41-62 | 39.8% (said 55.2%) | -20.2% | -40.7% to +1.1% | 3% |
