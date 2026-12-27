"""Everything in Grand Theft Auto: Liberty City Stories that can be a check, and everything the pickups and rewards can give.

The coordinates and variable numbers were read in the disc's own MAIN.SCM. Like story.py this file is read by the
patcher (which tells the add-on what to watch), by the Archipelago world and by the client.

A check's `code` is its Archipelago id minus the base and never changes. Its place in CHECKS is the number of its bit in
the game's memory; new checks go at the end of their category's numbers, and the bits may move, because the patched disc
and the client are always made from the same version.
"""
from collections import Counter
from typing import Dict, List, NamedTuple, Tuple

try:
    from . import story
except ImportError:         # used as a plain module by the tools
    import story

PACKAGES: Tuple[Tuple[float, float, float, str], ...] = (
    (1287.02, 292.76, 13.82, "Harwood"),
    (722.17, 249.19, 3.83, "Harwood"),
    (971.04, 197.93, 2.71, "Harwood"),
    (1142.48, 68.04, 0.51, "Harwood"),
    (908.86, 10.88, 14.12, "Harwood"),
    (1512.27, 21.02, 5.57, "Portland Beach"),
    (1159.89, -75.87, 13.58, "Harwood"),
    (1256.88, -138.59, 14.4, "Saint Mark's"),
    (922.52, -167.11, 4.98, "Hepburn Heights"),
    (1148.03, -255, 21.85, "Saint Mark's"),
    (944.54, -274.63, 9.05, "Hepburn Heights"),
    (1627.24, -272.5, 21.35, "Portland Beach"),
    (889.5, -300.21, 8.76, "Red Light District"),
    (1012.17, -345.3, 14.9, "Red Light District"),
    (1254.67, -315.84, 34.72, "Saint Mark's"),
    (1444.56, -282.86, 38.68, "Portland Beach"),
    (1646.57, -350.35, 6.51, "Portland Beach"),
    (1081.95, -402.48, 14.87, "Saint Mark's"),
    (1149.7, -379.59, 26.93, "Saint Mark's"),
    (825.93, -399.22, 15.67, "Red Light District"),
    (1321.55, -465.75, 54.53, "Saint Mark's"),
    (1319.2, -535.67, 39.3, "Portland View"),
    (773.21, -586.65, 27.93, "Chinatown"),
    (1099.09, -572.32, 14.73, "Portland View"),
    (1178.73, -566.11, 27.32, "Portland View"),
    (1576.76, -644.86, 19.95, "Portland Harbor"),
    (874.65, -659.55, 14.97, "Chinatown"),
    (1595.06, -700.58, 15.56, "Portland Harbor"),
    (1203.06, -706.73, 15.04, "Portland View"),
    (1214.2, -816.75, 21.96, "Trenton"),
    (1010.57, -867.5, 15.28, "Chinatown"),
    (1402.59, -862.7, 29.77, "Portland Harbor"),
    (1246.94, -913.47, 22.7, "Trenton"),
    (792.05, -927.81, 24.23, "Callahan Bridge"),
    (841.65, -932.92, 33.94, "Callahan Bridge"),
    (1534.23, -934.79, 14.23, "Portland Harbor"),
    (1300.37, -954.67, 14.93, "Trenton"),
    (1391.32, -1024.32, 11.92, "Portland Harbor"),
    (1204.77, -1129.27, 11.86, "Atlantic Quays"),
    (1115.52, -1248.15, 11.8, "Atlantic Quays"),
    (178.98, 175.83, 11.7, "Rockford"),
    (-117.42, 93.59, 21.9, "Aspatria"),
    (295.27, 14.94, 9.77, "Rockford"),
    (539.91, -23.96, 3.28, "Rockford"),
    (365.31, 7.32, 14.87, "Rockford"),
    (369.69, -209.08, 21.33, "Fort Staunton"),
    (244.19, -135.22, -1.7, "Staunton Island"),
    (396.16, -173.41, 25.04, "Fort Staunton"),
    (536.09, -206.42, 8.43, "Fort Staunton"),
    (-180.01, -342.82, 3.16, "Aspatria"),
    (-56.26, -340.3, 16.93, "Aspatria"),
    (375.4, -605.92, 26.17, "Newport"),
    (480.96, -603.74, 14.4, "Newport"),
    (-24.04, -658.52, 38.62, "Belleville Park"),
    (342.16, -854.23, 40.37, "Newport"),
    (166.77, -931.74, 27.09, "Belleville Park"),
    (534.57, -940.26, 41.72, "Callahan Bridge"),
    (297.2, -1320.45, 28.32, "Torrington"),
    (97.36, -1430.04, 31.68, "Bedford Point"),
    (253.71, -1554.09, 27.04, "Torrington"),
    (-120.8, -1175.08, 25.93, "Bedford Point"),
    (174.92, -1252.93, 32.28, "Bedford Point"),
    (438.17, -870.74, 16.16, "Newport"),
    (490.16, -1426.32, 26.13, "Torrington"),
    (93.13, -723.72, 31.59, "Belleville Park"),
    (425.18, -374.08, 26.07, "Fort Staunton"),
    (302, -319.88, 30.6, "Fort Staunton"),
    (398.71, -7.39, 11.5, "Rockford"),
    (709.67, -282.09, 2.47, "Portland"),
    (265.51, -835.62, 27.01, "Newport"),
    (-756.44, -569.69, 19.24, "Francis Intl. Airport"),
    (-1096.98, -842.63, 11.12, "Francis Intl. Airport"),
    (-413.85, -139.61, 2.42, "Wichita Gardens"),
    (-1102.79, -68.79, 46.24, "Pike Creek"),
    (-658.09, 649.08, 78.3, "Cedar Grove"),
    (-1396.65, 279.89, 63, "Shoreside Vale"),
    (-1073.62, 36.2, 49.16, "Pike Creek"),
    (-1042.93, -690.71, 18.74, "Francis Intl. Airport"),
    (-801.46, 122.61, 27.71, "Cedar Grove"),
    (-1089.33, -605.08, 19.07, "Francis Intl. Airport"),
    (-519.55, -67.8, 3.86, "Wichita Gardens"),
    (-956.36, -149.19, 50.67, "Pike Creek"),
    (-1047.26, -142.35, 33.78, "Pike Creek"),
    (-1142.87, 332.98, 3.41, "Cochrane Dam"),
    (-1183.59, -613.89, 14.96, "Francis Intl. Airport"),
    (-1130.59, -194.5, 58.01, "Pike Creek"),
    (-632.4, -584.18, 18.85, "Francis Intl. Airport"),
    (-524.23, 301.29, 70.15, "Cedar Grove"),
    (-412.6, 155.45, 26.56, "Cedar Grove"),
    (-1182.68, -305.1, 41.12, "Francis Intl. Airport"),
    (-1087.1, 445.89, 23.61, "Cochrane Dam"),
    (-1237.9, 67.76, 68.71, "Pike Creek"),
    (-977.48, -1292.52, 3.35, "Francis Intl. Airport"),
    (-730.17, -271.01, 18.45, "Francis Intl. Airport"),
    (-193.52, 216.95, 3.67, "Shoreside Vale"),
    (-848.46, -698.1, 10.92, "Francis Intl. Airport"),
    (-1076, 208.19, 3.73, "Cochrane Dam"),
    (-800.24, -94.97, 4.87, "Wichita Gardens"),
    (-1183.42, -45.02, 53.12, "Pike Creek"),
    (-1412.76, -612.61, 11.08, "Francis Intl. Airport"),
)

