"""Everything in Grand Theft Auto III that can be a check, and everything the pickups and rewards can give.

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
    (1105.25, -1020.0, 25.0625, "Trenton"),
    (877.5625, -788.0, 27.5625, "Chinatown"),
    (1254.0, -611.1875, 22.75, "Portland View"),
    (1045.75, -967.0625, 16.0, "Callahan Point"),
    (942.0625, -793.375, 14.875, "Chinatown"),
    (934.0, -718.875, 14.75, "Chinatown"),
    (898.0625, -414.6875, 26.5, "Red Light District"),
    (846.875, -442.5, 23.1875, "Red Light District"),
    (927.0625, -404.375, 29.0625, "Red Light District"),
    (864.25, -171.5, 3.5, "Hepburn Heights"),
    (1538.25, -174.375, 19.1875, "Portland Beach"),
    (1213.0625, -127.0625, 15.0625, "Saint Mark's"),
    (753.5625, 137.0, 3.5, "Harwood"),
    (1162.0, -101.75, 12.0, "Saint Mark's"),
    (1155.5625, -191.5, 14.375, "Saint Mark's"),
    (1285.5, -247.5, 42.375, "Saint Mark's"),
    (1007.1875, -219.5625, 6.6875, "Hepburn Heights"),
    (1138.1875, -250.0, 24.25, "Saint Mark's"),
    (1023.5625, -423.6875, 14.875, "Red Light District"),
    (1237.5, -854.0625, 20.5625, "Trenton"),
    (1478.25, -1150.6875, 12.0, "Atlantic Quays"),
    (1018.875, -56.75, 21.0, "Harwood"),
    (1465.6875, -166.5, 55.5, "Portland Beach"),
    (1120.1875, -926.1875, 16.0, "Trenton"),
    (1206.5, -821.5, 15.0, "Trenton"),
    (940.1875, -199.875, 5.0, "Hepburn Heights"),
    (979.25, -1143.0625, 13.0625, "Callahan Point"),
    (1195.5, -908.75, 14.875, "Trenton"),
    (1470.375, -811.375, 22.375, "Portland Harbor"),
    (1320.5, -365.5, 15.1875, "Saint Mark's"),
    (932.5625, -477.25, -10.75, "Chinatown"),
    (1305.875, -380.875, 39.5, "Saint Mark's"),
    (938.1875, -1258.25, 3.5, "Portland"),
    (36.75, -530.1875, 26.0, "Belleville Park"),
    (414.375, -279.25, 23.5625, "Fort Staunton"),
    (203.5, -1252.5625, 59.25, "Torrington"),
    (77.6875, -352.25, 16.0625, "Aspatria"),
    (120.875, 243.6875, 11.375, "Rockford"),
    (49.375, 36.25, 16.6875, "Aspatria"),
    (68.0625, -773.25, 22.75, "Belleville Park"),
    (-4.0, -1129.0625, 26.0, "Bedford Point"),
    (-134.6875, -1386.875, 26.1875, "Bedford Point"),
    (-23.5, -1472.375, 19.6875, "Bedford Point"),
    (112.0625, -1227.5625, 26.0, "Bedford Point"),
    (218.25, -1237.75, 20.375, "Torrington"),
    (308.0, -1533.375, 23.5625, "Torrington"),
    (468.5625, -1457.1875, 44.25, "Torrington"),
    (355.0625, -1085.6875, 25.875, "Torrington"),
    (312.375, -483.75, 29.0, "Newport"),
    (322.25, -447.0625, 23.375, "Newport"),
    (586.6875, -795.0, 1.5625, "Newport"),
    (504.25, -1027.75, 1.6875, "Newport"),
    (174.0625, -1259.5, 32.0625, "Bedford Point"),
    (248.75, -958.25, 26.0, "Newport"),
    (54.75, -566.5, 26.0625, "Belleville Park"),
    (-77.0, -1490.0625, 26.0, "Bedford Point"),
    (556.0, -231.375, 22.75, "Fort Staunton"),
    (-38.1875, -1434.25, 31.75, "Bedford Point"),
    (194.75, -0.5, 19.75, "Rockford"),
    (223.0625, -272.1875, 16.0625, "Liberty Campus"),
    (-18.0625, -222.25, 29.75, "Aspatria"),
    (-69.25, -469.1875, 16.0625, "Belleville Park"),
    (-270.6875, -631.5625, 72.25, "Shoreside Vale"),
    (-59.1875, -579.75, 15.875, "Belleville Park"),
    (392.75, -1135.5625, 15.875, "Torrington"),
    (145.0, -1584.0, 30.6875, "Bedford Point"),
    (428.0625, -340.375, 16.1875, "Fort Staunton"),
    (351.0625, -980.5, 33.0625, "Newport"),
    (-221.75, -1487.5625, 5.75, "Bedford Point"),
    (-1193.0625, -75.75, 47.375, "Pike Creek"),
    (-1090.5, 131.6875, 58.6875, "Cochrane Dam"),
    (-1015.5, -13.0, 49.0625, "Pike Creek"),
    (-821.75, -184.875, 33.75, "Pike Creek"),
    (-849.0625, -209.375, 41.75, "Pike Creek"),
    (-736.375, 304.6875, 54.0625, "Cedar Grove"),
    (-678.0625, 308.5625, 59.75, "Cedar Grove"),
    (-609.1875, 286.6875, 65.0625, "Cedar Grove"),
    (-329.5625, 320.0625, 60.6875, "Cedar Grove"),
    (-1221.0625, 562.75, 68.5625, "Cochrane Dam"),
    (-1131.875, 605.375, 68.5625, "Cochrane Dam"),
    (-1098.375, 471.25, 35.5, "Cochrane Dam"),
    (-1208.0625, 325.1875, 3.375, "Cochrane Dam"),
    (-1216.1875, 347.875, 30.375, "Cochrane Dam"),
    (-1211.875, -166.875, 58.6875, "Pike Creek"),
    (-1195.1875, -7.6875, 59.75, "Pike Creek"),
    (-206.875, 328.75, 3.375, "Shoreside Vale"),
    (-753.1875, 142.0, 10.0625, "Cedar Grove"),
    (-697.875, -182.0625, 9.1875, "Wichita Gardens"),
    (-748.375, -807.0, -13.5625, "Francis International Airport"),
    (-489.875, -44.875, 3.75, "Wichita Gardens"),
    (-632.875, 67.5625, 18.75, "Wichita Gardens"),
    (-546.75, 10.6875, 3.875, "Wichita Gardens"),
    (-1032.5625, -573.375, 10.875, "Francis International Airport"),
    (-542.0, -1046.5625, 3.375, "Francis International Airport"),
    (-1556.375, -905.75, 14.5, "Francis International Airport"),
    (-1327.0, -624.6875, 11.0625, "Francis International Airport"),
    (-737.375, -745.375, 9.6875, "Francis International Airport"),
    (-1278.6875, -776.0, 11.0625, "Francis International Airport"),
    (-1494.6875, -1097.25, 3.375, "Francis International Airport"),
    (-837.75, -469.1875, 10.75, "Francis International Airport"),
)

RAMPAGES: Tuple[Tuple[float, float, float, str], ...] = (
    (958.0, -431.0, 14.5, "Red Light District"),
    (1076.875, -859.875, 15.1875, "Trenton"),
    (1312.25, -315.6875, 42.5625, "Saint Mark's"),
    (883.25, -806.1875, 15.0, "Chinatown"),
    (1274.6875, -742.6875, 15.0, "Trenton"),
    (1195.25, -497.875, 39.25, "Saint Mark's"),
    (204.0625, -1237.375, 45.0625, "Torrington"),
    (-22.0625, -1526.875, 26.0625, "Bedford Point"),
    (8.0, -910.0, 26.5, "Belleville Park"),
    (181.0625, -338.1875, 16.5, "Liberty Campus"),
    (-57.5, -1070.75, 26.25, "Bedford Point"),
    (392.875, -795.375, 31.25, "Newport"),
    (-41.5625, -451.75, 16.5625, "Belleville Park"),
    (-585.375, 284.6875, 64.0, "Cedar Grove"),
    (-560.25, -23.5625, 9.25, "Wichita Gardens"),
    (-867.0, -145.375, 49.75, "Pike Creek"),
    (-705.875, -617.5, 16.375, "Francis International Airport"),
    (-987.6875, -206.0625, 33.5625, "Pike Creek"),
    (-1186.25, 41.0, 68.75, "Pike Creek"),
    (-431.5625, 110.875, 15.5625, "Cedar Grove"),
)

STUNTS: Tuple[Tuple[int, int, str], ...] = (
    (940, -934, "Portland"),
    (1169, -1157, "Atlantic Quays"),
    (790, -572, "Chinatown"),
    (471, -918, "Newport"),
    (1232, -1130, "Atlantic Quays"),
    (1137, -977, "Trenton"),
    (1376, -952, "Portland Harbor"),
    (-1182, 22, "Pike Creek"),
    (-1161, 106, "Cochrane Dam"),
    (992, -470, "Chinatown"),
    (793, -930, "Portland"),
    (158, -998, "Belleville Park"),
    (271, -607, "Newport"),
    (320, -896, "Newport"),
    (-995, 254, "Cochrane Dam"),
    (-699, -172, "Wichita Gardens"),
    (-1100, -847, "Francis International Airport"),
    (-1376, -849, "Francis International Airport"),
    (-1380, -625, "Francis International Airport"),
    (-1177, -570, "Francis International Airport"),
)

STREET_PICKUPS: Tuple[Tuple[int, int, int, int, float, float, float, str], ...] = (
    # variable, model, type, ammunition, x, y, z, area
    (602, 171, 14, 60, 1249.0, -858.5, 20.5625, "Trenton"),
    (603, 181, 14, 150, 1018.25, -30.75, 22.5, "Harwood"),
    (604, 176, 14, 10, 1217.25, -255.1875, 33.0625, "Saint Mark's"),
    (605, 176, 14, 10, 939.0, -113.25, 3.6875, "Hepburn Heights"),
    (606, 178, 14, 50, 1138.6875, -1035.5, 20.1875, "Trenton"),
    (607, 178, 14, 50, 1309.5, -380.875, 40.1875, "Saint Mark's"),
    (608, 178, 14, 50, 1224.75, 141.875, 9.25, "Harwood"),
    (609, -28, 14, 0, 1147.75, -597.0625, 14.875, "Portland View"),
    (610, -28, 14, 0, 1147.75, -585.25, 14.875, "Portland View"),
    (611, -28, 14, 0, 1252.75, -854.6875, 20.5625, "Trenton"),
    (612, -28, 14, 0, 822.5, -1048.6875, 14.25, "Callahan Point"),
    (613, -28, 14, 0, 918.0, -735.875, 14.5625, "Chinatown"),
    (614, -28, 14, 0, 1391.0625, -1023.5, 11.875, "Portland Harbor"),
    (615, -28, 14, 0, 1282.75, -815.375, 15.0, "Trenton"),
    (616, -24, 14, 0, 1116.375, -1237.375, 11.875, "Atlantic Quays"),
    (617, -24, 14, 0, 1250.1875, -852.0, 20.5625, "Trenton"),
    (618, -24, 14, 0, 1588.875, -624.0, 11.75, "Portland Harbor"),
    (619, -24, 14, 0, 1236.0, -920.5625, 15.0625, "Trenton"),
    (620, -29, 14, 0, 1394.5625, -865.375, 11.75, "Portland Harbor"),
    (621, -29, 14, 0, 1087.5, -156.5, 9.75, "Saint Mark's"),
    (622, -29, 14, 0, 1247.0625, -855.0625, 20.5625, "Trenton"),
    (623, -29, 14, 0, 878.25, -521.25, 16.5, "Chinatown"),
    (624, -30, 14, 0, 790.0, -560.6875, 27.0, "Chinatown"),
    (625, -30, 14, 0, 1283.6875, -388.6875, 34.5625, "Saint Mark's"),
    (626, -30, 14, 0, 1440.1875, -891.0625, 11.75, "Portland Harbor"),
    (628, -30, 14, 0, 1078.875, -912.5, 15.1875, "Trenton"),
    (629, -30, 14, 0, 995.75, -438.75, 22.6875, "Red Light District"),
    (630, -30, 14, 0, 1061.875, -567.6875, 16.5625, "Chinatown"),
    (631, -30, 14, 0, 859.5625, -981.875, 10.5, "Callahan Point"),
    (632, -30, 14, 0, 922.1875, -848.0625, 14.875, "Chinatown"),
    (633, -28, 14, 0, 1267.5625, -296.5625, 39.875, "Saint Mark's"),
    (634, -28, 14, 0, 1141.75, -63.0, 7.375, "Harwood"),
    (635, -28, 14, 0, 938.5, -181.875, 4.875, "Hepburn Heights"),
    (636, -28, 14, 0, 972.875, -413.1875, 15.0625, "Red Light District"),
    (637, -28, 14, 0, 1387.6875, -456.5, 49.5625, "Saint Mark's"),
    (638, -29, 14, 0, 1161.0625, -546.875, 21.5, "Portland View"),
    (639, -24, 14, 0, 1138.6875, -1033.5, 20.1875, "Trenton"),
    (640, 173, 14, 24, 1017.5625, -960.875, 21.1875, "Callahan Point"),
    (641, 171, 14, 120, 1253.625, -314.0625, 34.0625, "Saint Mark's"),
    (648, -24, 14, 0, 1253.625, -317.875, 34.0625, "Saint Mark's"),
    (656, 172, 2, 0, 883.5, -302.0625, 8.0, "Red Light District"),
    (657, 172, 2, 0, 99.0625, -478.6875, 15.875, "Belleville Park"),
    (658, 172, 2, 0, -661.0625, -3.75, 18.75, "Wichita Gardens"),
    (659, 177, 14, 15, -77.5, -482.6875, 28.75, "Belleville Park"),
    (660, 171, 14, 60, 18.875, -1240.875, 27.75, "Bedford Point"),
    (661, 176, 14, 10, 93.0625, -724.1875, 31.5, "Belleville Park"),
    (662, 174, 14, 10, 202.75, -108.25, 20.0625, "Liberty Campus"),
    (663, 171, 14, 60, 422.375, -92.0, 16.125, "Fort Staunton"),
    (664, 180, 14, 60, -31.4375, -1456.375, 26.125, "Bedford Point"),
    (665, 176, 14, 10, -253.0, -1340.3125, 5.8125, "Staunton Island"),
    (666, -28, 14, 0, 182.875, -16.25, 16.1875, "Rockford"),
    (667, -28, 14, 0, 222.5625, 16.0, 16.1875, "Rockford"),
    (668, -28, 14, 0, 513.5625, -680.5625, 16.5625, "Newport"),
    (669, -28, 14, 0, -25.25, -1142.25, 26.0625, "Bedford Point"),
    (670, -28, 14, 0, -48.5, -579.0, 26.1875, "Belleville Park"),
    (671, -28, 14, 0, -26.3125, -767.625, 26.125, "Belleville Park"),
    (672, -28, 14, 0, -24.625, -1275.75, 25.6875, "Bedford Point"),
    (673, -28, 14, 0, -178.3125, -1409.0, 26.0625, "Bedford Point"),
    (674, -28, 14, 0, 228.4375, -1516.3125, 27.375, "Torrington"),
    (675, -28, 14, 0, 200.0, -1219.125, 26.875, "Torrington"),
    (676, -28, 14, 0, 371.25, -1028.0625, 26.0, "Newport"),
    (677, -28, 14, 0, 189.6875, -602.1875, 28.0625, "Belleville Park"),
    (678, -24, 14, 0, 410.0625, -935.1875, 16.0625, "Newport"),
    (679, -24, 14, 0, -80.5, -482.6875, 28.75, "Belleville Park"),
    (680, -24, 14, 0, 22.0625, -1241.0625, 27.75, "Bedford Point"),
    (681, -24, 14, 0, 151.75, -106.375, 20.125, "Liberty Campus"),
    (682, -24, 14, 0, -44.6875, -1456.375, 26.125, "Bedford Point"),
    (683, -29, 14, 0, 169.25, -990.5, 29.5, "Belleville Park"),
    (684, -29, 14, 0, 231.75, -338.6875, 31.6875, "Liberty Campus"),
    (685, -29, 14, 0, 89.0, -931.75, 27.0625, "Belleville Park"),
    (686, -29, 14, 0, 212.375, -896.5625, 23.125, "Newport"),
    (687, -30, 14, 0, 320.6875, -782.125, 28.75, "Newport"),
    (688, -30, 14, 0, 351.0, -1176.5625, 16.6875, "Torrington"),
    (689, -30, 14, 0, 108.25, -1398.6875, 21.75, "Bedford Point"),
    (690, -30, 14, 0, 419.6875, -1439.5625, 25.5625, "Torrington"),
    (691, -30, 14, 0, 283.5625, -809.6875, 28.875, "Newport"),
    (692, -30, 14, 0, 181.25, -262.375, 15.875, "Liberty Campus"),
    (693, -30, 14, 0, -16.375, -458.5625, 18.5625, "Belleville Park"),
    (694, -30, 14, 0, -150.5, -112.75, 16.125, "Aspatria"),
    (695, -30, 14, 0, 357.5625, -898.5, 23.5, "Newport"),
    (696, -30, 14, 0, 412.1875, -1564.5625, 24.5, "Torrington"),
    (697, -28, 14, 0, 398.4375, -289.0, 23.1875, "Fort Staunton"),
    (698, -24, 14, 0, 398.4375, -285.375, 23.1875, "Fort Staunton"),
    (699, 171, 14, 60, -1065.1875, -153.6875, 33.6875, "Pike Creek"),
    (700, 180, 14, 60, -555.0, 311.1875, 70.75, "Cedar Grove"),
    (701, 180, 14, 60, -1153.5625, 440.25, 35.5, "Cochrane Dam"),
    (702, 176, 14, 15, -1141.875, 333.0, 3.375, "Cochrane Dam"),
    (703, 177, 14, 5, -973.75, 455.6875, 23.5, "Cochrane Dam"),
    (704, 175, 14, 3, -855.375, 304.5625, 49.0625, "Cedar Grove"),
    (705, -28, 14, 0, -1247.5, -79.5, 58.75, "Pike Creek"),
    (706, -28, 14, 0, -1247.5, -82.5, 58.75, "Pike Creek"),
    (707, -28, 14, 0, -1120.6875, 586.375, 68.5625, "Cochrane Dam"),
    (708, -28, 14, 0, -1072.5, 449.0, 23.5625, "Cochrane Dam"),
    (709, -28, 14, 0, -1142.0, 330.5625, 3.375, "Cochrane Dam"),
    (710, -28, 14, 0, -1198.5625, -39.6875, 53.1875, "Pike Creek"),
    (711, -28, 14, 0, -1384.5625, -747.375, 10.875, "Francis International Airport"),
    (712, -28, 14, 0, -466.5625, 30.375, 3.875, "Wichita Gardens"),
    (713, -24, 14, 0, -426.875, 290.1875, 62.875, "Cedar Grove"),
    (714, -24, 14, 0, -698.0, -560.6875, 22.375, "Francis International Airport"),
    (715, -24, 14, 0, -1066.6875, 47.0, 48.875, "Pike Creek"),
    (716, -24, 14, 0, -1186.875, -40.0625, 53.1875, "Pike Creek"),
    (717, -29, 14, 0, -710.0625, 180.25, 28.6875, "Cedar Grove"),
    (718, -29, 14, 0, -501.0625, 62.875, 3.75, "Wichita Gardens"),
    (719, -29, 14, 0, -963.0, -113.375, 34.1875, "Pike Creek"),
    (720, -29, 14, 0, -1374.5625, -747.375, 10.875, "Francis International Airport"),
    (721, -29, 14, 0, -1092.0, -24.1875, 48.875, "Pike Creek"),
    (722, -30, 14, 0, -1247.75, 136.0, 68.5, "Cochrane Dam"),
    (723, -30, 14, 0, -468.5625, -62.0, 3.75, "Wichita Gardens"),
    (724, -30, 14, 0, -1107.5, -77.1875, 46.0625, "Pike Creek"),
    (725, -30, 14, 0, -618.6875, -722.5625, 18.875, "Francis International Airport"),
    (726, -30, 14, 0, -1252.375, -641.5625, 11.0625, "Francis International Airport"),
    (727, -30, 14, 0, -853.375, -255.5625, 32.875, "Pike Creek"),
    (728, 181, 14, 300, -632.6875, -589.25, 18.75, "Francis International Airport"),
)

HIDEOUT_PICKUPS: Dict[int, Tuple[int, Tuple[Tuple[float, float, float], ...]]] = {
    # variable: (model, places in Portland, Staunton Island, Shoreside Vale)
    1056: (173, ((876.75, -317.0625, 10.0), (132.6875, -477.875, 15.875), (-650.5, -24.75, 18.75))),
    1057: (178, ((874.75, -317.0625, 10.0), (132.6875, -479.875, 15.875), (-648.5, -24.75, 18.75))),
    1058: (170, ((872.75, -317.0625, 10.0), (129.0625, -477.875, 15.875), (-646.5, -24.75, 18.75))),
    1059: (176, ((870.75, -317.0625, 10.0), (129.0625, -479.875, 15.875), (-644.5, -24.75, 18.75))),
    1060: (-24, ((868.75, -317.0625, 10.0), (125.5625, -477.875, 15.875), (-642.5, -24.75, 18.75))),
    1061: (174, ((866.75, -317.0625, 10.0), (125.5625, -479.875, 15.875), (-640.5, -24.75, 18.75))),
    1062: (171, ((864.75, -317.0625, 10.0), (122.0625, -477.875, 15.875), (-638.5, -24.75, 18.75))),
    1063: (177, ((862.75, -317.0625, 10.0), (122.0625, -479.875, 15.875), (-636.5, -24.75, 18.75))),
    1064: (180, ((860.75, -317.0625, 10.0), (118.6875, -477.875, 15.875), (-634.5, -24.75, 18.75))),
    1065: (175, ((856.75, -317.0625, 10.0), (125.5625, -475.875, 15.875), (-630.5, -24.75, 18.75))),
    1066: (181, ((858.75, -317.0625, 10.0), (118.6875, -479.875, 15.875), (-632.5, -24.75, 18.75))),
    1067: (-30, ((877.5625, -313.75, 8.5), (114.5, -458.0, 15.5), (-663.0, -28.0, 18.25))),
    1068: (-30, ((875.5625, -313.75, 8.5), (112.5, -458.0, 15.5), (-665.0, -28.0, 18.25))),
    1069: (-30, ((873.5625, -313.75, 8.5), (110.5, -458.0, 15.5), (-667.0, -28.0, 18.25))),
    1070: (-30, ((871.5625, -313.75, 8.5), (108.5, -458.0, 15.5), (-669.0, -28.0, 18.25))),
    1071: (-30, ((869.5625, -313.75, 8.5), (106.5, -458.0, 15.5), (-671.0, -28.0, 18.25))),
    1072: (-30, ((867.5625, -313.75, 8.5), (104.5, -458.0, 15.5), (-673.0, -28.0, 18.25))),
    1073: (-28, ((878.875, -299.0, 8.1875), (94.5625, -472.5, 15.5), (-654.25, -21.6875, 18.25))),
    1074: (-29, ((876.875, -299.0, 8.1875), (92.5625, -472.5, 15.5), (-654.25, -19.6875, 18.25))),
}


# ---------------------------------------------------------------- names
WEAPON_MODELS: Dict[int, str] = {173: "Pistol", 178: "Uzi", 176: "Shotgun", 171: "AK47", 180: "M16", 177: "Sniper Rifle",
                                 175: "Rocket Launcher", 181: "Flamethrower", 174: "Molotov Cocktails", 170: "Grenades", 172: "Baseball Bat"}
HEALTH, ARMOUR, ADRENALINE, BRIBE = -28, -24, -29, -30     # models by name in MAIN.SCM's own list
PICKUP_NAMES: Dict[int, str] = {**WEAPON_MODELS, HEALTH: "Health", ARMOUR: "Body Armour", ADRENALINE: "Adrenaline", BRIBE: "Police Bribe"}

IMPORTS_PORTLAND = ("Securicar", "Moonbeam", "Coach", "Flatbed", "Linerunner", "Trashmaster", "Patriot", "Mr Whoopee",
                    "Blista", "Mule", "Yankee", "Bobcat", "Dodo", "Bus", "Rumpo", "Pony")
IMPORTS_SHORESIDE = ("Sentinel", "Cheetah", "Banshee", "Idaho", "Infernus", "Taxi", "Kuruma", "Stretch", "Perennial",
                     "Stinger", "Manana", "Landstalker", "Stallion", "BF Injection", "Cabbie", "Esperanto")

# variable: (name, how the original earns it, how many the original pays)
HIDEOUT_NAMES: Dict[int, Tuple[str, str]] = {
    1056: ("Pistol", "10 Hidden Packages"), 1057: ("Uzi", "20 Hidden Packages"), 1058: ("Grenades", "30 Hidden Packages"),
    1059: ("Shotgun", "40 Hidden Packages"), 1060: ("Body Armour", "50 Hidden Packages"),
    1061: ("Molotov Cocktails", "60 Hidden Packages"), 1062: ("AK47", "70 Hidden Packages"),
    1063: ("Sniper Rifle", "80 Hidden Packages"), 1064: ("M16", "90 Hidden Packages"),
    1065: ("Rocket Launcher", "100 Hidden Packages"), 1066: ("Flamethrower", "60 fires"),
    1067: ("Police Bribe 1", "10 criminals in Portland"), 1068: ("Police Bribe 2", "20 criminals in Portland"),
    1069: ("Police Bribe 3", "10 criminals on Staunton Island"), 1070: ("Police Bribe 4", "20 criminals on Staunton Island"),
    1071: ("Police Bribe 5", "10 criminals in Shoreside Vale"), 1072: ("Police Bribe 6", "20 criminals in Shoreside Vale"),
    1073: ("Health", "35 patients"), 1074: ("Adrenaline", "70 patients")}

# (variable, model, x, y, z, name): the goods in the two Ammu-Nations and at Phil's
SHOP_PICKUPS: Tuple[Tuple[int, int, float, float, float, str], ...] = (
    (99, 173, 1068.5, -400.75, 15.1875, "Portland Ammu-Nation: Pistol"),
    (101, 178, 1070.5, -400.75, 15.1875, "Portland Ammu-Nation: Uzi"),
    (102, 170, 344.5, -719.0, 26.375, "Staunton Ammu-Nation: Grenades"),
    (103, 178, 346.5, -719.0, 26.375, "Staunton Ammu-Nation: Uzi"),
    (104, 177, 342.5, -716.0, 26.375, "Staunton Ammu-Nation: Sniper Rifle"),
    (105, 171, 342.5, -713.0, 26.375, "Staunton Ammu-Nation: AK47"),
    (106, ARMOUR, 342.5, -719.0, 26.375, "Staunton Ammu-Nation: Body Armour"),
    (109, 181, -1206.5625, -6.5625, 53.25, "Shoreside Weapon Shop: Flamethrower"),
    (110, 174, -1210.5625, -6.5625, 53.25, "Shoreside Weapon Shop: Molotov Cocktails"),
)

# The two goods in Portland come into stock in the course of the story: (variable, the sign in its place, the slot)
IN_STOCK: Tuple[Tuple[int, int, int], ...] = ((99, 98, 22), (101, 100, 27))

# ---------------------------------------------------------------- the checks
STORY, SIDE_MISSION, PACKAGE, PACKAGE_REWARD, RAMPAGE, STUNT, IMPORT, SIDE_JOB, STREET_WEAPON, STREET_ITEM, HIDEOUT, GUN_SHOP = (
    "story", "side_mission", "package", "package_reward", "rampage", "stunt", "import", "side_job", "street_weapon",
    "street_item", "hideout", "gun_shop")
CATEGORIES = (STORY, SIDE_MISSION, PACKAGE, PACKAGE_REWARD, RAMPAGE, STUNT, IMPORT, SIDE_JOB, STREET_WEAPON, STREET_ITEM,
              HIDEOUT, GUN_SHOP)


class Check(NamedTuple):
    code: int
    name: str
    category: str
    island: int
    number: int                 # within its category: slot, mission, package...
    variable: int = 0           # done when this variable of the game reaches `least`; 0 if it is a pickup
    least: int = 1
    places: Tuple[Tuple[float, float, float], ...] = ()     # where the pickup lies
    needs_item: str = ""        # an item without which it cannot be there
    reward: int = 0             # what the original pays for it
    after: int = 0              # the slot that has to be passed first
    collects: str = ""          # it takes `amount` of this collectible
    amount: int = 0


def contact_name(key: str) -> str:
    return "Start" if key == "start" else story.CONTACT[key].name.split(" (")[0]


def story_check(number: int) -> str:
    """A marker by the person it belongs to and the mission the original has there: "Luigi 2: Drive Misty For Me"."""
    slot = story.SLOT[number]
    row = [s.number for s in story.contact_slots(slot.contact)]
    place = f" {row.index(number) + 1}" if len(row) > 1 else ""
    return f"{contact_name(slot.contact)}{place}: {slot.name}"


class Collectible(NamedTuple):
    """What is counted, "3 of 100". Each one is an item, and only the received ones count: its place just sends a check."""
    item: str
    category: str       # the checks at the places
    count: int


COLLECTIBLES: Tuple[Collectible, ...] = (Collectible("Hidden Package", PACKAGE, len(PACKAGES)),)


def _make() -> List[Check]:
    checks: List[Check] = []
    add = checks.append
    for s in story.SLOTS:
        first = s.flags[0]
        add(Check(100 + s.number, story_check(s.number), STORY, story.CONTACT[s.contact].island, s.number, first, 1, reward=s.money))
    for number, name, island, flag, money in (
            (3, "RC: Diablo Destruction", story.PORTLAND, 409, 0), (4, "RC: Mafia Massacre", story.PORTLAND, 410, 0),
            (5, "RC: Rumpo Rampage", story.SHORESIDE, 411, 0), (6, "RC: Casino Calamity", story.STAUNTON, 412, 0),
            (7, "Off-Road: Patriot Playground", story.PORTLAND, 378, 20000), (8, "Off-Road: A Ride In The Park", story.STAUNTON, 379, 30000),
            (9, "Off-Road: Gripped!", story.SHORESIDE, 380, 40000), (10, "Off-Road: Multistorey Mayhem", story.STAUNTON, 381, 30000)):
        add(Check(200 + number, name, SIDE_MISSION, island, number, flag, 1, reward=money))
    for i, (x, y, z, area) in enumerate(PACKAGES, 1):
        add(Check(300 + i, f"Hidden Package {i} ({area})", PACKAGE, story.island_at(x, y), i, places=((x, y, z),), reward=1000))
    for i, flag in enumerate((1045, 1046, 1049, 1048, 1047, 1050, 1051, 1052, 1053, 1054), 1):
        add(Check(400 + i, f"{10 * i} Hidden Packages", PACKAGE_REWARD, 0, 10 * i, flag, reward=1000000 * (i == 10),
                  collects="Hidden Package", amount=10 * i))
    for i, (x, y, z, area) in enumerate(RAMPAGES, 1):
        add(Check(500 + i, f"Rampage {i} ({area})", RAMPAGE, story.island_at(x, y), i, 861 + i, reward=5000))
    add(Check(521, "All Rampages", RAMPAGE, 0, 21, 840, 20, reward=1000000))
    for i, (x, y, area) in enumerate(STUNTS, 1):
        add(Check(600 + i, f"Unique Stunt {i} ({area})", STUNT, story.island_at(x, y), i, 782 + i, reward=5000))
    add(Check(621, "All Unique Stunts", STUNT, 0, 21, 778, 20, reward=1000000))
    for i, car in enumerate(IMPORTS_PORTLAND, 1):
        add(Check(700 + i, f"Portland Garage: {car}", IMPORT, story.PORTLAND, i, 930 + i))
    for i, car in enumerate(IMPORTS_SHORESIDE, 1):
        add(Check(720 + i, f"Shoreside Garage: {car}", IMPORT, story.SHORESIDE, i, 981 + i))
    add(Check(741, "Emergency Vehicle Crane", IMPORT, story.PORTLAND, 41, 1035, reward=200000))
    add(Check(742, "Portland Garage: All Cars", IMPORT, story.PORTLAND, 42, 928, 16))
    add(Check(743, "Shoreside Garage: All Cars", IMPORT, story.SHORESIDE, 43, 979, 16))
    n = 800
    for what, island, variable, steps in (
            ("Paramedic: {} patients", 0, 1078, (10, 20, 35, 50, 70)),
            ("Firefighter: {} fires in Portland", story.PORTLAND, 1083, (5, 10, 20)),
            ("Firefighter: {} fires on Staunton Island", story.STAUNTON, 1084, (5, 10, 20)),
            ("Firefighter: {} fires in Shoreside Vale", story.SHORESIDE, 1085, (5, 10, 20)),
            ("Vigilante: {} criminals in Portland", story.PORTLAND, 1075, (5, 10, 20)),
            ("Vigilante: {} criminals on Staunton Island", story.STAUNTON, 1076, (5, 10, 20)),
            ("Vigilante: {} criminals in Shoreside Vale", story.SHORESIDE, 1077, (5, 10, 20)),
            ("Taxi: {} fares", 0, 395, (10, 25, 50, 100))):
        for step in steps:
            n += 1
            add(Check(n, what.format(step), SIDE_JOB, island, step, variable, step))
    add(Check(828, "Paramedic: level 12", SIDE_JOB, 0, 112, 1295, 13))
    add(Check(829, "Vigilante: 10 criminals in one go", SIDE_JOB, 0, 110, 1418, 15))
    street = [(row, PICKUP_NAMES[row[1]], story.island_at(row[4], row[5])) for row in STREET_PICKUPS]
    together = Counter((name, row[7]) for row, name, _ in street)
    seen: Counter = Counter()
    for row, name, island in street:
        variable, model, _, _, x, y, z, area = row
        seen[name, area] += 1
        label = f"{name} ({area})" + (f" {seen[name, area]}" if together[name, area] > 1 else "")
        add(Check(300 + variable, label, STREET_WEAPON if model in WEAPON_MODELS else STREET_ITEM, island, variable, places=((x, y, z),)))
    for variable, (model, places) in HIDEOUT_PICKUPS.items():
        name, _ = HIDEOUT_NAMES[variable]
        add(Check(variable, f"Hideout: {name}", HIDEOUT, 0, variable - 1056, places=places, needs_item=f"Hideout {name}"))
    for i, (variable, model, x, y, z, name) in enumerate(SHOP_PICKUPS, 1):
        add(Check(1100 + i, name, GUN_SHOP, story.island_at(x, y), i, places=((x, y, z),),
                  after={goods: slot for goods, _, slot in IN_STOCK}.get(variable, 0)))
    return checks


CHECKS: Tuple[Check, ...] = tuple(_make())
CHECK_BY_NAME: Dict[str, Check] = {c.name: c for c in CHECKS}
BIT: Dict[str, int] = {c.name: i for i, c in enumerate(CHECKS)}
# the switches behind "Hideout ..." items, in the order of the grant variables
HIDEOUT_GRANTS: Tuple[Tuple[int, str], ...] = tuple((v, f"Hideout {HIDEOUT_NAMES[v][0]}") for v in sorted(HIDEOUT_NAMES))


def _check() -> None:
    if len({c.code for c in CHECKS}) != len(CHECKS) or len(CHECK_BY_NAME) != len(CHECKS):
        raise ValueError("two checks share a code or a name")
    for c in CHECKS:
        if bool(c.places) == bool(c.variable):
            raise ValueError(f"{c.name}: either a variable or a place")
    spots = [p for c in CHECKS for p in c.places]
    for i, a in enumerate(spots):
        for b in spots[:i]:
            if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5 and abs(a[2] - b[2]) < 0.5:
                raise ValueError(f"two pickups in one place: {a}")


_check()

# The weapons that are items: (name, the game's number, ammunition, how often)
WEAPONS: Tuple[Tuple[str, int, int, int], ...] = (
    ("Baseball Bat", 1, 1, 2), ("Pistol", 2, 120, 6), ("Uzi", 3, 250, 8), ("Shotgun", 4, 50, 8), ("AK47", 5, 210, 7),
    ("M16", 6, 300, 5), ("Sniper Rifle", 7, 25, 5), ("Rocket Launcher", 8, 8, 3), ("Flamethrower", 9, 500, 3),
    ("Molotov Cocktails", 10, 10, 5), ("Grenades", 11, 10, 6))

# What a side job gives for good, and the check that stands at its end. The items are called "Upgrade: ..."
UPGRADES: Tuple[Tuple[str, str], ...] = (
    ("Never Get Tired", "Paramedic: level 12"),
    ("Get Out Of Jail Free Card", "Vigilante: 10 criminals in one go"),
)
