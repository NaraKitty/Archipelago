"""Everything in Grand Theft Auto: Vice City Stories that can be a check, and everything the pickups and rewards can give.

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

# the red balloons
BALLOONS: Tuple[Tuple[float, float, float, str], ...] = (
    (-1028.81, -1100.82, 34.59, "Viceport"),
    (-1254.66, -1055.04, 19.47, "Escobar International"),
    (-1260.2, -1271.91, 22.76, "Escobar International"),
    (-1382.07, -851.99, 19.13, "Escobar International"),
    (-1772.52, -510.6, 38.96, "Escobar International"),
    (-1147.19, -454.13, 24.2, "Little Havana"),
    (-1591.16, -302.49, 26.11, "Fort Baxter"),
    (-1132.15, -637.45, 19.49, "Little Havana"),
    (-1022.37, -345.83, 13.88, "Little Havana"),
    (-1135.9, -1367.85, 19.31, "Viceport"),
    (-848.43, -1496.52, 33.58, "Viceport"),
    (-663.79, -1288.32, 34.94, "Viceport"),
    (-845.72, -893.93, 26.48, "Little Havana"),
    (-860.82, -689.55, 32.19, "Little Havana"),
    (-1757.01, -187.23, 36.53, "Fort Baxter"),
    (-852.59, -632.76, 23.74, "Little Havana"),
    (-507.79, -422.28, 15.37, "Starfish Island"),
    (-341.42, -598.47, 31.36, "Starfish Island"),
    (-16.34, 1222.55, 23.7, "Prawn Island"),
    (-1194.28, -327.7, 14.16, "Little Havana"),
    (-1180.93, -86.54, 20.68, "Little Haiti"),
    (-1202.01, -49.55, 10.07, "Little Haiti"),
    (-1175.18, 103.1, 16.16, "Little Haiti"),
    (-1291.35, 99.47, 24.84, "Little Haiti"),
    (-1097.69, 294.95, 20.11, "Little Haiti"),
    (-913.54, 202.92, 20.49, "Little Haiti"),
    (-818.62, 320.41, 23.85, "Little Haiti"),
    (-912.97, 53.28, 11.9, "Little Haiti"),
    (-968.44, -142.67, 11.87, "Little Haiti"),
    (-785.6, 410.94, 16.83, "Little Haiti"),
    (-837.86, 598.14, 14.44, "Downtown"),
    (-652.32, 666.02, 25.69, "Downtown"),
    (-694.52, 716.23, 25.94, "Downtown"),
    (-768.04, 891.89, 18.27, "Downtown"),
    (-890.95, 826.55, 32.87, "Downtown"),
    (-1250.17, 1493.91, 47.16, "Downtown"),
    (-889.74, 1531.86, 25.19, "Downtown"),
    (-852.52, 1460.12, 29.14, "Downtown"),
    (-914.83, 1344.54, 70.17, "Downtown"),
    (-778.94, 1110.04, 36.51, "Downtown"),
    (-586.18, 1175.24, 29.48, "Downtown"),
    (-534.73, 954.27, 90.54, "Downtown"),
    (-489.37, 821.72, 46.51, "Downtown"),
    (-325.77, 1107.7, 36.41, "Downtown"),
    (-292.17, 1277.54, 27.78, "Downtown"),
    (-447.68, 1287.74, 18.53, "Downtown"),
    (-637.35, 1455.07, 29.48, "Downtown"),
    (-476.75, 984.35, 40.86, "Downtown"),
    (36.7, 1159.47, 28.76, "Prawn Island"),
    (-72.14, 1029.25, 26.15, "Prawn Island"),
    (59.06, 914.16, 21.08, "Prawn Island"),
    (274.36, 990.51, 15.5, "Vice Point"),
    (397.33, 1077.77, -186.22, "Vice Point"),
    (407.7, 1047.88, -196.17, "Vice Point"),
    (471.24, -1716.14, 55.87, "Ocean Beach"),
    (202.58, 1237.73, 34.44, "Vice Point"),
    (530.63, 1320.54, 32.79, "Vice Point"),
    (602.54, 893.93, 26.35, "Vice Point"),
    (511.19, 765.9, 24.2, "Vice Point"),
    (331.07, 720.34, 19.24, "Vice Point"),
    (441.05, 607, 16.96, "Vice Point"),
    (577.28, 457.94, 11.02, "Vice Point"),
    (586.22, 594.91, 32.39, "Vice Point"),
    (416.79, 516.94, 14.57, "Vice Point"),
    (189.86, 379.58, 14.4, "Vice Point"),
    (302.35, 387.21, 36.03, "Vice Point"),
    (96.46, 552.3, 32.08, "Leaf Links"),
    (374.36, 262.95, 24.91, "Vice Point"),
    (472.63, 263.14, 24.46, "Vice Point"),
    (483.03, 444.28, 18.22, "Vice Point"),
    (453.14, 114.07, 17.51, "Vice Point"),
    (538.34, 69.86, 38.46, "Vice Point"),
    (555.75, -121.81, 15.53, "Vice Point"),
    (346.61, -249.44, 21.73, "Vice Point"),
    (293.1, -268.3, 12.58, "Vice Point"),
    (475.22, -316.52, 33.94, "Vice Point"),
    (240.69, -368.72, 14.64, "Washington Beach"),
    (294.51, -452.35, 14.32, "Washington Beach"),
    (141.58, -583.38, 79.07, "Washington Beach"),
    (388.3, -463.78, 34.68, "Washington Beach"),
    (441.28, -618.13, 14.02, "Washington Beach"),
    (432.2, -563.67, 17.79, "Washington Beach"),
    (396.34, -718.78, 25.73, "Washington Beach"),
    (193.24, -892.96, 15.38, "Washington Beach"),
    (258.09, -974.5, 15.82, "Ocean Beach"),
    (276.24, -976.37, 14.78, "Ocean Beach"),
    (158.95, -1276.11, 16.98, "Ocean Beach"),
    (229.38, -1289.37, 33.15, "Ocean Beach"),
    (115.61, -1547.69, 14.38, "Ocean Beach"),
    (88.19, -1500.54, 14.95, "Ocean Beach"),
    (-27.3, -1556.06, 13.79, "Ocean Beach"),
    (-72.6, -1456.25, 12.51, "Ocean Beach"),
    (-136.05, -1417.69, 17.46, "Ocean Beach"),
    (-89.73, -1398.22, 14.37, "Ocean Beach"),
    (-258.4, -1163.66, 20.4, "Viceport"),
    (-198.03, -1088.76, 17.99, "Ocean Beach"),
    (-27.3, -1110.55, 13.74, "Ocean Beach"),
    (10.22, -1230.44, 18.3, "Ocean Beach"),
    (-55.64, -882.11, 23.1, "Washington Beach"),
)

RAMPAGES: Tuple[Tuple[float, float, float, str], ...] = (
    (-1025.25, 1331.91, 8.74, "Downtown"),
    (-663.43, 823.73, 28.88, "Downtown"),
    (-564.7, 699.96, 20.63, "Downtown"),
    (-877.36, 234.45, 6, "Little Haiti"),
    (-516.42, 1362.25, 11.77, "Downtown"),
    (-1122.57, -617.37, 26.04, "Little Havana"),
    (128.19, 343.19, 19.15, "Leaf Links"),
    (-4.67, -1208.36, 13.77, "Ocean Beach"),
    (-838.21, 601.07, 11.03, "Downtown"),
    (-1201.92, -495.94, 13.59, "Little Havana"),
    (-1154.01, -9.73, 16.72, "Little Haiti"),
    (-915.53, 1496.96, 12.01, "Downtown"),
    (69.76, -514.46, 13.69, "Washington Beach"),
    (-859.67, -712.22, 25.23, "Little Havana"),
    (38.71, -976.79, 13.06, "Ocean Beach"),
    (357.24, -693.18, 18.3, "Washington Beach"),
    (44.96, -1470.47, 17.58, "Ocean Beach"),
    (76.06, -1571.3, 10.43, "Ocean Beach"),
    (285.02, -245.82, 14.04, "Vice Point"),
    (-616.29, 794.03, 24.19, "Downtown"),
    (-673.29, 1162.99, 28.17, "Downtown"),
    (457.15, 1326.4, 26.55, "Vice Point"),
    (167.62, 250.58, 11.92, "Vice Point"),
    (552.18, 632.29, 13.44, "Vice Point"),
    (151.74, -909.47, 12.34, "Washington Beach"),
    (-1085.53, -745.31, 12.01, "Little Havana"),
    (-73.14, -1255, 15.73, "Ocean Beach"),
    (223.17, 1317.96, 27.66, "Vice Point"),
    (-349.03, 1189.93, 34, "Downtown"),
    (-886.58, 797.51, 20.7, "Downtown"),
    (10.24, 1088.28, 16.75, "Prawn Island"),
    (-1042.69, -566.81, 17.17, "Little Havana"),
    (-561.95, -548.43, 12.48, "Starfish Island"),
    (415.08, 1090.95, -199.83, "Vice Point"),
    (114.57, -1522.45, 22.43, "Ocean Beach"),
)

STUNTS: Tuple[Tuple[float, float, float, str], ...] = (
    (-732.45, -1328.41, 17.83, "Viceport"),
    (-771.74, -902.95, 13.8, "Viceport"),
    (-1252.33, -498.41, 26.63, "Little Havana"),
    (-804.38, 508.7, 28.22, "Downtown"),
    (-948.31, -1336.37, 32.13, "Viceport"),
    (-736.68, -1187.42, 13.78, "Viceport"),
    (-1039.19, 1231.14, 11.32, "Downtown"),
    (-1061.71, 439.43, 21.96, "Downtown"),
    (-1253.7, -90.82, 13.95, "Little Haiti"),
    (-971.96, -1272.32, 30.7, "Viceport"),
    (-1107.71, 117.52, 13.95, "Little Haiti"),
    (-838.11, 597.81, 16.23, "Downtown"),
    (-996.63, 954.54, 14.58, "Downtown"),
    (-882.45, 797.83, 27.8, "Downtown"),
    (-1381.32, -481.27, 17.36, "Escobar International"),
    (216.31, 1178.7, 30.52, "Vice Point"),
    (496.58, 998.84, 21.9, "Vice Point"),
    (358.48, 1307.46, 48.45, "Vice Point"),
    (571.09, 488.2, 13.22, "Vice Point"),
    (-19.36, 456.31, 11.59, "Leaf Links"),
    (195.05, -911.83, 14.91, "Washington Beach"),
    (160.09, -1408.13, 21.03, "Ocean Beach"),
    (486.23, -1708.86, 11.95, "Ocean Beach"),
    (299.23, -1719.2, 11.96, "Ocean Beach"),
    (464.54, -109.84, 14.45, "Vice Point"),
    (-1236, -1242.93, 33.47, "Escobar International"),
    (-1620.33, -801.2, 17.21, "Escobar International"),
    (-307.21, 1052.98, 22.69, "Downtown"),
    (-606.48, 1405.29, 23.08, "Downtown"),
    (-763.8, -832.7, 12.5, "Little Havana"),
    (-302.3, -1219.6, 7.6, "Viceport"),
    (-1057.1, -707.9, 13.9, "Little Havana"),
    (-448.9, -558.9, 14.8, "Starfish Island"),
    (48.7, -952, 11.3, "Ocean Beach"),
    (329.3, -269.3, 14.4, "Vice Point"),
    (154.9, 640.3, 10.6, "Leaf Links"),
)

STREET_PICKUPS: Tuple[Tuple[int, int, int, int, float, float, float, str], ...] = (
    # variable, model, type, ammunition, x, y, z, area
    (687, -26, 11, 0, -1241.8, -692.6, 18, "Escobar International"),
    (688, -26, 11, 0, -1089.5, -233.8, 11.4, "Little Haiti"),
    (689, -26, 11, 0, -882.2, -989.9, 12.6, "Viceport"),
    (690, -26, 11, 0, -820.6, 519.3, 10.9, "Downtown"),
    (691, -26, 11, 0, -580.4, 956.6, 11, "Downtown"),
    (692, -26, 11, 0, -778.9, 1436, 11.9, "Downtown"),
    (693, -26, 11, 0, 416.9, 991.5, 18.3, "Vice Point"),
    (694, -26, 11, 0, 547.7, -1.5, 14, "Vice Point"),
    (695, -26, 11, 0, 103.7, 245.3, 21.7, "Leaf Links"),
    (696, -26, 11, 0, -9.1, -962.1, 8.4, "Ocean Beach"),
    (697, -26, 11, 0, 193.4, -1580.9, 10.8, "Ocean Beach"),
    (698, -26, 11, 0, 282.1, -697.2, 10.1, "Washington Beach"),
    (699, -8, 11, 0, -1087.3, 1351.1, 9.5, "Downtown"),
    (700, -8, 11, 0, -259.3, 1436.6, 11.4, "Downtown"),
    (701, -8, 11, 0, -605.4, 638.6, 22, "Downtown"),
    (702, -8, 11, 0, -272.1, 1127.1, 9.7, "Downtown"),
    (703, -8, 11, 0, -1202.2, -42.5, 11.9, "Little Haiti"),
    (704, -8, 11, 0, -746.7, 242.6, 17, "Little Haiti"),
    (705, -8, 11, 0, -805.3, -324.5, 8.2, "Little Havana"),
    (706, -8, 11, 0, -1185.8, -559.1, 11.4, "Little Havana"),
    (707, -8, 11, 0, -926, -630.7, 15.9, "Little Havana"),
    (708, -8, 11, 0, -995.2, -834, 6.2, "Little Havana"),
    (709, -8, 11, 0, -1256.7, -1408.2, 8.1, "Escobar International"),
    (710, -8, 11, 0, -1514, -927, 20.8, "Escobar International"),
    (711, -8, 11, 0, 595.9, 702.4, 12.5, "Vice Point"),
    (712, -8, 11, 0, 337.4, 1158, 22.7, "Vice Point"),
    (713, -8, 11, 0, 288.7, 299.6, 13.6, "Vice Point"),
    (714, -8, 11, 0, 543.4, 193.6, 14.5, "Vice Point"),
    (715, -8, 11, 0, 229, -369.7, 10.7, "Washington Beach"),
    (716, -8, 11, 0, -108.3, 934.5, 10.9, "Prawn Island"),
    (717, -8, 11, 0, -68.1, 84.2, 9.6, "Leaf Links"),
    (718, -8, 11, 0, -572.7, -559.9, 12.1, "Starfish Island"),
    (719, -8, 11, 0, -420, -254.3, 10.6, "Starfish Island"),
    (720, -8, 11, 0, 222.2, -810.4, 12.2, "Washington Beach"),
    (721, -8, 11, 0, -183.7, -1399.9, 3.9, "Ocean Beach"),
    (722, -8, 11, 0, -144.6, -1143.4, 13.4, "Ocean Beach"),
    (723, -8, 11, 0, 113.6, -1227.8, 31.3, "Ocean Beach"),
    (724, -8, 11, 0, 160, -1468.3, 10.6, "Ocean Beach"),
    (725, -10, 11, 0, -941.3, 1336.5, 11, "Downtown"),
    (726, -10, 11, 0, -955.3, 1075.4, 11, "Downtown"),
    (728, -10, 11, 0, -560.8, 1164.6, 11.3, "Downtown"),
    (729, -10, 11, 0, -819.2, 1158.3, 11.1, "Downtown"),
    (730, -10, 11, 0, -912.9, 340.3, 11.2, "Little Haiti"),
    (731, -10, 11, 0, -935.8, -114.3, 6.6, "Little Haiti"),
    (732, -10, 11, 0, -1074.7, -135.7, 11.3, "Little Haiti"),
    (733, -10, 11, 0, -940, -464.6, 10.9, "Little Havana"),
    (734, -10, 11, 0, -1145.3, -651.2, 22.6, "Little Havana"),
    (735, -10, 11, 0, -1043.6, -478.1, 17.4, "Little Havana"),
    (736, -10, 11, 0, -1030.6, -711.2, 11.7, "Little Havana"),
    (737, -10, 11, 0, -875.3, -470.3, 11.1, "Little Havana"),
    (738, -10, 11, 0, -845.6, -1132, 11.1, "Viceport"),
    (739, -10, 11, 0, -876.2, -1409.1, 11.7, "Viceport"),
    (740, -10, 11, 0, -1434.2, -926.9, 14.8, "Escobar International"),
    (741, -10, 11, 0, -1158.5, -989.5, 14.8, "Viceport"),
    (742, -10, 11, 0, 198.8, -493.4, 11.4, "Washington Beach"),
    (743, -10, 11, 0, 496.2, -86.6, 10, "Vice Point"),
    (744, -10, 11, 0, 337.6, 1123.8, 18.2, "Vice Point"),
    (745, -10, 11, 0, 481.8, 710.8, 11.3, "Vice Point"),
    (746, -10, 11, 0, 382.9, 364.5, 11, "Vice Point"),
    (747, -10, 11, 0, 6.6, 1062.2, 12.2, "Prawn Island"),
    (748, -10, 11, 0, 181.5, 15.5, 7.8, "Vice Point"),
    (749, -10, 11, 0, -353.3, -416.4, 9.7, "Starfish Island"),
    (750, -10, 11, 0, -648.9, -270.7, 9.5, "Starfish Island"),
    (751, -10, 11, 0, 139, -822.5, 10.4, "Washington Beach"),
    (752, -10, 11, 0, 265.9, -938, 10.4, "Ocean Beach"),
    (753, -10, 11, 0, 225.5, -1140.6, 10.7, "Ocean Beach"),
    (754, -10, 11, 0, -133.1, -980.9, 10.4, "Ocean Beach"),
    (755, -10, 11, 0, -234.4, -1300.8, 9.1, "Ocean Beach"),
    (756, -10, 11, 0, 17.4, -1334.5, 10.4, "Ocean Beach"),
    (757, -10, 11, 0, -73.2, -1540.1, 10.4, "Ocean Beach"),
    (758, -10, 11, 0, -1605, -261.6, 14.6, "Fort Baxter"),
    (759, 354, 11, 100, -906.2, 1512, 16.9, "Downtown"),
    (760, 335, 11, 1, -873.2, 691.6, 11, "Downtown"),
    (761, 348, 11, 100, -653.3, 766.3, 30.9, "Downtown"),
    (762, 346, 11, 28, -448.3, 1254.7, 11.7, "Downtown"),
    (763, 337, 11, 1, -822.5, 584.6, 11, "Downtown"),
    (764, 331, 11, 1, -607.2, 1296.4, 11.7, "Downtown"),
    (765, 332, 11, 1, -797.5, 928.7, 11, "Downtown"),
    (766, 336, 11, 1, -1074.2, 1281.7, 8.7, "Downtown"),
    (767, 349, 11, 28, -891.8, 95.5, 15.9, "Little Haiti"),
    (768, 342, 11, 10, -1004.7, -181.9, 10.9, "Little Haiti"),
    (769, 338, 11, 1, -1202.7, 168.7, 7.9, "Little Haiti"),
    (770, 332, 11, 1, -1291, 77.8, 12.5, "Little Haiti"),
    (771, 339, 11, 1, -1150.4, -411.4, 10.9, "Little Havana"),
    (772, 355, 11, 100, -1068.5, -630.1, 11.1, "Little Havana"),
    (773, 351, 11, 28, -918, -940.4, 12.1, "Viceport"),
    (774, 334, 11, 1, -893.6, -717.9, 11.1, "Little Havana"),
    (775, 367, 11, 1, -663.3, -1292.5, 29.9, "Viceport"),
    (776, 344, 11, 10, -1106.66, -1346.24, 12.73, "Viceport"),
    (777, 338, 11, 1, -647.1, -1338.3, 13.1, "Viceport"),
    (778, 337, 11, 1, -1061.6, -1042.7, 17.5, "Viceport"),
    (779, 353, 11, 100, -1688.3, -1373.7, 14.8, "Escobar International"),
    (780, 363, 11, 10, 332, 715.2, 22.8, "Vice Point"),
    (781, 352, 11, 100, 564, 1296.6, 16.6, "Vice Point"),
    (782, 332, 11, 1, 579, 467.3, 9.7, "Vice Point"),
    (783, 354, 11, 100, 220.8, 261.9, 8.7, "Vice Point"),
    (784, 340, 11, 1, 522, -256.5, 13.8, "Vice Point"),
    (785, 342, 11, 10, 126.2, -555.7, 14.7, "Washington Beach"),
    (786, 346, 11, 28, 427.9, 948, 13.2, "Vice Point"),
    (787, 334, 11, 1, 511.3, 512.9, 12, "Vice Point"),
    (788, 337, 11, 1, 349.1, -243.8, 11.1, "Vice Point"),
    (789, 360, 11, 600, 64.3, 915.7, 10.8, "Prawn Island"),
    (790, 347, 11, 18, -136.8, 1020.3, 7.6, "Prawn Island"),
    (791, 361, 11, 100, -1, 986.2, 18.1, "Prawn Island"),
    (792, 333, 11, 1, -220.8, 504.6, 16.9, "Downtown"),
    (793, 333, 11, 1, 8.6, -233.9, 14.4, "Leaf Links"),
    (794, 333, 11, 1, 95.4, 464.1, 16, "Leaf Links"),
    (795, 333, 11, 1, 82.4, 582.8, 14.5, "Leaf Links"),
    (796, 333, 11, 1, 158.1, 201.5, 12.3, "Leaf Links"),
    (797, 359, 11, 10, -575.2, -451.5, 11.2, "Starfish Island"),
    (798, 355, 11, 100, -378.5, -608, 17.2, "Starfish Island"),
    (799, 357, 11, 14, -358.1, -277.1, 12.3, "Starfish Island"),
    (800, 358, 11, 50, 394.5, -477.9, 23.5, "Washington Beach"),
    (801, 348, 11, 100, 367.8, -695.1, 18.6, "Washington Beach"),
    (802, 336, 11, 1, 70.3, -784.7, 10.4, "Washington Beach"),
    (803, 350, 11, 28, -25.8, -1541.2, 10.4, "Ocean Beach"),
    (804, 351, 11, 28, -18.2, -1062, 10.4, "Ocean Beach"),
    (805, 341, 11, 1, 117, -998.9, 10.9, "Ocean Beach"),
    (806, 347, 11, 18, 49.4, -1557, 10.4, "Ocean Beach"),
    (807, 344, 11, 10, 288.8, -1252.2, 11, "Ocean Beach"),
    (808, 356, 11, 100, -339.1, -1376.5, 8, "Viceport"),
    (809, 331, 11, 1, -23.7, -1513.5, 10.4, "Ocean Beach"),
    (810, 342, 11, 10, -195.7, -1020.6, 10.4, "Ocean Beach"),
)

# The rewards that lie in the four safe houses: (name, model, ammunition, red balloons it takes, places in Fort Baxter, Viceport,
# Little Haiti and Vice Point). The army's barracks have only the first six.
HIDEOUT_PICKUPS: Tuple[Tuple[str, int, int, int, Tuple[Tuple[float, float, float], ...]], ...] = (
    ("Pistol", 346, 28, 10,
     ((-1640.1128, -264.2402, 14.7102), (-822.1302, -1189.5083, 11.2023), (-1101.4597, 356.1192, 11.2674), (245.6682, -148.5966, 9.9127))),
    ("Scorpion", 353, 100, 20,
     ((-1640.1128, -266.2402, 14.7102), (-822.6374, -1187.7821, 11.1979), (-1103.4214, 356.1416, 11.2674), (244.6192, -151.1638, 9.915))),
    ("Stubby Shotgun", 351, 28, 30,
     ((-1640.1128, -268.2402, 14.7102), (-823.3381, -1185.7998, 11.1899), (-1105.3046, 356.1632, 11.2674), (243.5698, -153.4821, 9.915))),
    ("Molotov Cocktails", 344, 10, 40,
     ((-1640.1128, -270.2402, 14.7102), (-823.9941, -1184.2468, 11.1863), (-1107.84, 356.1921, 11.2674), (242.4137, -155.8254, 9.915))),
    ("AK", 348, 100, 50,
     ((-1640.1128, -272.2402, 14.7102), (-824.6699, -1182.4091, 11.18), (-1112.5208, 355.5153, 11.2674), (241.3205, -158.1782, 9.915))),
    ("Body Armour", -8, 0, 60,
     ((-1640.1128, -274.2402, 14.7102), (-825.3792, -1180.4827, 11.1734), (-1112.9229, 353.1634, 11.2674), (240.113, -160.7774, 9.915))),
    ("Flamethrower", 360, 600, 70,
     ((-826.1085, -1178.5007, 11.1667), (-1113.2345, 351.2097, 11.2674), (239.0193, -163.1313, 9.915))),
    ("Equalizer", 347, 18, 80,
     ((-826.9581, -1176.1917, 11.1588), (-1113.5502, 349.2329, 11.2689), (238.0672, -165.1806, 9.915))),
    ("Sniper Rifle", 357, 14, 90,
     ((-827.7285, -1174.0948, 11.1516), (-1113.7941, 347.7035, 11.2689), (236.8998, -167.6934, 9.915))),
    ("M249", 361, 100, 99,
     ((-828.2809, -1171.9034, 11.1416), (-1114.1252, 345.6297, 11.2674), (235.6536, -170.3755, 9.915))),
)

# ---------------------------------------------------------------- names
WEAPON_MODELS: Dict[int, str] = {
    331: "Brass Knuckles", 332: "Butterfly Knife", 333: "Golf Club", 334: "Nightstick", 335: "Knife", 336: "Baseball Bat",
    337: "Hand Axe", 338: "Gaff Hook", 339: "Machete", 340: "Katana", 341: "Chainsaw", 342: "Grenades", 343: "Tear Gas",
    344: "Molotov Cocktails", 346: "Pistol", 347: "Equalizer", 348: "AK", 349: "Shotgun", 350: "SPAZ-12", 351: "Stubby Shotgun",
    352: "Assault Rifle", 353: "Scorpion", 354: "Micro SMG", 355: "Mac", 356: "SMG", 357: "Sniper Rifle", 358: "Laser Sniper Rifle",
    359: "Rocket Launcher", 360: "Flamethrower", 361: "M249", 362: "Minigun", 363: "Remote Grenades", 364: "Camera",
    367: "Binoculars"}
ARMOUR, HEALTH, BRIBE = -8, -10, -26       # models by name in MAIN.SCM's own list
PICKUP_NAMES: Dict[int, str] = {**WEAPON_MODELS, HEALTH: "Health", ARMOUR: "Body Armour", BRIBE: "Police Bribe"}

# The vehicles wanted at the docks in Viceport, three lists of eight in the order of the game's own lists, and the boats
# wanted at the jetty there: (model, name)
IMPORT_CARS: Tuple[Tuple[Tuple[int, str], ...], ...] = (
    ((252, "Streetfighter"), (205, "Sanchez"), (203, "Oceanic"), (267, "Cuban Hermes"), (186, "Polaris V8"), (206, "Stallion"),
     (210, "Pony"), (235, "Boxville")),
    ((190, "WinterGreen"), (232, "Freeway"), (175, "Banshee"), (172, "Cheetah"), (266, "Comet"), (256, "Phoenix"),
     (274, "Sentinel XS"), (238, "Mule")),
    ((212, "PCJ-600"), (187, "Deluxo"), (270, "Infernus"), (272, "Sabre"), (228, "Stretch"), (254, "Stinger"), (213, "Maverick"),
     (262, "Sparrow")))
IMPORT_BOATS: Tuple[Tuple[int, str], ...] = (
    (247, "Dinghy"), (233, "JetSki"), (248, "Marquis"), (249, "Rio"), (214, "Reefer"), (264, "Violator"), (257, "Squallo"),
    (250, "Tropic"))

# What the gun shops sell: (code, shop, name, price). In the script a purchase is the number of the shop and of the good:
# code = 6 * shop + good + 1.
SHOPS: Tuple[str, ...] = ("Ocean Beach Ammu-Nation", "Vice Point Mall Ammu-Nation", "Downtown Ammu-Nation", "Stonewall J's")
_GOODS = (
    (("SMG", 2500), ("AK", 4200), ("SPAZ-12", 4000), ("Sniper Rifle", 6000), ("Rocket Launcher", 9000), ("Body Armour", 240)),
    (("Equalizer", 2000), ("Assault Rifle", 5400), ("Grenades", 360), ("Laser Sniper Rifle", 8000), ("Minigun", 15000),
     ("Body Armour", 240)),
    (("Pistol", 240), ("Scorpion", 360), ("Micro SMG", 600), ("Grenades", 360), ("Shotgun", 1000), ("Body Armour", 240)),
    (("Butterfly Knife", 10), ("Machete", 100), ("Pistol", 240), ("Scorpion", 360), ("Stubby Shotgun", 1200)))
SHOP_GOODS: Tuple[Tuple[int, str, str, int], ...] = tuple(
    (6 * s + i + 1, SHOPS[s], name, price) for s, goods in enumerate(_GOODS) for i, (name, price) in enumerate(goods))
# What comes into stock in the course of the story: (weapon, the slot after which it is there). Lance's and Gonzalez's last act.
IN_STOCK: Dict[str, int] = {"Rocket Launcher": 87, "Minigun": 95}
# The vehicles that are sold on the streets: (the game's number of the kind, name, price, x, y)
VEHICLES_FOR_SALE: Tuple[Tuple[int, str, int, float, float], ...] = (
    (4, "Bullet-proof Stretch", 3000, -1089.73, -762.45), (5, "Splitz-6 ATV", 4500, -1109.82, 346.44),
    (6, "Little Willie", 5000, 255.46, -154.03), (7, "Quad in Washington Beach", 3000, 666.74, -291.22),
    (8, "Quad in Little Havana", 3000, -1080.74, -760.16), (9, "Bovver '64", 4500, 251.49, -125.1),
    (10, "Bullet-proof BF Injection", 4000, -1079.22, -768.77), (12, "Bullet-proof Ventoso", 2500, -884.94, 785.64),
    (13, "Skimmer", 4500, 234.58, -132.59), (14, "Squallo", 4000, -1202.55, 258.87), (15, "JetSki", 4500, -1046.61, 1042.06),
    (16, "Marquis", 4500, -733.12, -1149.26), (17, "Bullet-proof Sanchez", 4000, -802.2, -1179.0))

# The clothes: (the game's number, name). Numbers 0 and 1, the uniform and the casuals, belong to the story.
OUTFITS: Tuple[Tuple[int, str], ...] = (
    (2, "Leisure"), (3, "Trailer Trash"), (4, "Cuban Style"), (5, "Pastel Suit"), (6, "Tracksuit"), (7, "Hood"), (8, "Hired Muscle"),
    (9, "Repo-Man"), (10, "Smuggler"), (11, "Smart Suit"), (12, "Winner"), (13, "Wet Suit"))
OUTFITS_OF_THE_STORY: Dict[str, int] = {"Trailer Trash": 57, "Cuban Style": 69, "Pastel Suit": 84}      # the slot that brings it

# The six kinds of business: (name, the title of the first job, the highest title)
BUSINESSES: Tuple[Tuple[str, str, str], ...] = (
    ("Extortion", "Hoodlum", "Ultimate Badass"), ("Loan Shark", "Lifter", "Crim-Reaper"), ("Pimping", "Panderer", "Mack Daddy"),
    ("Drug Running", "Dealer", "Smack Daddy"), ("Smuggling", "Mule", "Pirate Captain"), ("Robbery", "Larcenist", "Heist Meister"))
# The empire begins when the story does: its sites are at war from the third act on, which begins after this marker.
EMPIRE_BEGINS = 65
SITES = 2439                # the variable that counts how many are yours
RACES: Tuple[str, ...] = ("Escobar Run-Way", "Downtown Showdown", "Port Sports", "Rum & Salsa Sting", "Cuban Wheels", "Fools Rush",
                          "High Stakes Highway", "Asphalt Assault", "Supercharged Circuit")

# ---------------------------------------------------------------- the checks
STORY, SIDE_MISSION, PACKAGE, PACKAGE_REWARD, RAMPAGE, STUNT, IMPORT, SIDE_JOB, EMPIRE, STREET_WEAPON, STREET_ITEM, HIDEOUT, GUN_SHOP, \
    VEHICLE_SHOP, OUTFIT = CATEGORIES = ("story", "side_mission", "package", "package_reward", "rampage", "stunt", "import", "side_job", "empire",
                         "street_weapon", "street_item", "hideout", "gun_shop", "vehicle_shop", "outfit")


class Check(NamedTuple):
    code: int
    name: str
    category: str
    island: int
    number: int                 # within its category: slot, mission, balloon...
    variable: int = 0           # done when this variable of the game reaches `least`; 0 if it is something else
    least: int = 1
    places: Tuple[Tuple[float, float, float], ...] = ()     # where the pickup lies
    needs_item: str = ""        # an item without which it cannot be done
    reward: int = 0             # what the original pays for it
    own: str = ""               # like `variable`, but one of the patch's own counters (missions.State)
    marked: bool = False        # the patched script itself sets this check's bit
    after: int = 0              # the slot that has to be passed first
    story: int = 0              # the same, but only if side content opens with the story
    collects: str = ""          # it takes `amount` of this collectible
    amount: int = 0


class Collectible(NamedTuple):
    """What is counted, "3 of 99". Each one is an item, and only the received ones count: its place just sends a check."""
    item: str
    category: str       # the checks at the places
    count: int


COLLECTIBLES: Tuple[Collectible, ...] = (Collectible("Red Balloon", PACKAGE, len(BALLOONS)),)
BURST = 1398                # the variable that counts the red balloons

CONTACT_NAMES = {"lou2": "Louise Cassidy-Williams", "lan2": "Lance Vance"}
_BEFORE = {"lou2": ("lou",), "lan2": ("lan",)}
HUNTER = "Hunter at the Airport"


def contact_name(key: str) -> str:
    return CONTACT_NAMES.get(key) or story.CONTACT[key].name


def story_check(number: int) -> str:
    """A marker by the person it belongs to and the mission the original has there: "Lance Vance 9: Taking the Fall"."""
    slot = story.SLOT[number]
    row = [s.number for s in story.contact_slots(slot.contact)]
    before = sum(len(story.contact_slots(k)) for k in _BEFORE.get(slot.contact, ()))
    return f"{contact_name(slot.contact)} {before + row.index(number) + 1}: {slot.name}"


# Side content that the original opens in the course of its story: (how the names of the checks begin, the slot after which it is
# there). THIRD_ACT is when the original opens the beach, and the air ambulances, boats and planes of the side missions.
THIRD_ACT = 65
WITH_STORY: Tuple[Tuple[str, int], ...] = (
    ("Phil's Shooting Range", 44), ("Street Race", 55), ("Car Collection", 62), ("Boat Collection", THIRD_ACT),
    ("Mashin' Up The Mall", THIRD_ACT), ("Beach Patrol", THIRD_ACT), ("Vice Sights", THIRD_ACT), ("Fire Copter", THIRD_ACT),
    ("Skywolf", THIRD_ACT), ("Crims On Wings", THIRD_ACT), ("Land, Sea And Air Ace", THIRD_ACT), ("Harbor Hover Race", THIRD_ACT),
    ("Haiti Hover Race", THIRD_ACT), ("Air Rescue", THIRD_ACT), ("Crash! on Prawn Island", 78), ("Watersports", 81),
    ("Swinger's Club", 93), ("Stonewall J's", 53),
    ("Vehicle for Sale: Bullet-proof Sanchez", 45), ("Vehicle for Sale: Quad in Little Havana", 55),
    ("Vehicle for Sale: Bullet-proof Ventoso", 58), ("Vehicle for Sale: Splitz-6 ATV", THIRD_ACT),
    ("Vehicle for Sale: Little Willie", THIRD_ACT), ("Vehicle for Sale: Skimmer", THIRD_ACT), ("Vehicle for Sale: Squallo", THIRD_ACT),
    ("Vehicle for Sale: JetSki", THIRD_ACT), ("Vehicle for Sale: Marquis", THIRD_ACT),
    ("Vehicle for Sale: Bullet-proof BF Injection", THIRD_ACT),         # and after Beach Patrol, which opens then
    ("Vehicle for Sale: Quad in Washington Beach", 75), ("Vehicle for Sale: Bullet-proof Stretch", 80),
    ("Vehicle for Sale: Bovver '64", 88),
    # the businesses bring five of the clothes and the best of all of them one more, every course on the water brings the Wet Suit,
    # and Winner comes once all contacts of the third act have nothing left, that is with the last marker
    *((f"Worn: {name}", slot) for name, slot in OUTFITS_OF_THE_STORY.items()),
    *((f"Worn: {name}", THIRD_ACT) for name in ("Leisure", "Tracksuit", "Hood", "Hired Muscle", "Repo-Man", "Smuggler", "Smart Suit")),
    ("Worn: Wet Suit", 81), ("Worn: Winner", story.LAST))


def opened_after(name: str) -> int:
    """The slot after which the original opens something; 0 for the start."""
    return next((slot for begins, slot in WITH_STORY if name.startswith(begins)), 0)


def import_name(model: int) -> str:
    names = dict(row for cars in (*IMPORT_CARS, IMPORT_BOATS) for row in cars)
    return ("Boat Collection: " if model in dict(IMPORT_BOATS) else "Car Collection: ") + names[model]


def race_name(number: int) -> str:
    return f"Street Race: {RACES[number]}"


def good_name(code: int) -> str:
    _, shop, name, _ = next(row for row in SHOP_GOODS if row[0] == code)
    return f"{shop}: {name}"


def sale_name(kind: int) -> str:
    return "Vehicle for Sale: " + next(row[1] for row in VEHICLES_FOR_SALE if row[0] == kind)


def worn_name(number: int) -> str:
    return f"Worn: {dict(OUTFITS)[number]}"


def _make() -> List[Check]:
    checks: List[Check] = []
    add = checks.append
    mainland, beach = story.MAINLAND, story.BEACH
    for s in story.SLOTS:
        add(Check(100 + s.number, story_check(s.number), STORY, story.island_at(*story.spot(s.number).where[:2]), s.number, own=f"passed_{s.number}",
                  reward=s.money))

    # what these and the jobs pay stays in the game: they can be done again and again
    for code, name, island, flag in (
            (301, "Phil's Shooting Range", mainland, 1113), (302, "Swinger's Club", beach, 1103), (303, "Mashin' Up The Mall", beach, 1413),
            (304, "Beach Patrol", beach, 1423), (305, "Vice Sights", mainland, 1434), (306, "Fire Copter", mainland, 1432),
            (307, "Skywolf", mainland, 1430), (308, "Crims On Wings: Biplane", mainland, 1426), (309, "Crims On Wings: Skimmer", beach, 1442),
            (310, "Land, Sea And Air Ace in Ocean Beach", beach, 1428), (311, "Land, Sea And Air Ace at the Airport", mainland, 1440),
            (312, "PCJ Playground in Downtown", mainland, 1419), (313, "PCJ Playground in Vice Point", beach, 1420),
            (314, "PCJ Playground in Viceport", mainland, 1436), (315, "PCJ Playground in Ocean Beach", beach, 1437),
            (316, "Harbor Hover Race", mainland, 1409), (317, "Haiti Hover Race", mainland, 1410),
            (318, "Crash! on Prawn Island", beach, 1111), (319, "Crash! in Viceport", mainland, 1112), (320, "Caddy Time Trial", beach, 1448)):
        add(Check(code, name, SIDE_MISSION, island, code - 300, flag, needs_item=HUNTER if code == 307 else ""))
    for i in range(9):
        add(Check(321 + i, race_name(i), SIDE_MISSION, 0, 21 + i, marked=True))
    for first, name, island, variable, count in (
            (331, "Watersports", mainland, 1264, 8), (341, "Quad Time Trial", mainland, 1150, 4), (351, "BMX Time Trial", mainland, 1180, 8),
            (361, "Sanchez Time Trial", mainland, 1226, 12)):
        for i in range(count):
            add(Check(first + i, f"{name}: Course {i + 1}", SIDE_MISSION, island, first - 300 + i, variable + i))

    for i, (x, y, z, area) in enumerate(BALLOONS, 1):
        add(Check(400 + i, f"Red Balloon {i} ({area})", PACKAGE, story.island_at(x, y), i, 1298 + i, reward=250))
    for i, count in enumerate((*range(10, 100, 10), 99), 1):
        add(Check(500 + i, f"{count} Red Balloons", PACKAGE_REWARD, 0, count, BURST, count, collects="Red Balloon", amount=count))
    for i, (x, y, z, area) in enumerate(RAMPAGES, 1):
        add(Check(520 + i, f"Rampage {i} ({area})", RAMPAGE, story.island_at(x, y), i, 1027 + i, reward=50 * i))
    for i, (x, y, z, area) in enumerate(STUNTS, 1):
        add(Check(560 + i, f"Unique Stunt {i} ({area})", STUNT, story.island_at(x, y), i, 1062 + i, reward=500))
    for i, (model, _) in enumerate((row for cars in IMPORT_CARS for row in cars), 1):
        add(Check(600 + i, import_name(model), IMPORT, mainland, i, marked=True))
    for i, (model, _) in enumerate(IMPORT_BOATS, 1):
        add(Check(630 + i, import_name(model), IMPORT, mainland, 30 + i, 1124 + i))

    n = 650
    for what, variable, own, steps in (
            ("Taxi Driver: {} fares", 1109, "", (5, 10, 25, 50, 75, 100)),
            ("Paramedic: level {}", 0, "level_ambulance", (2, 4, 6, 9, 12, 15)),
            ("Fire Fighter: level {}", 0, "level_fire", (2, 4, 6, 9, 12, 15)),
            ("Vigilante: level {}", 0, "level_vigilante", (2, 4, 6, 9, 12, 15)),
            ("Air Rescue: level {}", 0, "level_air", (2, 4, 6, 9, 12, 15))):
        for step in steps:
            n += 1
            add(Check(n, what.format(step), SIDE_JOB, 0, step, variable, step, own=own))

    for i, (name, first, best) in enumerate(BUSINESSES, 1):
        add(Check(700 + i, f"{name}: {first}", EMPIRE, 0, i, 557 + i, 1, after=EMPIRE_BEGINS))
        add(Check(710 + i, f"{name}: {best}", EMPIRE, 0, 10 + i, 557 + i, 2, after=EMPIRE_BEGINS))
    for i in range(1, 7):
        add(Check(720 + i, f"Vice City Empire: {5 * i} sites", EMPIRE, 0, 5 * i, SITES, 5 * i, after=EMPIRE_BEGINS))

    together = Counter((PICKUP_NAMES[row[1]], row[7]) for row in STREET_PICKUPS)
    seen: Counter = Counter()
    for variable, model, _, _, x, y, z, area in STREET_PICKUPS:
        name = PICKUP_NAMES[model]
        seen[name, area] += 1
        label = f"{name} ({area})" + (f" {seen[name, area]}" if together[name, area] > 1 else "")
        add(Check(1000 + variable - 686, label, STREET_WEAPON if model in WEAPON_MODELS else STREET_ITEM, story.island_at(x, y), variable,
                  places=((x, y, z),)))
    for i, (name, *_, places) in enumerate(HIDEOUT_PICKUPS, 1):
        add(Check(1200 + i, f"Safe House: {name}", HIDEOUT, 0, i, places=places, needs_item=f"Safe House {name}"))
    for number, name in OUTFITS:
        add(Check(1220 + number, worn_name(number), OUTFIT, 0, number, marked=True))
    for code, shop, name, _ in SHOP_GOODS:
        add(Check(1240 + code, good_name(code), GUN_SHOP, beach if SHOPS.index(shop) < 2 else mainland, code, marked=True,
                  after=IN_STOCK.get(name, 0)))
    for kind, _, _, x, y in VEHICLES_FOR_SALE:
        add(Check(1270 + kind, sale_name(kind), VEHICLE_SHOP, story.island_at(x, y), 30 + kind, marked=True))
    return [c._replace(story=opened_after(c.name)) for c in checks]


CHECKS: Tuple[Check, ...] = tuple(_make())
CHECK_BY_NAME: Dict[str, Check] = {c.name: c for c in CHECKS}
BIT: Dict[str, int] = {c.name: i for i, c in enumerate(CHECKS)}
# the patch's own counters behind some of the checks; the slots' own marks are named in missions.State
OWN_COUNTERS: Tuple[str, ...] = tuple(dict.fromkeys(c.own for c in CHECKS if c.own and not c.own.startswith("passed_")))

# The switches behind items: (name of the item, what it is, its number there). Their places here are the numbers of
# the grant variables (missions.State.grant).
SAFE_HOUSE, VEHICLE = "safe house", "vehicle"
GRANTS: Tuple[Tuple[str, str, int], ...] = (
    *((f"Safe House {row[0]}", SAFE_HOUSE, i) for i, row in enumerate(HIDEOUT_PICKUPS)),
    (HUNTER, VEHICLE, 0))
GRANT: Dict[str, int] = {name: i for i, (name, _, _) in enumerate(GRANTS)}


def _check() -> None:
    if len({c.code for c in CHECKS}) != len(CHECKS) or len(CHECK_BY_NAME) != len(CHECKS):
        raise ValueError("two checks share a code or a name")
    for c in CHECKS:
        if bool(c.places) + bool(c.variable) * (c.category not in (STREET_WEAPON, STREET_ITEM)) + bool(c.own) + c.marked != 1:
            raise ValueError(f"{c.name}: exactly one of a variable, a counter, a mark and a place")
        if {c.after, c.story} - {0} - set(story.SLOT):
            raise ValueError(f"{c.name} waits for something that does not exist")
        if c.needs_item and c.needs_item not in GRANT:
            raise ValueError(f"{c.name} needs an item that does not exist")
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
    ("Pistol", 19, 120, 4), ("Equalizer", 20, 48, 4), ("Shotgun", 21, 50, 4), ("SPAZ-12", 22, 40, 4), ("Stubby Shotgun", 23, 40, 4),
    ("Scorpion", 24, 200, 4), ("Micro SMG", 25, 240, 4), ("Mac", 26, 240, 4), ("SMG", 27, 240, 4), ("Assault Rifle", 28, 210, 4),
    ("AK", 29, 210, 4), ("Sniper Rifle", 30, 25, 3), ("Laser Sniper Rifle", 31, 25, 2), ("Rocket Launcher", 32, 8, 2),
    ("Flamethrower", 33, 500, 2), ("M249", 34, 200, 2), ("Minigun", 35, 500, 1), ("Molotov Cocktails", 17, 10, 3),
    ("Grenades", 12, 10, 3), ("Remote Grenades", 13, 10, 2), ("Butterfly Knife", 5, 1, 1))

# What a side job gives for good, and the check that stands at its end. The items are called "Upgrade: ..."
UPGRADES: Tuple[Tuple[str, str], ...] = (
    ("Never Get Tired", "Paramedic: level 15"),
    ("Fireproof", "Fire Fighter: level 15"),
    ("More Armour", "Vigilante: level 15"),
    ("More Health", "Air Rescue: level 15"),
    ("Taxi Boost Jump", "Taxi Driver: 100 fares"),
)