RAMPAGES: Tuple[Tuple[float, float, float, str], ...] = (
    (861.75, -663.76, 15.63, "Chinatown"),
    (849, -476, 15.2, "Chinatown"),
    (967.45, -65, 7.75, "Harwood"),
    (1344, -383, 47.6, "Saint Mark's"),
    (1184, -146, 14.75, "Saint Mark's"),
    (1253.78, -530.23, 29.85, "Portland View"),
    (189.84, -642.3, 28, "Belleville Park"),
    (104, -962.75, 28.75, "Belleville Park"),
    (244.32, -1188.05, 20.05, "Torrington"),
    (130.25, -41, 17, "Rockford"),
    (65.01, -1589.96, 28.34, "Bedford Point"),
    (47, -640.6, 28.9, "Belleville Park"),
    (-163.5, -1406.5, 25.9, "Bedford Point"),
    (-1082.5, -24.5, 49, "Pike Creek"),
    (-1205.5, 551, 68.5, "Cochrane Dam"),
    (-848.75, -184.5, 41.86, "Pike Creek"),
    (-1040.82, -271.38, 49.78, "Francis Intl. Airport"),
    (-501, -44.5, 3.9, "Wichita Gardens"),
    (-458.21, 287.37, 73.4, "Cedar Grove"),
    (-544.1, 34.3, 3.93, "Wichita Gardens"),
)

STUNTS: Tuple[Tuple[float, float, float, str], ...] = (
    (1484, -614.1, 12, "Portland Harbor"),
    (1284.4, -814.2, 18, "Trenton"),
    (892.22, -1133.5, 15.36, "Callahan Point"),
    (797.3, -873.9, 25.6, "Chinatown"),
    (1177.6, -639.4, 30.1, "Portland View"),
    (1408.7, -925.5, 16, "Portland Harbor"),
    (921.3, -1001, 17.1, "Callahan Point"),
    (777.84, 141.82, 12.72, "Harwood"),
    (1370.43, -506.7, 54.25, "Saint Mark's"),
    (1015.24, -329.3, 19.75, "Red Light District"),
    (929.22, 20.93, 30.02, "Harwood"),
    (-1251.19, 22.03, 62.82, "Pike Creek"),
    (-1075.17, -205.36, 44.65, "Pike Creek"),
    (-999.2, -45.1, 51.3, "Pike Creek"),
    (-954.7, -145.9, 52.7, "Pike Creek"),
    (-728.8, 50.3, 21, "Wichita Gardens"),
    (393.7, -1564.22, 27.99, "Torrington"),
    (472.59, -122.01, 19.96, "Fort Staunton"),
    (-109.87, 95.62, 20.16, "Aspatria"),
    (-95.12, -864.81, 28.13, "Belleville Park"),
    (441.17, -1127.87, 19.87, "Torrington"),
    (-221.9, -1358.77, 27.5, "Bedford Point"),
    (-780.3, -127, 38.2, "Wichita Gardens"),
    (-1159.3, 166.46, 72, "Cochrane Dam"),
    (-841.78, 28.78, 4, "Pike Creek"),
    (215.21, 4.63, 5, "Rockford"),
)

