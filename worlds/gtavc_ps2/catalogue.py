"""Everything in Grand Theft Auto: Vice City that can be a check, and everything the pickups and rewards can give.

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
    (479.6, -1718.5, 15.6, "Ocean Beach"),
    (708.4, -498.2, 12.3, "Washington Beach"),
    (-213.0, -1647.1, 13.1, "Ocean Beach"),
    (-368.4, -1733.2, 11.6, "Viceport"),
    (-104.3, -1600.3, 10.4, "Ocean Beach"),
    (-234.7, -1082.6, 13.6, "Ocean Beach"),
    (88.0, -991.7, 19.1, "Ocean Beach"),
    (205.4, -888.9, 12.1, "Washington Beach"),
    (183.1, -652.9, 10.8, "Washington Beach"),
    (370.9, -469.5, 13.8, "Washington Beach"),
    (298.8, -278.5, 11.9, "Vice Point"),
    (321.8, -774.3, 22.8, "Washington Beach"),
    (491.8, -45.3, 10.0, "Vice Point"),
    (472.8, 116.0, 11.2, "Vice Point"),
    (379.6, 212.9, 11.3, "Vice Point"),
    (290.1, 295.4, 13.5, "Vice Point"),
    (470.9, 1123.6, 24.5, "Vice Point"),
    (407.6, 1018.2, 25.3, "Vice Point"),
    (561.6, 1157.1, 18.9, "Vice Point"),
    (891.8, 873.8, 16.4, "Vice Point"),
    (353.7, -564.3, 56.4, "Washington Beach"),
    (306.9, 1177.5, 17.4, "Vice Point"),
    (271.3, 932.9, 9.8, "Vice Point"),
    (328.7, 717.2, 22.8, "Vice Point"),
    (473.3, 16.4, 33.0, "Vice Point"),
    (352.5, 282.2, 19.6, "Vice Point"),
    (70.1, -479.6, 13.6, "Washington Beach"),
    (53.6, -446.5, 7.6, "Washington Beach"),
    (266.3, -249.9, 36.1, "Vice Point"),
    (413.9, 1217.4, 18.4, "Vice Point"),
    (-172.4, -1341.3, 3.9, "Ocean Beach"),
    (-233.1, -931.2, 9.8, "Ocean Beach"),
    (69.7, -796.6, 11.7, "Washington Beach"),
    (107.5, -551.9, 14.7, "Washington Beach"),
    (233.9, -132.2, 8.0, "Vice Point"),
    (424.5, 89.3, 11.3, "Vice Point"),
    (401.6, 431.1, 11.4, "Vice Point"),
    (193.9, 678.8, 12.9, "Vice Point"),
    (589.4, 36.0, 16.7, "Vice Point"),
    (519.9, -135.4, 35.2, "Vice Point"),
    (-41.8, 922.4, 19.4, "Prawn Island"),
    (-16.1, 991.7, 10.9, "Prawn Island"),
    (60.7, 916.5, 10.8, "Prawn Island"),
    (-68.9, 1124.0, 17.0, "Prawn Island"),
    (82.7, 1113.8, 18.7, "Prawn Island"),
    (70.5, 599.3, 14.5, "Leaf Links"),
    (162.4, 246.4, 12.2, "Leaf Links"),
    (43.1, -150.9, 12.2, "Leaf Links"),
    (-46.6, 257.7, 24.5, "Leaf Links"),
    (43.4, -15.0, 17.3, "Leaf Links"),
    (-236.9, -588.1, 10.3, "Starfish Island"),
    (-519.0, -599.3, 10.3, "Starfish Island"),
    (-580.5, -422.6, 19.8, "Starfish Island"),
    (-310.4, -415.5, 10.1, "Starfish Island"),
    (-245.4, -323.8, 10.2, "Starfish Island"),
    (-246.9, 1219.5, 10.9, "Downtown"),
    (-451.0, 1286.6, 12.6, "Downtown"),
    (-764.3, 1266.0, 11.5, "Downtown"),
    (-1550.1, 1403.1, 8.7, "Downtown"),
    (-790.8, 1119.4, 9.8, "Downtown"),
    (-451.5, 1119.7, 61.7, "Downtown"),
    (-567.4, 776.1, 22.8, "Downtown"),
    (-898.7, 430.4, 10.9, "Downtown"),
    (-979.2, 266.7, 8.9, "Little Haiti"),
    (-856.3, 228.5, 12.9, "Little Haiti"),
    (-1072.5, 351.7, 11.2, "Little Haiti"),
    (-1161.6, 431.1, 11.0, "Downtown"),
    (-975.1, 191.9, 12.6, "Little Haiti"),
    (-1033.4, 44.0, 11.1, "Little Haiti"),
    (-994.0, -250.3, 10.7, "Little Havana"),
    (-1104.9, -120.9, 20.1, "Little Haiti"),
    (-1131.6, -355.4, 15.0, "Little Havana"),
    (-1195.2, -317.7, 10.9, "Little Havana"),
    (-1093.7, -600.1, 26.0, "Little Havana"),
    (-1179.9, -576.3, 12.0, "Little Havana"),
    (-1018.2, -874.1, 17.9, "Little Havana"),
    (-855.3, -631.8, 11.3, "Little Havana"),
    (-1179.2, -718.8, 22.8, "Little Havana"),
    (-802.9, -1184.6, 11.1, "Viceport"),
    (-620.8, -1342.4, 16.3, "Viceport"),
    (-1024.6, -1494.6, 19.4, "Viceport"),
    (-1090.2, -1199.2, 11.2, "Viceport"),
    (-829.2, -1461.0, 12.6, "Viceport"),
    (-1160.6, -1333.8, 14.9, "Viceport"),
    (-1369.3, -1255.7, 18.2, "Escobar International"),
    (-1280.9, -1146.5, 22.2, "Escobar International"),
    (-1773.8, -1053.2, 14.8, "Escobar International"),
    (-1187.3, -1041.4, 14.8, "Viceport"),
    (-1477.3, -881.0, 32.4, "Escobar International"),
    (-1561.8, -1059.5, 14.8, "Escobar International"),
    (-1349.1, -1090.4, 24.5, "Escobar International"),
    (-1567.3, -1055.5, 21.3, "Escobar International"),
    (-1366.4, -928.0, 20.8, "Escobar International"),
    (-1523.5, -819.1, 14.8, "Escobar International"),
    (-1829.1, -887.6, 14.8, "Escobar International"),
    (-1726.5, -419.2, 14.8, "Escobar International"),
    (-1737.2, -299.2, 14.8, "Escobar International"),
    (-1328.0, -537.1, 13.9, "Escobar International"),
    (-1063.5, -965.5, 14.8, "Viceport"),
    (-1265.8, -1346.9, 29.6, "Escobar International"),
)

RAMPAGES: Tuple[Tuple[float, float, float, str], ...] = (
    (218.22, -1613.76, 11.06, "Ocean Beach"),
    (-1435.29, -833.645, 30.0599, "Escobar International"),
    (234.86, 34.22, 9.98, "Vice Point"),
    (479.69, 1110.1801, 17.33, "Vice Point"),
    (370.63, 1125.86, 26.5, "Vice Point"),
    (144.449, -545.234, 14.751, "Washington Beach"),
    (-1100.625, 1453.4301, 8.73, "Downtown"),
    (-908.317, 744.149, 11.092, "Downtown"),
    (-508.768, 1149.203, 18.172, "Downtown"),
    (-789.41, 592.56, 11.1, "Downtown"),
    (-1011.37, -170.64, 10.99, "Little Haiti"),
    (68.702, -1119.231, 10.458, "Ocean Beach"),
    (85.623, -1259.86, 17.092, "Ocean Beach"),
    (-679.66, -419.712, 10.469, "Starfish Island"),
    (-1176.3409, -702.975, 22.662, "Little Havana"),
    (-626.642, -1354.85, 16.373, "Viceport"),
    (-1519.33, -292.236, 14.86, "Escobar International"),
    (-956.113, -1206.33, 14.86, "Viceport"),
    (-890.184, -489.655, 36.2, "Little Havana"),
    (3.426, -1147.0, 10.45, "Ocean Beach"),
    (468.656, -1608.79, 11.03, "Ocean Beach"),
    (587.795, 1206.26, 15.64, "Vice Point"),
    (300.673, 1324.88, 22.919, "Vice Point"),
    (217.247, 261.372, 8.71, "Vice Point"),
    (-366.44, -1742.1, 11.426, "Viceport"),
    (-448.796, 1249.27, 11.75, "Downtown"),
    (-674.22, 1162.7, 28.15, "Downtown"),
    (-1143.48, -410.87, 10.95, "Little Havana"),
    (624.26, -230.158, 23.915, "Vice Point"),
    (-34.13, -948.707, 21.772, "Ocean Beach"),
    (593.315, -352.826, 13.711, "Washington Beach"),
    (-1234.83, -90.378, 11.43, "Escobar International"),
    (-1483.47, -881.677, 14.87, "Escobar International"),
    (-194.701, -1085.067, 15.66, "Ocean Beach"),
    (-983.373, -353.997, 13.84, "Little Havana"),
)

STUNTS: Tuple[Tuple[int, int, str], ...] = (
    (-1488, -1045, "Escobar International"),
    (-1353, -755, "Escobar International"),
    (-1216, -912, "Escobar International"),
    (-1252, -1055, "Escobar International"),
    (-1552, -1076, "Escobar International"),
    (-1596, -1273, "Escobar International"),
    (-1553, -1231, "Escobar International"),
    (-1340, -998, "Escobar International"),
    (25, 898, "Prawn Island"),
    (317, -223, "Vice Point"),
    (-674, 1162, "Downtown"),
    (-530, 830, "Downtown"),
    (-839, 1154, "Downtown"),
    (-312, 1109, "Downtown"),
    (-1012, -30, "Little Haiti"),
    (-943, -115, "Little Haiti"),
    (-901, 261, "Little Haiti"),
    (-1042, -569, "Little Havana"),
    (209, -964, "Ocean Beach"),
    (46, -964, "Ocean Beach"),
    (436, -334, "Vice Point"),
    (110, -1231, "Ocean Beach"),
    (7, -1246, "Ocean Beach"),
    (9, -1327, "Ocean Beach"),
    (-321, -1379, "Viceport"),
    (-321, -1277, "Viceport"),
    (218, -1152, "Ocean Beach"),
    (259, -946, "Ocean Beach"),
    (444, -118, "Vice Point"),
    (284, -494, "Washington Beach"),
    (371, -710, "Washington Beach"),
    (462, -522, "Washington Beach"),
    (454, -505, "Washington Beach"),
    (461, -383, "Washington Beach"),
    (259, -481, "Washington Beach"),
    (-347, -291, "Starfish Island"),
)

FOR_SALE = 1    # a pickup of this type costs money
STREET_PICKUPS: Tuple[Tuple[int, int, int, int, float, float, float, str], ...] = (
    # variable, model, type, ammunition, x, y, z, area
    (110, -4, 15, 0, 393.9, -60.2, 11.5, "Vice Point"),
    (111, -4, 15, 0, 116.0, -1313.1, 4.4, "Ocean Beach"),
    (112, -4, 15, 0, 393.7, -660.6, 10.7, "Washington Beach"),
    (113, -4, 15, 0, 470.7, 70.1, 10.8, "Vice Point"),
    (114, -4, 15, 0, 382.7, 364.1, 10.8, "Vice Point"),
    (115, -4, 15, 0, 422.4, 971.2, 12.1, "Vice Point"),
    (116, -4, 15, 0, 89.1, 887.4, 10.5, "Prawn Island"),
    (117, -4, 15, 0, -822.7, 1304.5, 11.7, "Downtown"),
    (118, -4, 15, 0, -900.69, 251.4, 17.1, "Little Haiti"),
    (119, -4, 15, 0, -973.7, 61.0, 10.4, "Little Haiti"),
    (120, -4, 15, 0, -937.9, -114.1, 17.0, "Little Haiti"),
    (121, -4, 15, 0, -1015.9, -627.9, 11.2, "Little Havana"),
    (122, -4, 15, 0, -906.3, -834.0, 15.7, "Little Havana"),
    (1986, 264, 2, 0, 206.7, -1254.4, 12.0, "Ocean Beach"),
    (1987, 274, 15, 34, -228.4, -1318.2, 9.1, "Ocean Beach"),
    (1988, 274, 15, 34, 340.5, -249.5, 12.5, "Vice Point"),
    (1989, 277, 15, 16, 42.3, -959.2, 21.8, "Ocean Beach"),
    (1990, 277, 15, 16, 568.9, -449.3, 11.1, "Washington Beach"),
    (1991, 281, 15, 100, 287.9, 50.7, 10.8, "Vice Point"),
    (1992, 271, 15, 4, 362.2, -500.5, 12.3, "Washington Beach"),
    (1993, 266, 15, 0, 402.6, 102.5, 11.4, "Vice Point"),
    (1994, 276, 15, 60, 418.9, 589.9, 18.3, "Vice Point"),
    (1995, 268, 15, 0, 476.9, 1014.9, 19.2, "Vice Point"),
    (1996, 262, 15, 0, 402.4, -488.3, 12.4, "Washington Beach"),
    (1997, 291, 15, 4, 556.6, 207.4, 14.5, "Vice Point"),
    (1998, 259, 15, 0, 224.0, -1207.5, 11.0, "Ocean Beach"),
    (1999, 263, 15, 0, 118.7, -1546.1, 10.8, "Ocean Beach"),
    (2000, 267, 15, 0, 56.6, -459.3, 11.4, "Washington Beach"),
    (2001, 282, 15, 60, 5.4, -1277.0, 10.4, "Ocean Beach"),
    (2002, 280, 15, 60, -32.8, 1019.2, 13.0, "Prawn Island"),
    (2003, 282, 15, 60, 17.3, 1145.7, 23.5, "Prawn Island"),
    (2004, 261, 2, 0, 95.0, 279.2, 21.8, "Leaf Links"),
    (2005, 288, 15, 300, -546.0, -418.9, 9.8, "Starfish Island"),
    (2006, 285, 15, 20, -476.4, -571.2, 12.9, "Starfish Island"),
    (2007, 268, 15, 0, -554.11, -547.7, 10.7, "Starfish Island"),
    (2008, 272, 15, 4, -755.7, 1347.5, 11.8, "Downtown"),
    (2009, 282, 15, 60, -545.8, 694.6, 11.0, "Downtown"),
    (2010, 280, 15, 60, -980.4, 118.7, 9.3, "Little Haiti"),
    (2011, 280, 15, 60, -1221.0, -641.6, 11.7, "Escobar International"),
    (2012, 285, 15, 20, -742.1, -949.9, 9.9, "Viceport"),
    (2013, 287, 15, 4, -995.1, -1178.1, 13.6, "Viceport"),
    (2014, 283, 15, 60, -713.3, -1466.0, 11.2, "Viceport"),
    (2015, 288, 15, 300, -1015.1, -1392.9, 11.5, "Viceport"),
    (2016, 278, 15, 14, -1359.0, -742.2, 14.9, "Escobar International"),
    (2017, 289, 15, 100, -1744.9, -288.9, 29.7, "Escobar International"),
    (2018, 270, 15, 4, -939.8, -464.9, 10.9, "Little Havana"),
    (2019, 275, 15, 12, -1182.7, -61.1, 11.4, "Little Haiti"),
    (2020, 279, 15, 10, -1305.2, 177.1, 11.4, "Junk Yard"),
    (2021, 286, 15, 14, -1114.3, -602.0, 26.0, "Little Havana"),
    (2022, 269, 2, 0, 30.0, -1330.9, 13.0, "Ocean Beach"),
    (2023, 282, 15, 60, 157.0, -895.3, 12.3, "Washington Beach"),
    (2024, -86, 1, 0, -113.2, -975.7, 10.4, "Ocean Beach"),
    (2025, -86, 15, 0, -225.1, -1158.1, 9.1, "Ocean Beach"),
    (2026, -86, 15, 0, 456.2, -471.4, 16.6, "Washington Beach"),
    (2027, -86, 15, 0, 377.4, 467.7, 11.6, "Vice Point"),
    (2028, -86, 1, 0, 469.6, 697.4, 11.7, "Vice Point"),
    (2029, -86, 15, 0, 385.3, 1210.9, 19.4, "Vice Point"),
    (2030, -86, 1, 0, 384.3, 756.6, 11.7, "Vice Point"),
    (2031, -86, 15, 0, 10.7, 1099.0, 16.6, "Prawn Island"),
    (2032, -86, 15, 0, 85.3, 402.7, 19.8, "Leaf Links"),
    (2033, -86, 15, 0, -711.7, -501.7, 11.3, "Starfish Island"),
    (2034, -86, 15, 0, -404.0, -588.0, 11.6, "Starfish Island"),
    (2035, -86, 15, 0, -478.1, 1438.5, 16.1, "Downtown"),
    (2036, -86, 15, 0, -675.0, 1263.3, 25.1, "Downtown"),
    (2037, -86, 15, 0, -821.8, 1144.8, 26.1, "Downtown"),
    (2038, -86, 15, 0, -1139.4, 55.4, 11.2, "Little Haiti"),
    (2039, -86, 15, 0, -1290.9, 91.9, 26.9, "Junk Yard"),
    (2040, -86, 1, 0, -885.4, -483.4, 13.1, "Little Havana"),
    (2041, -86, 15, 0, -925.1, -638.3, 16.0, "Little Havana"),
    (2042, -86, 15, 0, -692.4, -1283.8, 11.1, "Viceport"),
    (2043, -86, 15, 0, -655.1, -1506.3, 8.1, "Viceport"),
    (2044, -86, 15, 0, -1399.4, -865.9, 20.9, "Escobar International"),
    (2045, -86, 1, 0, -822.6, 1137.3, 12.4, "Downtown"),
    (2046, -86, 1, 0, -851.4, -78.8, 11.5, "Little Haiti"),
    (2047, -86, 1, 0, -834.2, 740.6, 11.3, "Downtown"),
    (2048, -86, 2, 0, -406.2503, -566.4947, 19.5804, "Starfish Island"),
    (2049, -18, 15, 0, 4.9, -1239.2, 19.2, "Ocean Beach"),
    (2050, -18, 15, 0, 205.7, -885.7, 12.2, "Washington Beach"),
    (2051, -18, 15, 0, 148.8, -349.9, 8.7, "Vice City"),
    (2052, -18, 15, 0, 520.2, -171.2, 13.9, "Vice Point"),
    (2053, -18, 15, 0, 430.8, 162.1, 11.8, "Vice Point"),
    (2054, -18, 15, 0, 416.1, 517.7, 11.2, "Vice Point"),
    (2055, -18, 15, 0, 350.2, 884.8, 25.5, "Vice Point"),
    (2056, -18, 15, 0, 535.3, 1214.1, 18.9, "Vice Point"),
    (2057, -18, 15, 0, 42.8, 951.1, 11.0, "Prawn Island"),
    (2058, -18, 15, 0, -70.8, 510.6, 11.6, "Leaf Links"),
    (2059, -18, 15, 0, -1695.6, -289.4, 29.7, "Escobar International"),
    (2060, -18, 15, 0, -567.6, 1370.36, 16.4, "Downtown"),
    (2061, -18, 15, 0, -921.9, 722.9, 11.0, "Downtown"),
    (2062, -18, 15, 0, -1171.0, -457.4, 10.7, "Little Havana"),
    (2063, -18, 15, 0, -1058.9, -240.6, 18.2, "Little Haiti"),
    (2064, -18, 15, 0, -625.5, 622.2, 11.7, "Downtown"),
    (2065, -18, 15, 0, -733.5, -1294.7, 12.4, "Viceport"),
    (2066, -18, 15, 0, -1177.0, -915.3, 14.9, "Viceport"),
    (2067, -87, 15, 0, -37.7, -938.3, 10.5, "Ocean Beach"),
    (2068, -87, 15, 0, 471.1, -444.1, 10.6, "Washington Beach"),
    (2069, -87, 15, 0, 448.6, 16.6, 11.0, "Vice Point"),
    (2070, -87, 15, 0, 425.6, 221.1, 16.2, "Vice Point"),
    (2071, -87, 15, 0, 428.4, 947.5, 13.2, "Vice Point"),
    (2072, -87, 1, 0, 385.6, 752.3, 11.7, "Vice Point"),
    (2073, -87, 15, 0, -366.6, -500.3, 11.3, "Starfish Island"),
    (2074, -87, 15, 0, -342.2, -591.5, 36.9, "Starfish Island"),
    (2075, -87, 15, 0, -381.2, 1065.2, 13.0, "Downtown"),
    (2076, -87, 15, 0, -730.1, 1226.3, 24.2, "Downtown"),
    (2077, -87, 15, 0, -1095.1, 99.4, 12.3, "Little Haiti"),
    (2078, -87, 15, 0, -967.1, -62.6, 11.0, "Little Haiti"),
    (2079, -87, 15, 0, -1022.1, -547.0, 11.2, "Little Havana"),
    (2080, -87, 15, 0, -882.0, 111.2, 9.3, "Little Haiti"),
    (2081, -87, 1, 0, -857.1, -83.6, 11.5, "Little Haiti"),
    (2082, -87, 1, 0, -839.0, 740.6, 11.3, "Downtown"),
)

HIDEOUT_PICKUPS: Dict[int, Tuple[int, Tuple[Tuple[float, float, float], ...]]] = {
    # variable: (model, places in the Vercetti Estate, the Ocean View Hotel, the Hyman Condo)
    1305: (-18, ((-314.7, -551.2, 10.3), (214.2, -1275.7, 19.2), (-813.1, 1344.7, 66.4))),
    1306: (269, ((-310.7, -551.2, 10.3), (210.2, -1274.7, 19.2), (-817.1, 1344.7, 66.4))),
    1307: (275, ((-306.7, -551.2, 10.3), (206.2, -1273.7, 19.2), (-821.1, 1344.7, 66.4))),
    1308: (288, ((-302.7, -551.2, 10.3), (224.2, -1273.1, 19.2), (-825.1, 1344.7, 66.4))),
    1309: (286, ((-298.7, -551.2, 10.3), (228.2, -1279.2, 19.2), (-830.1, 1344.7, 66.4))),
    1310: (290, ((-294.7, -551.2, 10.3), (226.0, -1268.6, 20.1), (-833.1, 1344.7, 66.4))),
    1311: (287, ((-290.7, -551.2, 10.3), (231.7, -1264.4, 20.1), (-839.0, 1351.6, 66.4))),
}

ROBBERIES: Tuple[Tuple[int, float, float, str], ...] = (
    # variable, x, y, area
    (886, 202.7, -474.1, "Washington Beach"),
    (887, 364.9, 1078.0, "Vice Point"),
    (888, -967.5, -693.2, "Little Havana"),
    (1531, -859.2, -632.7, "Little Havana"),
    (1532, -854.3, 850.0, "Downtown"),
    (1533, -830.4, 741.9, "Downtown"),
    (1534, -846.6, -72.6, "Little Haiti"),
    (1535, 379.9, 210.2, "Vice Point"),
    (1536, 383.2, 759.7, "Vice Point"),
    (1537, 449.7, 781.5, "Vice Point"),
    (1538, 352.7, 1111.3, "Vice Point"),
    (1539, 423.5, 1039.4, "Vice Point"),
    (1540, 468.7, 1206.6, "Vice Point"),
    (1541, -1167.5, -613.5, "Little Havana"),
    (1542, -1192.2, -323.7, "Little Havana"),
)

# Pickups that a mission leaves behind: (slot, variable, model, type, ammunition, x, y, z, area)
LATER_PICKUPS: Tuple[Tuple[int, int, int, int, int, float, float, float, str], ...] = (
    (16, 77, 280, 15, 120, -330.9, -569.7, 11.6, "Vercetti Estate"),
    (16, 78, 277, 15, 50, -335.9, -569.5, 11.6, "Vercetti Estate"),
    (16, 79, -86, 2, 0, -330.702, -573.366, 11.6, "Vercetti Estate"),
    (16, 80, -18, 2, 0, -336.0, -573.7, 11.6, "Vercetti Estate"),
    (24, 1294, 263, 2, 0, 468.5, -54.2, 15.7, "Malibu Club"),
)

# ---------------------------------------------------------------- names
WEAPON_MODELS: Dict[int, str] = {
    259: "Brass Knuckles", 260: "Screwdriver", 261: "Golf Club", 262: "Nightstick", 263: "Knife", 264: "Baseball Bat",
    265: "Hammer", 266: "Meat Cleaver", 267: "Machete", 268: "Katana", 269: "Chainsaw", 270: "Grenades", 271: "Tear Gas",
    272: "Molotov Cocktails", 274: "Pistol", 275: "Python", 276: "Kruger", 277: "Shotgun", 278: "SPAS-12", 279: "Stubby Shotgun",
    280: "M4", 281: "TEC-9", 282: "Uzi", 283: "Ingram", 284: "MP5", 285: "Sniper Rifle", 286: "PSG-1", 287: "Rocket Launcher",
    288: "Flamethrower", 289: "M60", 290: "Minigun", 291: "Remote Grenades", 292: "Camera"}
BRIBE, ARMOUR, HEALTH, ADRENALINE = -4, -18, -86, -87       # models by name in MAIN.SCM's own list
PICKUP_NAMES: Dict[int, str] = {**WEAPON_MODELS, HEALTH: "Health", ARMOUR: "Body Armour", ADRENALINE: "Adrenaline", BRIBE: "Police Bribe"}

# The four lists of Sunshine Autos, in the order of the places in the garage (0x43BE70 in the program)
IMPORTS: Tuple[Tuple[str, ...], ...] = (
    ("Landstalker", "Idaho", "Esperanto", "Stallion", "Rancher", "Blista Compact"),
    ("Sabre", "Virgo", "Sentinel", "Stretch", "Washington", "Admiral"),
    ("Cheetah", "Infernus", "Banshee", "Phoenix", "Comet", "Stinger"),
    ("Voodoo", "Cuban Hermes", "Caddy", "Baggage Handler", "Mr Whoopee", "Pizza Boy"))

# The rewards for hidden packages. The first seven lie in the hideouts: variable of the pickup: (name, packages)
HIDEOUT_NAMES: Dict[int, Tuple[str, int]] = {
    1305: ("Body Armour", 10), 1306: ("Chainsaw", 20), 1307: ("Python", 30), 1308: ("Flamethrower", 40), 1309: ("PSG-1", 50),
    1310: ("Minigun", 60), 1311: ("Rocket Launcher", 70)}
# the last three are vehicles that stand somewhere: variable of the car generator(s): (name, packages, where)
PARKED_NAMES: Dict[int, Tuple[str, int, str]] = {
    1964: ("Sea Sparrow", 80, "Vercetti Estate"), 1965: ("Rhino", 90, "Fort Baxter Air Base"),
    1966: ("Hunter", 100, "Fort Baxter Air Base")}

# What the shops sell: (code, shop, name, price, the slot after which it is in stock). The shops hand their goods over by
# script, so the patcher counts each purchase in a variable of its own.
AMMU1, AMMU2, AMMU3, HARD1, HARD2, HARD3 = (
    "Ocean Beach Ammu-Nation", "North Point Mall Ammu-Nation", "Downtown Ammu-Nation", "Washington Beach Hardware Store",
    "Vice Point Hardware Store", "Little Havana Hardware Store")
SHOP_GOODS: Tuple[Tuple[int, str, str, int, int], ...] = (
    (1, AMMU1, "Pistol", 100, 0), (2, AMMU1, "Ingram", 300, 0), (3, AMMU1, "Shotgun", 500, 8), (4, AMMU1, "Kruger", 1000, 9),
    (5, AMMU1, "Body Armour", 200, 5),
    (6, AMMU2, "Pistol", 100, 0), (7, AMMU2, "Uzi", 400, 12), (8, AMMU2, "Stubby Shotgun", 600, 13),
    (9, AMMU2, "Sniper Rifle", 1500, 0), (10, AMMU2, "Grenades", 300, 0), (11, AMMU2, "Body Armour", 200, 5),
    (12, AMMU3, "Python", 2000, 16), (13, AMMU3, "MP5", 3000, 16), (14, AMMU3, "SPAS-12", 4000, 32), (15, AMMU3, "M4", 5000, 16),
    (16, AMMU3, "PSG-1", 6000, 31), (17, AMMU3, "Body Armour", 200, 0),
    (18, HARD1, "Screwdriver", 10, 0), (19, HARD1, "Hammer", 20, 0), (20, HARD1, "Meat Cleaver", 50, 0),
    (21, HARD1, "Baseball Bat", 80, 6), (22, HARD1, "Machete", 100, 7),
    (23, HARD2, "Screwdriver", 10, 0), (24, HARD2, "Hammer", 20, 0), (25, HARD2, "Meat Cleaver", 50, 0), (26, HARD2, "Knife", 90, 0),
    (27, HARD2, "Katana", 300, 12),
    (28, HARD3, "Screwdriver", 10, 0), (29, HARD3, "Hammer", 20, 0), (30, HARD3, "Meat Cleaver", 50, 0), (31, HARD3, "Machete", 100, 0),
    (32, HARD3, "Chainsaw", 500, 0))
# Phil's own shop opens after "Boomshine Saigon". Here the goods are pickups: (variable, model, x, y, z)
PHILS_GOODS: Tuple[Tuple[int, int, float, float, float], ...] = (
    (4330, 289, -1105.9, 335.3, 11.1), (4331, 287, -1105.9, 330.3, 11.1), (4332, 290, -1105.9, 325.3, 11.1), (4333, 291, -1105.9, 320.3, 11.1))

# (outfit, name, the slot that brings it, the property that brings it, places)
OUTFITS: Tuple[Tuple[int, str, int, int, Tuple[Tuple[float, float, float], ...]], ...] = (
    (1, "Street", 3, 0, ((226.4, -1265.6, 20.1), (-384.5, -591.9, 25.3), (-820.2, 1364.1, 66.4))),
    (2, "Soiree", 3, 0, ((97.5, -1133.6, 10.4),)),
    (3, "Coveralls", 6, 0, ((364.2, 1086.1, 19.0),)),
    (4, "Country Club", 18, 0, ((106.5, 253.0, 21.7),)),
    (5, "Havana", 20, 0, ((-1024.5, -433.9, 10.9), (-1025.2, -429.2, 10.8))),
    (6, "Cop", 33, 0, ((405.7, -485.6, 12.3),)),
    (7, "Bank Job", 24, 0, ((465.3, -57.4, 15.7),)),
    (8, "Casual", 7, 0, ((414.3, 1042.0, 25.4),)),
    (9, "Mr Vercetti", 0, 43, ((158.3, -1275.9, 10.6),)),
    (10, "Tracksuit", 15, 0, ((-917.4, 885.1, 11.0),)),
    (11, "Second Tracksuit", 0, 0, ((-1200.3, -322.9, 10.9),)),
    (12, "Frankie", 16, 0, ((-382.6, -585.9, 25.3),)),
)

# ---------------------------------------------------------------- the checks
STORY, SIDE_MISSION, PROPERTY, PACKAGE, PACKAGE_REWARD, RAMPAGE, STUNT, ROBBERY, IMPORT, SIDE_JOB, STREET_WEAPON, STREET_ITEM, \
    HIDEOUT, GUN_SHOP, TOOL_SHOP, OUTFIT = CATEGORIES = (
        "story", "side_mission", "property", "package", "package_reward", "rampage", "stunt", "robbery", "import", "side_job",
        "street_weapon", "street_item", "hideout", "gun_shop", "tool_shop", "outfit")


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
    owned: int = 0              # the property that has to be bought first
    collects: str = ""          # it takes `amount` of this collectible
    amount: int = 0


STORES_ROBBED = 1518        # the variable in which the game counts them


def contact_name(key: str) -> str:
    return story.CONTACT[key].name.split(" (")[0]


def story_check(number: int) -> str:
    """A marker by the person it belongs to and the mission the original has there: "Ricardo Diaz 1: The Chase"."""
    slot = story.SLOT[number]
    row = [s.number for s in story.contact_slots(slot.contact)]
    place = f" {row.index(number) + 1}" if len(row) > 1 else ""
    return f"{contact_name(slot.contact)}{place}: {slot.name}"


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
    beach, mainland = story.BEACH, story.MAINLAND
    for s in story.SLOTS:
        add(Check(100 + s.number, story_check(s.number), STORY, story.CONTACT[s.contact].island, s.number, s.flag, reward=s.money,
                  owned=s.buy))

    # what these and the jobs pay stays in the game: they can be done again and again
    for number, name, island, flag, least, _, after, owned in (
            (66, "Shooting Range", mainland, 1591, 1, 500, 22, 0), (79, "Stadium: Hotring", mainland, 1584, 1, 5000, 0, 0),
            (80, "Stadium: Bloodring", mainland, 1585, 1, 1000, 0, 0), (81, "Stadium: Dirtring", mainland, 55, 1, 50000, 0, 0),
            (84, "Downtown Chopper Checkpoint", mainland, 1571, 1, 100, 0, 0), (85, "Ocean Beach Chopper Checkpoint", beach, 1572, 1, 100, 0, 0),
            (86, "Vice Point Chopper Checkpoint", beach, 1573, 1, 100, 0, 0), (87, "Little Haiti Chopper Checkpoint", mainland, 1574, 1, 100, 0, 0),
            (88, "Trial by Dirt", mainland, 363, 1, 500, 0, 0), (89, "Test Track", mainland, 364, 1, 500, 0, 0),
            (90, "PCJ Playground", beach, 339, 1, 500, 0, 0), (91, "Cone Crazy", beach, 351, 1, 200, 0, 0),
            (93, "RC Raider Pickup", mainland, 8141, 1, 100, 0, 0), (94, "RC Bandit Race", beach, 8226, 1, 100, 0, 0),
            (95, "RC Baron Race", beach, 8470, 1, 100, 0, 0), (96, "Checkpoint Charlie", mainland, 607, 1, 0, 0, 42)):
        add(Check(200 + number, name, SIDE_MISSION, island, number, flag, least, after=after, owned=owned))
    for i, (name, _) in enumerate((("Terminal Velocity", 400), ("Ocean Drive", 2000), ("Border Run", 4000), ("Capital Cruise", 8000),
                                       ("Tour!", 20000), ("V.C. Endurance", 40000))):
        add(Check(182 + i, f"Street Race: {name}", SIDE_MISSION, mainland, 82, 1575 + i, owned=37))

    for i, p in enumerate(story.PROPERTIES, 1):
        x, y = PROPERTY_PLACES[p.number]
        add(Check(200 + i, f"Bought: {p.name}", PROPERTY, story.island_at(x, y), p.number, own=f"bought_{p.number}", after=p.needs))

    for i, (x, y, z, area) in enumerate(PACKAGES, 1):
        add(Check(300 + i, f"Hidden Package {i} ({area})", PACKAGE, story.island_at(x, y), i, places=((x, y, z),), reward=100))
    for i in range(1, 11):
        add(Check(400 + i, f"{10 * i} Hidden Packages", PACKAGE_REWARD, 0, 10 * i, 1293, 10 * i, reward=100000 * (i == 10),
                  collects="Hidden Package", amount=10 * i))
    for i, (x, y, z, area) in enumerate(RAMPAGES, 1):
        add(Check(500 + i, f"Rampage {i} ({area})", RAMPAGE, story.island_at(x, y), i, 1425 + i, reward=50 * i))
    add(Check(536, "All Rampages", RAMPAGE, 0, 36, 1390, 35, reward=1000))
    for i, (x, y, area) in enumerate(STUNTS, 1):
        add(Check(600 + i, f"Unique Stunt {i} ({area})", STUNT, story.island_at(x, y), i, 794 + i, reward=100 * i))
    add(Check(637, "All Unique Stunts", STUNT, 0, 37, 791, 36, reward=10000))

    together = Counter(row[3] for row in ROBBERIES)
    seen: Counter = Counter()
    for i, (variable, x, y, area) in enumerate(ROBBERIES, 1):
        seen[area] += 1
        add(Check(650 + i, f"Store Robbery ({area})" + (f" {seen[area]}" if together[area] > 1 else ""), ROBBERY,
                  story.island_at(x, y), i, variable))
    add(Check(666, "All Stores Robbed", ROBBERY, 0, 16, STORES_ROBBED, len(ROBBERIES)))

    for i, cars in enumerate(IMPORTS):
        for k, car in enumerate(cars):
            add(Check(701 + 6 * i + k, f"Sunshine Autos List {i + 1}: {car}", IMPORT, mainland, 10 * (i + 1) + k, own=f"cars_{k + 1}",
                      least=i + 1, owned=37))

    n = 800
    for what, variable, steps, more, owned in (
            ("Taxi Driver: {} fares", 369, (10, 25, 50, 75, 100), 0, 0),
            ("Paramedic: level {}", 6740, (2, 4, 6, 8, 10, 12), 1, 0),
            ("Firefighter: level {}", 6832, (2, 4, 6, 8, 10, 12), 1, 0),
            ("Vigilante: level {}", 6876, (2, 4, 6, 8, 10, 12), 0, 0),
            ("Pizza Boy: level {}", 7979, (2, 4, 6, 8), 1, 0),
            ("Cherry Popper: {} sales", 7842, (10, 25, 50), 0, 39)):
        for step in steps:
            n += 1
            add(Check(n, what.format(step), SIDE_JOB, 0, step, variable, step + more, owned=owned))
    add(Check(841, "Pizza Boy: level 10", SIDE_JOB, 0, 10, 389))
    add(Check(842, "Pole Position Club: $300 spent on a dancer", SIDE_JOB, beach, 300, 1084, owned=43))

    street = [(0, *row) for row in STREET_PICKUPS] + list(LATER_PICKUPS)
    called = lambda model, kind: PICKUP_NAMES[model] + " For Sale" * (kind == FOR_SALE)
    together = Counter((called(row[2], row[3]), row[8]) for row in street)
    seen = Counter()
    for after, variable, model, kind, _, x, y, z, area in street:
        name = called(model, kind)
        seen[name, area] += 1
        label = f"{name} ({area})" + (f" {seen[name, area]}" if together[name, area] > 1 else "")
        code = 2000 + (variable if variable < 1900 else variable - 1700)
        add(Check(code, label, STREET_WEAPON if model in WEAPON_MODELS else STREET_ITEM, story.island_at(x, y), variable,
                  places=((x, y, z),), after=after))
    for variable, (model, places) in HIDEOUT_PICKUPS.items():
        name, _ = HIDEOUT_NAMES[variable]
        add(Check(variable - 200, f"Hideout: {name}", HIDEOUT, 0, variable - 1305, places=places, needs_item=f"Hideout {name}"))
    for number, name, after, owned, places in OUTFITS:
        add(Check(900 + number, f"Outfit: {name}", OUTFIT, story.island_at(*places[0][:2]), number, places=places, after=after, owned=owned))
    for code, shop, name, price, after in SHOP_GOODS:
        add(Check(1200 + code, f"{shop}: {name}", TOOL_SHOP if shop in (HARD1, HARD2, HARD3) else GUN_SHOP, SHOP_ISLANDS[shop], code,
                  own=good(code), after=after))
    for i, (variable, model, x, y, z) in enumerate(PHILS_GOODS, 1):
        add(Check(1240 + i, f"Phil's Place: {WEAPON_MODELS[model]}", GUN_SHOP, mainland, 40 + i, places=((x, y, z),), after=26))
    return checks


SHOP_ISLANDS = {AMMU1: story.BEACH, AMMU2: story.BEACH, AMMU3: story.MAINLAND, HARD1: story.BEACH, HARD2: story.BEACH, HARD3: story.MAINLAND}
PROPERTY_PLACES: Dict[int, Tuple[float, float]] = {
    36: (-1059.6, -274.5), 37: (-1007.3, -869.9), 38: (15.2, 962.6), 39: (-864.3, -576.6), 40: (-1011.7, 203.9), 41: (487.2, -81.5),
    42: (-685.8, -1495.6), 43: (99.5, -1468.5), 44: (428.4, 605.9), 45: (304.5, 376.3), 46: (-834.8, 1306.9), 47: (14.0, -1500.7),
    48: (88.5, -804.7), 49: (531.4, 1273.7), 50: (-560.1, 703.6)}

CHECKS: Tuple[Check, ...] = tuple(_make())
CHECK_BY_NAME: Dict[str, Check] = {c.name: c for c in CHECKS}
BIT: Dict[str, int] = {c.name: i for i, c in enumerate(CHECKS)}
# the switches behind the items for the package rewards, in the order of the grant variables
HIDEOUT_GRANTS: Tuple[Tuple[int, str], ...] = tuple((v, f"Hideout {HIDEOUT_NAMES[v][0]}") for v in sorted(HIDEOUT_NAMES)) + tuple(
    (v, f"Parked {PARKED_NAMES[v][0]}") for v in sorted(PARKED_NAMES))
# the patch's own counters behind some of the checks
OWN_COUNTERS: Tuple[str, ...] = tuple(dict.fromkeys(c.own for c in CHECKS if c.own and not c.own.startswith("bought_")))


def _check() -> None:
    if len({c.code for c in CHECKS}) != len(CHECKS) or len(CHECK_BY_NAME) != len(CHECKS):
        raise ValueError("two checks share a code or a name")
    for c in CHECKS:
        if bool(c.places) + bool(c.variable) * (c.category not in (STREET_WEAPON, STREET_ITEM)) + bool(c.own) != 1:
            raise ValueError(f"{c.name}: exactly one of a variable, a counter and a place")
        if c.after and c.after not in story.SLOT or c.owned and c.owned not in story.PROPERTY:
            raise ValueError(f"{c.name} waits for something that does not exist")
    spots = [p for c in CHECKS for p in c.places]
    for i, a in enumerate(spots):
        for b in spots[:i]:
            if abs(a[0] - b[0]) < 0.5 and abs(a[1] - b[1]) < 0.5:
                raise ValueError(f"two pickups in one place: {a}")


_check()

# The weapons that are items: (name, the game's number, ammunition, how often)
WEAPONS: Tuple[Tuple[str, int, int, int], ...] = (
    ("Brass Knuckles", 1, 1, 1), ("Baseball Bat", 6, 1, 1), ("Machete", 9, 1, 1), ("Katana", 10, 1, 2), ("Chainsaw", 11, 1, 2),
    ("Pistol", 17, 120, 4), ("Python", 18, 48, 4), ("Shotgun", 19, 50, 4), ("SPAS-12", 20, 40, 4), ("Stubby Shotgun", 21, 40, 4),
    ("TEC-9", 22, 200, 4), ("Uzi", 23, 240, 4), ("Ingram", 24, 240, 4), ("MP5", 25, 240, 4), ("M4", 26, 210, 4),
    ("Kruger", 27, 210, 4), ("Sniper Rifle", 28, 25, 3), ("PSG-1", 29, 25, 2), ("Rocket Launcher", 30, 8, 2),
    ("Flamethrower", 31, 500, 2), ("M60", 32, 200, 2), ("Minigun", 33, 500, 1), ("Molotov Cocktails", 15, 10, 3),
    ("Grenades", 12, 10, 3), ("Remote Grenades", 13, 10, 2), ("Screwdriver", 2, 1, 1), ("Knife", 5, 1, 1), ("Hammer", 7, 1, 1),
    ("Meat Cleaver", 8, 1, 1))

# What a side job gives for good, and the check that stands at its end. The items are called "Upgrade: ..."
UPGRADES: Tuple[Tuple[str, str], ...] = (
    ("Never Get Tired", "Paramedic: level 12"),
    ("Fireproof", "Firefighter: level 12"),
    ("More Armour", "Vigilante: level 12"),
    ("More Health", "Pizza Boy: level 10"),
    ("Taxi Boost Jump", "Taxi Driver: 100 fares"),
    ("Fast Reload", "Shooting Range"),
)
