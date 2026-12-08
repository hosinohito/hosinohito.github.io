import Std
set_option maxRecDepth 4096
set_option maxHeartbeats 0
theorem count0 : (2 == 2) = true := by decide
theorem count1 : (3 == 3) = true := by decide
theorem count2 : (9 == 9) = true := by decide
def total0 : List Int := [9,5,13,10,2,1]
theorem sum0 : (total0.sum == (40 : Int)) = true := by decide
def total1 : List Int := [6,2,6,20,3,20,9]
theorem sum1 : (total1.sum == (66 : Int)) = true := by decide
def total2 : List Int := [5,2,5,19,4,22,9]
theorem sum2 : (total2.sum == (66 : Int)) = true := by decide
def total3 : List Int := [1705,15952,630,352,216,4882,56086,6845,73196,2256,33093,19156,8068,60443,3490,21418]
theorem sum3 : (total3.sum == (307788 : Int)) = true := by decide
def total4 : List Int := [4,6,8,5,12,11,6,10,13]
theorem sum4 : (total4.sum == (75 : Int)) = true := by decide
def total5 : List Int := [12,67,33]
theorem sum5 : (total5.sum == (112 : Int)) = true := by decide
def total6 : List Int := [59,15]
theorem sum6 : (total6.sum == (74 : Int)) = true := by decide
def total7 : List Int := [3,4,8,5,6,22,16,20,16]
theorem sum7 : (total7.sum == (100 : Int)) = true := by decide
def total8 : List Int := [3,4,8,5,6,22,16,20,16]
theorem sum8 : (total8.sum == (100 : Int)) = true := by decide
def total9 : List Int := [30,30,30,60,60,30,60,30,30,30,30,30,30,30,30,60,60,30,30,30,120,90,240]
theorem sum9 : (total9.sum == (1200 : Int)) = true := by decide
def total10 : List Int := [5,5,30,10,20,20,20,30,20,25,45,20,60,10,20,10,20,10,20,50]
theorem sum10 : (total10.sum == (450 : Int)) = true := by decide
def total11 : List Int := [6,9,16,7,7,10,12,6,7,7]
theorem sum11 : (total11.sum == (87 : Int)) = true := by decide
def total12 : List Int := [10,7,4,8,17,8,12,3,10]
theorem sum12 : (total12.sum == (79 : Int)) = true := by decide
def total13 : List Int := [10,7,4,9,4,7,2,9]
theorem sum13 : (total13.sum == (52 : Int)) = true := by decide
def total14 : List Int := [5,30,5,15,30,10,10,25,10,3,20,5,5,5,30,5,3,3,3,3,5,5,5,5,5]
theorem sum14 : (total14.sum == (250 : Int)) = true := by decide
def total15 : List Int := [4,4,2,6,8,8,4,1,25]
theorem sum15 : (total15.sum == (62 : Int)) = true := by decide
def total16 : List Int := [3,2,1,4,6,5,2,1,9]
theorem sum16 : (total16.sum == (33 : Int)) = true := by decide
def total17 : List Int := [15,7,9,1,2,2,6,6,9,7,2,15]
theorem sum17 : (total17.sum == (81 : Int)) = true := by decide
def total18 : List Int := [4668,177]
theorem sum18 : (total18.sum == (4845 : Int)) = true := by decide
def total19 : List Int := [47330,6903,4,1849]
theorem sum19 : (total19.sum == (56086 : Int)) = true := by decide
def total20 : List Int := [1,1,1,1,1]
theorem sum20 : (total20.sum == (5 : Int)) = true := by decide
def total21 : List Int := [2,3,14,2,3,3,3,2,3,2]
theorem sum21 : (total21.sum == (37 : Int)) = true := by decide
def total22 : List Int := [3,3,4,1,5,7,3,1,3,3]
theorem sum22 : (total22.sum == (33 : Int)) = true := by decide
def total23 : List Int := [1,1,3,1,1,1,1,1,1,1]
theorem sum23 : (total23.sum == (12 : Int)) = true := by decide
def total24 : List Int := [3,18,17,8,13,19,5,5]
theorem sum24 : (total24.sum == (88 : Int)) = true := by decide
def total25 : List Int := [1,3,3,4,3,4,3,1]
theorem sum25 : (total25.sum == (22 : Int)) = true := by decide
def total26 : List Int := [1,3,4,3,4,4,2,1]
theorem sum26 : (total26.sum == (22 : Int)) = true := by decide
def total27 : List Int := [2,33,11,10,8,8,4,2]
theorem sum27 : (total27.sum == (78 : Int)) = true := by decide
def total28 : List Int := [2,1,1,1,2,2,1,2]
theorem sum28 : (total28.sum == (12 : Int)) = true := by decide
def total29 : List Int := [1,1,1,1,1,1,1,1]
theorem sum29 : (total29.sum == (8 : Int)) = true := by decide
def total30 : List Int := [3,46,18,12,17,13,6,5]
theorem sum30 : (total30.sum == (120 : Int)) = true := by decide
def total31 : List Int := [1,11,8,6,9,9,1,1]
theorem sum31 : (total31.sum == (46 : Int)) = true := by decide
def total32 : List Int := [1,15,11,5,9,5,7,1]
theorem sum32 : (total32.sum == (54 : Int)) = true := by decide
def total33 : List Int := [1,2,4,3,2,5,2,1]
theorem sum33 : (total33.sum == (20 : Int)) = true := by decide
def total34 : List Int := [5,5,11,30,2,13,16,4,3,4,3]
theorem sum34 : (total34.sum == (96 : Int)) = true := by decide
def total35 : List Int := [3,3,4,10,1,4,6,3,2,3,2]
theorem sum35 : (total35.sum == (41 : Int)) = true := by decide
def total36 : List Int := [17161,56035]
theorem sum36 : (total36.sum == (73196 : Int)) = true := by decide
def total37 : List Int := [1856,107,293]
theorem sum37 : (total37.sum == (2256 : Int)) = true := by decide
def total38 : List Int := [32995,98]
theorem sum38 : (total38.sum == (33093 : Int)) = true := by decide
def total39 : List Int := [13535,4615,1006]
theorem sum39 : (total39.sum == (19156 : Int)) = true := by decide
def total40 : List Int := [4644,428,2797,199]
theorem sum40 : (total40.sum == (8068 : Int)) = true := by decide
def total41 : List Int := [40033,227,5041,186,14956]
theorem sum41 : (total41.sum == (60443 : Int)) = true := by decide
def total42 : List Int := [30,30,30,60,60,30,60,30,30,30,30,30,30,30,30,60,60,30,30,30,120,90,240]
theorem sum42 : (total42.sum == (1200 : Int)) = true := by decide
def total43 : List Int := [5,5,30,10,20,20,20,30,20,25,45,20,60,10,20,10,20,10,20,50]
theorem sum43 : (total43.sum == (450 : Int)) = true := by decide
def total44 : List Int := [2334,1156]
theorem sum44 : (total44.sum == (3490 : Int)) = true := by decide
def total45 : List Int := [19720,1698]
theorem sum45 : (total45.sum == (21418 : Int)) = true := by decide