STREET_PICKUPS: Tuple[Tuple[int, int, int, int, float, float, float, str], ...] = (
    # variable, model, type, ammunition, x, y, z, area
    (1391, -197, 15, 0, 382.9, -1028.3, 26.1, "Newport"),
    (3774, 270, 15, 10, 1575.3541, -928.5635, 10.3405, "Portland Harbor"),
    (3775, 277, 15, 28, 849.9562, 262.3258, 1.218, "Harwood"),
    (3776, 288, 15, 600, 1214.0735, -921.9109, 19.8312, "Trenton"),
    (3777, 277, 15, 28, 1319.0637, -592.7153, 28.0202, "Portland View"),
    (3778, 263, 15, 0, 1317.1562, -471.8507, 59.4692, "Saint Mark's"),
    (3779, 276, 15, 100, 872.9647, -439.8934, 23.2689, "Red Light District"),
    (3780, 283, 15, 100, 1061.5795, 121.2558, 9.2757, "Harwood"),
    (3781, 281, 15, 100, 1209.0167, -382.2515, 25.3509, "Saint Mark's"),
    (3782, 282, 15, 100, 765.7286, -880.5751, 15.1136, "Chinatown"),
    (3783, 279, 15, 28, 970.247, -1083.1486, 18.3395, "Callahan Point"),
    (3784, -195, 15, 0, 1147.8, -597.1, 14.9, "Portland View"),
    (3785, -195, 15, 0, 1147.8, -585.3, 14.9, "Portland View"),
    (3786, -195, 15, 0, 1091.0765, -410.0207, 14.943, "Saint Mark's"),
    (3787, -195, 15, 0, 861.2933, -988.7817, 5.0137, "Callahan Point"),
    (3788, -195, 15, 0, 1007.7671, -744.6075, 14.9316, "Chinatown"),
    (3789, -195, 15, 0, 933.3644, -848.1053, 14.8306, "Chinatown"),
    (3790, -195, 15, 0, 1315.09, -479.2316, 49.7579, "Saint Mark's"),
    (3791, -195, 15, 0, 1261.2062, -388.7268, 30.5857, "Saint Mark's"),
    (3792, -195, 15, 0, 945.2867, -331.2461, 9.9325, "Red Light District"),
    (3793, -195, 15, 0, 1181.8068, -1114.2314, 11.8192, "Atlantic Quays"),
    (3794, -195, 15, 0, 776.2062, -539.7474, 14.7047, "Chinatown"),
    (3795, -195, 15, 0, 1094.8, -156.0697, 9.7931, "Saint Mark's"),
    (3796, -195, 15, 0, 909.7868, -589.82, 14.97, "Chinatown"),
    (3797, -195, 15, 0, 917.38, -793.19, 15.21, "Chinatown"),
    (3798, -195, 15, 0, 1160.12, -449.09, 22.38, "Saint Mark's"),
    (3799, -195, 15, 0, 1263.81, -611.71, 12.45, "Portland View"),
    (3800, -186, 15, 0, 832.97, -1106.82, 1.79, "Callahan Point"),
    (3801, -186, 15, 0, 1012.5229, -46.9811, 20.6307, "Harwood"),
    (3802, -186, 15, 0, 1291.8702, -888.7045, 20.5486, "Trenton"),
    (3803, -186, 15, 0, 1220.6279, -241.5414, 33.0681, "Saint Mark's"),
    (3804, -186, 15, 0, 761.5017, 210.5676, 3.945, "Harwood"),
    (3805, -186, 15, 0, 928.09, 20.25, 24.04, "Harwood"),
    (3806, -186, 15, 0, 1519.73, -842.86, 11.82, "Portland Harbor"),
    (3807, -222, 15, 0, 936.1985, -401.3772, 25.5053, "Red Light District"),
    (3808, -222, 15, 0, 866.1971, -780.9698, 27.5381, "Chinatown"),
    (3809, -222, 15, 0, 1304.5798, -531.0076, 44.2263, "Portland View"),
    (3810, -222, 15, 0, 1250.0681, -717.5796, 22.0332, "Portland View"),
    (3811, -197, 15, 0, 903.1, -599.7, 17.3, "Chinatown"),
    (3812, -197, 15, 0, 1170.4, -639.5, 32.8, "Portland View"),
    (3813, -197, 15, 0, 1148.8, -398.6, 26.9, "Saint Mark's"),
    (3814, -197, 15, 0, 914.8, -75.3, 12, "Harwood"),
    (3815, -197, 15, 0, 1370.4, -505.2, 53.1, "Saint Mark's"),
    (3816, -197, 15, 0, 1455.2, -818.5, 11.8, "Portland Harbor"),
    (3817, -197, 15, 0, 1136.7, -912.6, 15, "Trenton"),
    (3818, -197, 15, 0, 932.1, -1041.7, 13.1, "Callahan Point"),
    (3819, 272, 15, 10, 1013.2506, -339.3221, 20.0819, "Red Light District"),
    (3820, 269, 15, 0, 1172.8428, -1015.895, 14.8263, "Trenton"),
    (3821, 259, 15, 0, 1275.6833, -742.1165, 14.9406, "Trenton"),
    (3822, 266, 15, 0, 968.26, -684.0123, 14.9329, "Chinatown"),
    (3823, 261, 15, 0, 884.2252, -191.0542, 3.5246, "Hepburn Heights"),
    (3824, 265, 15, 0, 1079.6791, -34.0333, 7.4526, "Harwood"),
    (3825, 285, 15, 14, 955.08, -262.55, 27.55, "Hepburn Heights"),
    (3826, 283, 15, 100, -18.9524, -1526.5205, 26.1041, "Bedford Point"),
    (3827, 277, 15, 28, 106.2819, -1396.906, 21.7753, "Bedford Point"),
    (3828, 268, 15, 0, 108.0139, -1259.8467, 26.1281, "Bedford Point"),
    (3829, 260, 15, 0, 98.1862, -1010.9546, 26.1309, "Bedford Point"),
    (3830, 272, 15, 10, 38.4774, -724.3655, 22.7164, "Belleville Park"),
    (3831, 279, 15, 28, 265.4306, -838.0365, 23.1228, "Newport"),
    (3832, 270, 15, 10, 310.3944, -738.8923, 27.2536, "Newport"),
    (3833, 285, 15, 12, 311.73, -1534.46, 39.78, "Torrington"),
    (3834, -195, 15, 0, 182.9, -16.3, 16.2, "Rockford"),
    (3835, -195, 15, 0, 222.6, 16, 16.2, "Rockford"),
    (3836, -195, 15, 0, -32.8413, -1344.1057, 26.1865, "Bedford Point"),
    (3837, -195, 15, 0, 390.5741, -1253.5378, 27.6281, "Torrington"),
    (3838, -195, 15, 0, -27.2262, 171.8391, 5.5751, "Aspatria"),
    (3839, -195, 15, 0, 198.2314, -546.7467, 28.2009, "Belleville Park"),
    (3840, -195, 15, 0, 168.751, -998.1069, 28.1664, "Belleville Park"),
    (3841, -195, 15, 0, 146.9617, -757.0101, 29.1584, "Belleville Park"),
    (3842, -195, 15, 0, 423.8183, -346.5323, 23.4949, "Fort Staunton"),
    (3843, -195, 15, 0, -84.9804, -299.9669, 16.4524, "Aspatria"),
    (3844, -195, 15, 0, 216.6433, -1577.2633, 26.1221, "Torrington"),
    (3845, -195, 15, 0, -122.7394, -1188.3381, 16.8964, "Bedford Point"),
    (3846, -195, 15, 0, 11.9684, -726.6764, 28.877, "Belleville Park"),
    (3847, -186, 15, 0, 290.6133, -786.8193, 29.2295, "Newport"),
    (3848, -186, 15, 0, 5.3272, -1431.8951, 19.7937, "Bedford Point"),
    (3849, -186, 15, 0, 260.439, 0.111, 16.178, "Rockford"),
    (3850, -186, 15, 0, 38.2445, -512.1957, 26.0557, "Belleville Park"),
    (3851, -186, 15, 0, 201.8351, -1241.1978, 60.1268, "Torrington"),
    (3852, -222, 15, 0, 276.5944, -155.8628, 21.4009, "Fort Staunton"),
    (3853, -222, 15, 0, 268.1842, -610.0472, 38.0891, "Newport"),
    (3854, -222, 15, 0, 396.4189, -882.4804, 32.1255, "Newport"),
    (3855, -222, 15, 0, 147.0902, -1583.8313, 30.8982, "Bedford Point"),
    (3856, -222, 15, 0, 200.2132, -1221.6615, 48.0121, "Torrington"),
    (3857, -197, 15, 0, 265.5, -1537.8, 26.1, "Torrington"),
    (3858, -197, 15, 0, -174, -1343.9, 25.7, "Bedford Point"),
    (3859, -197, 15, 0, -39.1, -656.1, 26.2, "Belleville Park"),
    (3860, -197, 15, 0, -238.9, -127.1, 14, "Aspatria"),
    (3861, -197, 15, 0, 154.5, -150.8, 16.1, "Liberty Campus"),
    (3862, -197, 15, 0, 378.1, -1314.2, 26.2, "Torrington"),
    (3863, -197, 15, 0, 68.1, -772.8, 28.1, "Belleville Park"),
    (3864, -197, 15, 0, 313.2, -216.2, 21.2, "Fort Staunton"),
    (3866, 280, 15, 100, 437.7, -1083.9, 16.12, "Torrington"),
    (3867, 261, 15, 0, -55.8904, -265.8589, 16.1281, "Aspatria"),
    (3868, 284, 15, 100, -301.5032, -139.1584, 1.6235, "Aspatria"),
    (3869, 286, 15, 50, 392.4203, -56.833, 25.7811, "Rockford"),
    (3870, 259, 15, 0, 405.938, -243.803, 21.3091, "Fort Staunton"),
    (3871, 272, 15, 12, -42.4, -422.1, 16.2, "Belleville Park"),
    (3872, 264, 15, 0, -83.87, -478.29, 16.4, "Belleville Park"),
    (3873, -195, 15, 0, 487.7129, -758.0341, 16.4126, "Newport"),
    (3874, -186, 15, 0, 514.26, -679.7969, 16.6312, "Newport"),
    (3875, 289, 15, 100, -863.1848, -757.9162, 23.768, "Francis Intl. Airport"),
    (3876, 275, 15, 18, -756.5439, -621.7545, 19.2025, "Francis Intl. Airport"),
    (3877, 263, 2, 0, -667.5226, -759.7565, 7.8716, "Francis Intl. Airport"),
    (3878, 272, 2, 10, -227.7404, 330.8559, 3.4584, "Shoreside Vale"),
    (3879, 284, 15, 100, -504.8114, -12.5266, 3.8213, "Wichita Gardens"),
    (3880, 278, 15, 28, -434.2407, 111.9239, 15.6619, "Cedar Grove"),
    (3881, 279, 15, 28, -629.2026, -3.3203, 18.8226, "Wichita Gardens"),
    (3882, 282, 15, 100, -856.1108, 186.1089, 4.2748, "Cedar Grove"),
    (3883, 291, 15, 10, -1217.9457, 332.5806, 31.0024, "Cochrane Dam"),
    (3884, -195, 15, 0, -1247.5, -79.5, 58.8, "Pike Creek"),
    (3885, -195, 15, 0, -1247.5, -82.5, 58.8, "Pike Creek"),
    (3886, -195, 15, 0, -490.4207, 53.5065, 3.8915, "Wichita Gardens"),
    (3887, -195, 15, 0, -222.4578, 333.0189, 3.4584, "Shoreside Vale"),
    (3888, -195, 15, 0, -1165.5192, 259.1976, 3.9139, "Cochrane Dam"),
    (3889, -195, 15, 0, -627.5106, -723.5583, 18.9172, "Francis Intl. Airport"),
    (3890, -195, 15, 0, -946.4, -185.72, 33.81, "Pike Creek"),
    (3891, -195, 15, 0, -1110.1927, 538.6393, 68.5348, "Cochrane Dam"),
    (3892, -195, 15, 0, -741.189, -748.69, 9.99, "Francis Intl. Airport"),
    (3893, -195, 15, 0, -1191.48, -101.53, 44.11, "Pike Creek"),
    (3895, -222, 15, 0, -885.7515, 586.2527, 93.9698, "Cochrane Dam"),
    (3896, -222, 15, 0, -1099.4438, -32.0758, 48.8218, "Pike Creek"),
    (3897, -222, 15, 0, -666.5782, 1.2713, 18.8946, "Wichita Gardens"),
    (3898, -186, 15, 0, -771.9059, 293.3138, 54.0111, "Cedar Grove"),
    (3899, -186, 15, 0, -1011.652, -17.8573, 48.8084, "Pike Creek"),
    (3900, -186, 15, 0, -411.7242, 30.1162, 4.0769, "Wichita Gardens"),
    (3901, -186, 15, 0, -1183.2769, -511.6993, 11.0766, "Francis Intl. Airport"),
    (3902, -186, 15, 0, -1176.2668, 139.1, 68.73, "Cochrane Dam"),
    (3903, -186, 15, 0, -835.21, -464.96, 11.11, "Francis Intl. Airport"),
    (3904, -197, 15, 0, -936.9, 272.2, 33.8, "Cochrane Dam"),
    (3905, -197, 15, 0, -649.5, -85.5, 12.5, "Wichita Gardens"),
    (3906, -197, 15, 0, -1079.6, 77.8, 49.2, "Pike Creek"),
    (3907, -197, 15, 0, -1213.7, -243.7, 50.9, "Pike Creek"),
    (3908, -197, 15, 0, -878.9, -199.7, 33.8, "Pike Creek"),
    (3909, -197, 15, 0, -957.1, -437.1, 11.1, "Francis Intl. Airport"),
    (3910, 284, 15, 100, -1109.3735, 117.0505, 58.7657, "Cochrane Dam"),
    (3911, 268, 15, 0, -885.5044, -152.4599, 51.4252, "Pike Creek"),
    (3912, 291, 15, 10, -489.2711, 322.748, 71.6172, "Cedar Grove"),
    (3913, 287, 15, 10, -520.0508, -632.5208, 11.1048, "Francis Intl. Airport"),
    (3914, 269, 15, 0, -1209.3912, -8.406, 53.2002, "Pike Creek"),
    (3915, 285, 15, 20, -890.2748, 585.0178, 93.9686, "Cochrane Dam"),
    (3916, 285, 15, 20, -697.28, -185.45, 9.9, "Wichita Gardens"),
)

# The rewards that lie in the three safe houses: (name, model, ammunition, the original's own flag for it, hidden packages it
# takes, places in Saint Mark's, Newport and Cedar Grove). The M60 is the reward for all rampages, the bat for a mission.
HIDEOUT_PICKUPS: Tuple[Tuple[str, int, int, int, int, Tuple[Tuple[float, float, float], ...]], ...] = (
    ("Pistol", 274, 24, 111, 10, ((1148.87, -247.01, 16.96), (282.795, -443.81, 25.8), (-833.315, 299.525, 40.0))),
    ("Shotgun", 277, 32, 112, 20, ((1148.87, -245.01, 16.96), (280.795, -443.81, 25.8), (-835.015, 301.025, 40.0))),
    ("Body Armour", -186, 0, 113, 30, ((1148.87, -243.01, 16.96), (278.795, -443.81, 25.8), (-836.715, 302.525, 40.0))),
    ("SMG", 284, 120, 114, 40, ((1148.87, -241.01, 16.96), (276.795, -443.81, 25.8), (-838.415, 304.025, 40.0))),
    (".357", 275, 24, 115, 50, ((1148.87, -239.01, 16.96), (284.795, -450.51, 25.8), (-840.115, 305.525, 40.0))),
    ("M4", 280, 150, 116, 60, ((1148.87, -237.01, 16.96), (282.795, -450.51, 25.8), (-841.815, 307.025, 40.0))),
    ("Laser Scope Sniper Rifle", 286, 28, 117, 70, ((1148.87, -235.01, 16.96), (280.795, -450.51, 25.8), (-819.645, 287.535, 40.0))),
    ("Flamethrower", 288, 700, 118, 80, ((1150.1497, -226.0356, 16.96), (278.795, -450.51, 25.8), (-817.945, 286.035, 40.0))),
    ("Rocket Launcher", 287, 8, 119, 90, ((1153.1497, -226.0356, 16.96), (276.795, -450.51, 25.8), (-816.245, 284.535, 40.0))),
    ("M60", 289, 150, 212, 0, ((1154.54, -228.87, 16.96), (276.36, -446.86, 25.8), (-847.96, 313.11, 40.0))),
    ("Baseball Bat", 264, 0, 0, 0, ((1148.87, -257.73, 16.96), (284.795, -443.81, 25.8), (-823.9057, 299.0509, 40.0))),
)

# ---------------------------------------------------------------- names
WEAPON_MODELS: Dict[int, str] = {
    259: "Brass Knuckles", 260: "Chisel", 261: "Hockey Stick", 262: "Nightstick", 263: "Knife", 264: "Baseball Bat",
    265: "Hand Axe", 266: "Meat Cleaver", 267: "Machete", 268: "Katana", 269: "Chainsaw", 270: "Grenades", 271: "Tear Gas",
    272: "Molotov Cocktails", 274: "Pistol", 275: ".357", 276: "AK-47", 277: "Shotgun", 278: "SPAS-12", 279: "Stubby Shotgun",
    280: "M4", 281: "TEC-9", 282: "Micro SMG", 283: "Mac-10", 284: "SMG", 285: "Sniper Rifle", 286: "Laser Scope Sniper Rifle",
    287: "Rocket Launcher", 288: "Flamethrower", 289: "M60", 290: "Minigun", 291: "Remote Grenades", 292: "Camera"}
ARMOUR, HEALTH, BRIBE, ADRENALINE = -186, -195, -197, -222       # models by name in MAIN.SCM's own list
PICKUP_NAMES: Dict[int, str] = {**WEAPON_MODELS, HEALTH: "Health", ARMOUR: "Body Armour", ADRENALINE: "Adrenaline", BRIBE: "Police Bribe"}

# The sixteen vehicles Love Media wants in its garage in Bedford Point, in the order of the game's own list: (model, name)
IMPORTS: Tuple[Tuple[int, str], ...] = (
    (156, "Hearse"), (206, "Faggio"), (207, "Freeway"), (130, "Deimos SP"), (141, "Manana"), (185, "Hellenbach GT"), (186, "Phobos VT"),
    (187, "V8 Ghost"), (189, "Thunder-Rodd"), (205, "PCJ-600"), (136, "Sentinel"), (142, "Infernus"), (160, "Banshee"), (137, "Patriot"),
    (155, "BF Injection"), (131, "Landstalker"))

# What the shops sell: (code, shop, name, price, the slot after which it is in stock). The shops hand their goods over by
# script, so the patcher counts each purchase in a variable of its own; the prices tell it which is which.
AMMU1, AMMU2, PHIL = "Red Light District Ammu-Nation", "Newport Ammu-Nation", "Phil's Army Surplus"
SHOP_GOODS: Tuple[Tuple[int, str, str, int, int], ...] = (
    (1, AMMU1, "Pistol", 240, 50), (2, AMMU1, "Micro SMG", 600, 64),
    (3, AMMU2, "AK-47", 4200, 0), (4, AMMU2, "Sniper Rifle", 6000, 0), (5, AMMU2, "Grenades", 360, 0), (6, AMMU2, "Micro SMG", 600, 0),
    (7, AMMU2, "Body Armour", 240, 0),
    (8, PHIL, "Rocket Launcher", 9000, 95), (9, PHIL, "Shotgun", 1500, 95), (10, PHIL, "M4", 5400, 95), (11, PHIL, "Flamethrower", 5500, 95),
    (12, PHIL, "Minigun", 10000, 114))
# The script knows a third Ammu-Nation, in Pike Creek, but nothing ever starts its part: there is nothing to buy there.

# The clothes: (the game's number, name, how the original gives it). The way is a slot that has to be passed, a check of the
# side missions, or nothing: then the original never gives it. Numbers 0 and 1 are in the wardrobe from the start.
OUTFITS: Tuple[Tuple[int, str, object], ...] = (
    (2, "Overalls", 53), (3, "Avenging Angel", 56), (4, "Chauffeur", 57), (5, "Lawyer", 98), (6, "Tuxedo", 116), (7, "The King", None),
    (8, "Cox Mascot", "Slash TV: second win"), (9, "Underwear", "All Unique Stunts"), (10, "Hero", "Avenging Angels: all three"),
    (11, "Dragon", 89), (12, "Antonio", 81), (13, "Sweats", 82), (14, "Goodfella", 80), (15, "Wiseguy", 86))

# ---------------------------------------------------------------- the checks
STORY, SIDE_MISSION, PACKAGE, PACKAGE_REWARD, RAMPAGE, STUNT, IMPORT, SIDE_JOB, STREET_WEAPON, STREET_ITEM, HIDEOUT, GUN_SHOP, OUTFIT = \
    CATEGORIES = ("story", "side_mission", "package", "package_reward", "rampage", "stunt", "import", "side_job",
                  "street_weapon", "street_item", "hideout", "gun_shop", "outfit")


class Check(NamedTuple):
    code: int
    name: str
    category: str
    island: int
    number: int                 # within its category: slot, mission, package...
    variable: int = 0           # done when this variable of the game reaches `least`; 0 if it is something else
    least: int = 1
    places: Tuple[Tuple[float, float, float], ...] = ()     # where the pickup lies
    needs_item: str = ""        # an item without which it cannot be there
    reward: int = 0             # what the original pays for it
    own: str = ""               # like `variable`, but one of the patch's own counters (missions.State)
    after: int = 0              # the slot that has to be passed first
    story: int = 0              # the same, but only if side content opens with the story
    collects: str = ""          # it takes `amount` of this collectible
    amount: int = 0


CONTACT_NAMES = {"salvatore2": "Salvatore Leone", "salvatore3": "Salvatore Leone", "donald2": "Donald Love"}
_BEFORE = {"salvatore2": ("salvatore",), "salvatore3": ("salvatore", "salvatore2"), "donald2": ("donald",)}


def contact_name(key: str) -> str:
    return CONTACT_NAMES.get(key) or story.CONTACT[key].name


def story_check(number: int) -> str:
    """A marker by the person it belongs to and the mission the original has there: "Salvatore Leone 9: A Walk in the Park"."""
    slot = story.SLOT[number]
    row = [s.number for s in story.contact_slots(slot.contact)]
    before = sum(len(story.contact_slots(k)) for k in _BEFORE.get(slot.contact, ()))
    return f"{contact_name(slot.contact)} {before + row.index(number) + 1}: {slot.name}"


# Side content that the original opens in the course of its story: (how the names of the checks begin, the slot after which it is
# there). What only waits for another island is not here, because all islands are open.
WITH_STORY: Tuple[Tuple[str, int], ...] = (
    ("Car Salesman", 49), ("Avenging Angels", 55),
    ("Street Race: Low-Rider Rumble", 73), ("Street Race: Deimos Dash", 73), ("Street Race: Wi-Cheetah Run", 73),
    ("Street Race: Red Light Racing", 78), ("Street Race: Torrington TT", 78), ("Street Race: Gangsta GP", 78),     # with motorbikes
    ("Slash TV", 53), ("Karmageddon Rampage", 101))


def opened_after(name: str) -> int:
    """The slot after which the original opens something; 0 for the start."""
    return next((slot for begins, slot in WITH_STORY if name.startswith(begins)), 0)


def good(code: int) -> str:
    """The patch's own counter for something bought in a shop."""
    return f"sold_{code}"


class Collectible(NamedTuple):
    """What is counted, "3 of 100". Each one is an item, and only the received ones count: its place just sends a check."""
    item: str
    category: str       # the checks at the places
    count: int


COLLECTIBLES: Tuple[Collectible, ...] = (Collectible("Hidden Package", PACKAGE, len(PACKAGES)),)


def _make() -> List[Check]:
    checks: List[Check] = []
    add = checks.append
    portland, staunton, shoreside = story.PORTLAND, story.STAUNTON, story.SHORESIDE
    for s in story.SLOTS:
        add(Check(100 + s.number, story_check(s.number), STORY, story.CONTACT[s.contact].island, s.number, own=f"passed_{s.number}",
                  reward=s.money))

    # what these and the jobs pay stays in the game: they can be done again and again
    for code, name, island, flag in (
            (301, "RC Triad Take-Down", portland, 273), (302, "Thrashin' RC", portland, 222), (303, "Ragin' RC", staunton, 223),
            (304, "Chasin' RC", shoreside, 224), (305, "GO GO Faggio", staunton, 316), (306, "Karmageddon Rampage", staunton, 317),
            (307, "Wong Side of the Tracks", portland, 265), (308, "Scooter Shooter", portland, 283),
            (309, "AWOL Angel", shoreside, 286), (310, "9mm Mayhem", portland, 281),
            (311, "Scrapyard Challenge: more than 20", portland, 278), (312, "Scrapyard Challenge: more than 30", portland, 279),
            (313, "Slash TV", portland, 275), (314, "Slash TV: second win", portland, 288),
            (315, "Avenging Angels in Portland", portland, 261), (316, "Avenging Angels in Staunton Island", staunton, 262),
            (317, "Avenging Angels in Shoreside Vale", shoreside, 263), (318, "Avenging Angels: all three", 0, 260)):
        add(Check(code, name, SIDE_MISSION, island, code - 300, flag))
    for i, (name, island) in enumerate((("Low-Rider Rumble", portland), ("Deimos Dash", staunton), ("Wi-Cheetah Run", shoreside),
                                        ("Red Light Racing", portland), ("Torrington TT", staunton), ("Gangsta GP", shoreside)), 1):
        add(Check(320 + i, f"Street Race: {name}", SIDE_MISSION, island, 20 + i, own=f"race_{i}"))
    for i, flag in enumerate((*range(389, 398), 399), 1):
        add(Check(330 + i, f"Bumps & Grinds: Course {i}", SIDE_MISSION, portland, 30 + i, flag))

    for i, (x, y, z, area) in enumerate(PACKAGES, 1):
        add(Check(400 + i, f"Hidden Package {i} ({area})", PACKAGE, story.island_at(x, y), i, places=((x, y, z),), reward=250))
    for i in range(1, 11):
        add(Check(500 + i, f"{10 * i} Hidden Packages", PACKAGE_REWARD, 0, 10 * i, 561, 10 * i, reward=50000 * (i == 10),
                  collects="Hidden Package", amount=10 * i))
    for i, (x, y, z, area) in enumerate(RAMPAGES, 1):
        add(Check(520 + i, f"Rampage {i} ({area})", RAMPAGE, story.island_at(x, y), i, 162 + i, reward=50 * i))
    add(Check(541, "All Rampages", RAMPAGE, 0, 21, 212))
    for i, (x, y, z, area) in enumerate(STUNTS, 1):
        add(Check(550 + i, f"Unique Stunt {i} ({area})", STUNT, story.island_at(x, y), i, 182 + i, reward=250))
    add(Check(577, "All Unique Stunts", STUNT, 0, 27, 287, reward=10000))
    for i, (_, car) in enumerate(IMPORTS):
        add(Check(601 + i, f"Love Media Car List: {car}", IMPORT, staunton, i + 1, 421 + i))

    n = 650
    for what, variable, own, steps in (
            ("Taxi Driver: {} fares", 218, "", (10, 25, 50, 75, 100)),
            ("Paramedic: level {}", 0, "level_ambulance", (2, 4, 6, 8, 10, 12)),
            ("Firefighter: level {}", 0, "level_fire", (2, 4, 6, 8, 10, 12)),
            ("Vigilante: level {}", 0, "level_vigilante", (2, 4, 6, 8, 10, 12)),
            ("Tour Guide: {} tours", 460, "", (3, 6, 9))):
        for step in steps:
            n += 1
            add(Check(n, what.format(step), SIDE_JOB, 0, step, variable, step, own=own))
    more = [("Tour Guide: 12 tours", 0, 459, 1), ("Noodle Punk", portland, 276, 1), ("Well Snacked Pizza", staunton, 443, 1),
            ("Trash Dash in Portland", portland, 219, 1), ("Trash Dash in Staunton Island", staunton, 220, 1),
            ("Trash Dash in Shoreside Vale", shoreside, 221, 1)]
    more += [(f"Car Salesman: round {i}", portland, 272, i + 1) for i in range(1, 6)] + [("Car Salesman: round 6", portland, 267, 1)]
    more += [(f"Bike Salesman: {count} of the {ordinal} bike", staunton, 439 + k, count)
             for k, ordinal in enumerate(("first", "second", "third", "fourth")) for count in (5, 10)]
    more += [("Bike Salesman: ten of each", staunton, 438, 1)]
    for i, (name, island, variable, least) in enumerate(more, 1):
        add(Check(680 + i, name, SIDE_JOB, island, least, variable, least))

    together = Counter((PICKUP_NAMES[row[1]], row[7]) for row in STREET_PICKUPS)
    seen: Counter = Counter()
    for variable, model, _, _, x, y, z, area in STREET_PICKUPS:
        name = PICKUP_NAMES[model]
        seen[name, area] += 1
        label = f"{name} ({area})" + (f" {seen[name, area]}" if together[name, area] > 1 else "")
        code = 1000 + (variable - 3774 if variable > 3000 else 199)
        add(Check(code, label, STREET_WEAPON if model in WEAPON_MODELS else STREET_ITEM, story.island_at(x, y), variable,
                  places=((x, y, z),)))
    for i, (name, *_, places) in enumerate(HIDEOUT_PICKUPS, 1):
        add(Check(1200 + i, f"Safe House: {name}", HIDEOUT, 0, i, places=places, needs_item=f"Safe House {name}"))
    for number, name, way in OUTFITS:
        add(Check(1220 + number, f"Worn: {name}", OUTFIT, 0, number, own=f"worn_{number}",
                  story=way if isinstance(way, int) else opened_after(way or "")))
    for code, shop, name, price, after in SHOP_GOODS:
        add(Check(1240 + code, f"{shop}: {name}", GUN_SHOP, SHOP_ISLANDS[shop], code, own=good(code), after=after))
    return [c if c.story else c._replace(story=opened_after(c.name)) for c in checks]


SHOP_ISLANDS = {AMMU1: story.PORTLAND, AMMU2: story.STAUNTON, PHIL: story.STAUNTON}

CHECKS: Tuple[Check, ...] = tuple(_make())
CHECK_BY_NAME: Dict[str, Check] = {c.name: c for c in CHECKS}
BIT: Dict[str, int] = {c.name: i for i, c in enumerate(CHECKS)}
# the patch's own counters behind some of the checks; the slots' own marks are named in missions.State
OWN_COUNTERS: Tuple[str, ...] = tuple(dict.fromkeys(c.own for c in CHECKS if c.own and not c.own.startswith("passed_")))

# The switches behind items: (name of the item, what it is, its number there). Their places here are the numbers of
# the grant variables (missions.State.grant).
SAFE_HOUSE = "safe house"
GRANTS: Tuple[Tuple[str, str, int], ...] = tuple((f"Safe House {row[0]}", SAFE_HOUSE, i) for i, row in enumerate(HIDEOUT_PICKUPS))


def _check() -> None:
    if len({c.code for c in CHECKS}) != len(CHECKS) or len(CHECK_BY_NAME) != len(CHECKS):
        raise ValueError("two checks share a code or a name")
    for c in CHECKS:
        if bool(c.places) + bool(c.variable) * (c.category not in (STREET_WEAPON, STREET_ITEM)) + bool(c.own) != 1:
            raise ValueError(f"{c.name}: exactly one of a variable, a counter and a place")
        if {c.after, c.story} - {0} - set(story.SLOT):
            raise ValueError(f"{c.name} waits for something that does not exist")
    unused = [begins for begins, _ in WITH_STORY if not any(c.name.startswith(begins) for c in CHECKS)]
    if unused:
        raise ValueError(f"no check is called {unused}")
    spots = [p for c in CHECKS for p in c.places]
    for i, a in enumerate(spots):
        for b in spots[:i]:
            if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5 and abs(a[2] - b[2]) < 0.5:
                raise ValueError(f"two pickups in one place: {a}")


_check()

# The weapons that are items: (name, the game's number, ammunition, how often)
WEAPONS: Tuple[Tuple[str, int, int, int], ...] = (
    ("Brass Knuckles", 1, 1, 1), ("Baseball Bat", 6, 1, 1), ("Machete", 9, 1, 1), ("Katana", 10, 1, 2), ("Chainsaw", 11, 1, 2),
    ("Pistol", 17, 120, 4), (".357", 18, 48, 4), ("Shotgun", 19, 50, 4), ("SPAS-12", 20, 40, 4), ("Stubby Shotgun", 21, 40, 4),
    ("TEC-9", 22, 200, 4), ("Micro SMG", 23, 240, 4), ("Mac-10", 24, 240, 4), ("SMG", 25, 240, 4), ("M4", 26, 210, 4),
    ("AK-47", 27, 210, 4), ("Sniper Rifle", 28, 25, 3), ("Laser Scope Sniper Rifle", 29, 25, 2), ("Rocket Launcher", 30, 8, 2),
    ("Flamethrower", 31, 500, 2), ("M60", 32, 200, 2), ("Minigun", 33, 500, 1), ("Molotov Cocktails", 15, 10, 3),
    ("Grenades", 12, 10, 3), ("Remote Grenades", 13, 10, 2))

# What a side job gives for good, and the check that stands at its end. The items are called "Upgrade: ..."
UPGRADES: Tuple[Tuple[str, str], ...] = (
    ("Never Get Tired", "Paramedic: level 12"),
    ("Fireproof", "Firefighter: level 12"),
    ("More Armour", "Vigilante: level 12"),
    ("More Health 1", "Noodle Punk"),
    ("More Health 2", "Well Snacked Pizza"),
    ("Keep Money When Busted", "Avenging Angels in Staunton Island"),
)
