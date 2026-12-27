"""Everything in Grand Theft Auto: San Andreas that can be a check, and everything the pickups and rewards can give.

The coordinates and variable numbers were read in the disc's own MAIN.SCM and SHOPPING.DAT. Like story.py this file is
read by the patcher (which tells the add-on what to watch), by the Archipelago world and by the client.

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

ARMOUR, BRIBE = -95, -96    # the script's own names for two models
AMMU, CLUCKIN, PIZZA, BURGER = "Ammu-Nation", "Cluckin' Bell", "Well Stacked Pizza", "Burger Shot"
BINCO, PROLAPS, SUBURBAN, ZIP, VICTIM, DIDIER = "Binco", "ProLaps", "Sub Urban", "Zip", "Victim", "Didier Sachs"
BARBER, TATTOO = "Barber", "Tattoo Parlor"

# The Ballas', Vagos' and Aztecas' graffiti, in the order of the game's own list
TAGS: Tuple[Tuple[float, float, float, str], ...] = (
    (1549.89, -1714.52, 15.1, "Pershing Square"), (1448.23, -1755.9, 14.52, "Commerce"), (1332.13, -1722.3, 14.19, "Commerce"),
    (1724.73, -1741.5, 14.1, "Little Mexico"), (1767.21, -1617.54, 15.04, "Little Mexico"), (1799.13, -1708.77, 14.1, "Little Mexico"),
    (1498.63, -1207.35, 24.68, "Downtown Los Santos"), (1732.73, -963.08, 41.44, "Mulholland Intersection"),
    (1746.75, -1359.77, 16.21, "Downtown Los Santos"), (1519.42, -1010.95, 24.61, "Mulholland Intersection"),
    (1687.23, -1239.12, 15.81, "Downtown Los Santos"), (1783.97, -2156.54, 14.31, "El Corona"),
    (1574.71, -2691.88, 13.6, "Los Santos International"), (1118.91, -2008.24, 75.02, "Verdant Bluffs"),
    (1850.01, -1876.84, 14.36, "El Corona"), (1889.24, -1982.51, 15.76, "El Corona"), (1950.62, -2034.4, 14.09, "El Corona"),
    (1936.88, -2134.91, 14.22, "El Corona"), (1808.34, -2092.27, 14.22, "El Corona"),
    (1624.62, -2296.24, 14.31, "Los Santos International"), (1071.14, -1863.79, 14.09, "Verona Beach"),
    (2065.44, -1897.23, 13.61, "Willowfield"), (2763.0, -2012.11, 14.13, "Playa del Seville"), (2379.32, -2166.22, 24.95, "Ocean Docks"),
    (2134.33, -2011.2, 10.52, "Willowfield"), (2392.36, -1914.57, 14.74, "Willowfield"), (2430.33, -1997.91, 14.74, "Willowfield"),
    (2587.32, -2063.52, 4.61, "Ocean Docks"), (2704.2, -1966.69, 13.76, "Playa del Seville"), (2489.24, -1959.07, 13.76, "Willowfield"),
    (2273.9, -2265.8, 14.56, "Ocean Docks"), (2173.59, -2165.19, 15.3, "Willowfield"), (2273.2, -2529.12, 8.52, "Ocean Docks"),
    (2704.23, -2144.3, 11.82, "Ocean Docks"), (2794.53, -1906.81, 14.67, "Playa del Seville"),
    (2812.94, -1942.07, 11.06, "Playa del Seville"), (2874.5, -1909.38, 8.39, "Playa del Seville"),
    (2046.41, -1635.84, 13.59, "Idlewood"), (2066.43, -1652.48, 14.28, "Idlewood"), (2102.2, -1648.76, 13.59, "Idlewood"),
    (2162.78, -1786.07, 14.19, "Idlewood"), (2034.4, -1801.67, 14.55, "Idlewood"), (1910.16, -1779.66, 18.75, "Idlewood"),
    (1837.2, -1814.19, 4.34, "Idlewood"), (1837.66, -1640.38, 13.76, "Idlewood"), (1959.4, -1577.76, 13.76, "Idlewood"),
    (2074.18, -1579.15, 14.03, "Idlewood"), (2182.23, -1467.9, 25.55, "Jefferson"), (2132.23, -1258.09, 24.05, "Jefferson"),
    (2233.95, -1367.62, 24.53, "Jefferson"), (2224.77, -1193.06, 25.84, "Jefferson"), (2119.2, -1196.62, 24.63, "Jefferson"),
    (1974.09, -1351.16, 24.56, "Glen Park"), (2093.76, -1413.45, 24.12, "Jefferson"), (1969.59, -1289.7, 24.56, "Glen Park"),
    (1966.95, -1174.73, 20.04, "Glen Park"), (1911.87, -1064.4, 25.19, "Glen Park"), (2281.46, -1118.96, 27.01, "Las Colinas"),
    (2239.78, -999.75, 59.76, "Las Colinas"), (2122.69, -1060.9, 25.39, "Las Colinas"), (2062.72, -996.46, 48.27, "Las Colinas"),
    (2076.73, -1071.13, 27.61, "Las Colinas"), (2399.41, -1552.03, 28.75, "East Los Santos"),
    (2353.54, -1508.21, 24.75, "East Los Santos"), (2394.1, -1468.37, 24.78, "East Los Santos"), (2841.37, -1312.96, 18.82, "East Beach"),
    (2820.34, -1190.98, 25.67, "East Beach"), (2766.09, -1197.14, 69.07, "East Beach"), (2756.01, -1388.12, 39.46, "East Beach"),
    (2821.23, -1465.09, 16.54, "East Beach"), (2767.78, -1621.19, 11.23, "East Beach"), (2767.76, -1819.95, 12.23, "East Beach"),
    (2667.89, -1469.13, 31.68, "East Beach"), (2612.93, -1390.77, 35.43, "Los Flores"), (2536.22, -1352.77, 31.09, "East Los Santos"),
    (2580.95, -1274.09, 46.59, "East Los Santos"), (2603.16, -1197.81, 60.99, "Los Flores"),
    (2542.95, -1363.24, 31.77, "East Los Santos"), (2462.27, -1541.41, 25.42, "East Los Santos"),
    (2522.46, -1478.74, 24.16, "East Los Santos"), (2346.52, -1350.78, 24.28, "East Los Santos"),
    (2322.45, -1254.41, 22.92, "East Los Santos"), (2273.02, -1687.43, 14.97, "Ganton"), (2422.91, -1682.3, 13.99, "Ganton"),
    (2576.82, -1143.27, 48.2, "East Los Santos"), (2621.51, -1092.2, 69.8, "Las Colinas"), (2797.92, -1097.7, 31.06, "Las Colinas"),
    (1295.18, -1465.22, 10.28, "Market"), (1271.48, -1662.32, 20.25, "Verona Beach"), (810.57, -1797.57, 13.62, "Marina"),
    (730.45, -1482.01, 2.25, "Marina"), (947.48, -1466.72, 17.24, "Market"), (944.27, -985.82, 39.3, "Vinewood"),
    (1072.91, -1012.8, 35.52, "Temple"), (1206.25, -1162.0, 23.88, "Market"), (1098.81, -1292.55, 17.14, "Market"),
    (482.62, -1761.59, 5.91, "Santa Maria Beach"), (399.01, -2066.88, 11.23, "Santa Maria Beach"), (466.98, -1283.02, 16.32, "Rodeo"),
    (583.46, -1502.11, 16.0, "Rodeo"),
)

# The places to photograph
SNAPSHOTS: Tuple[Tuple[float, float, float, str], ...] = (
    (-2511.28, -672.99, 195.75, "Missionary Hill"), (-2723.63, -314.72, 55.79, "Avispa Country Club"),
    (-1737.71, -579.55, 26.19, "Easter Bay Airport"), (-1486.08, 920.04, 41.37, "Garver Bridge"),
    (-1269.82, 963.63, 130.37, "Garver Bridge"), (-1650.01, 422.0, 21.17, "Easter Basin"), (-1851.72, -96.73, 24.37, "Doherty"),
    (-2732.0, -244.0, 19.0, "Avispa Country Club"), (-2802.75, 375.47, 36.59, "City Hall"), (-2773.04, 783.45, 67.66, "Palisades"),
    (-2680.07, 1590.8, 143.53, "Gant Bridge"), (-2476.75, 1543.44, 49.26, "San Fierro Bay"), (-1879.04, 1456.52, 9.34, "Esplanade North"),
    (-1561.55, 655.19, 56.52, "Downtown"), (-1325.15, 494.19, 26.83, "Easter Basin"), (-1941.41, 137.72, 37.83, "Cranberry Station"),
    (-2153.23, 462.25, 103.27, "King's"), (-2243.96, 577.76, 49.0, "King's"), (-2051.0, 456.0, 167.0, "King's"),
    (-1951.0, 659.0, 81.0, "Downtown"), (-2064.0, 926.0, 63.0, "Calton Heights"), (-2357.33, 1017.01, 59.76, "Juniper Hollow"),
    (-2072.0, 1066.0, 74.0, "Calton Heights"), (-1744.0, 972.46, 156.89, "Financial"), (-1941.0, 883.0, 68.0, "Downtown"),
    (-1839.51, 1086.88, 101.29, "Financial"), (-1704.8, 1338.0, 14.0, "Esplanade North"), (-2346.62, 536.85, 86.02, "Queens"),
    (-2443.0, 755.0, 49.0, "Juniper Hill"), (-2765.0, 375.0, 15.0, "City Hall"), (-2880.31, -935.83, 40.82, "San Fierro"),
    (-2083.0, -808.0, 69.0, "Foster Valley"), (-1954.0, -760.0, 53.0, "Foster Valley"), (-964.53, -331.59, 47.16, "Red County"),
    (-1689.0, 51.0, 38.0, "Easter Basin"), (-2080.0, 256.05, 107.0, "Doherty"), (-2413.0, 331.0, 37.0, "Queens"),
    (-2244.42, 731.32, 61.88, "Chinatown"), (-2462.0, 369.0, 59.0, "Queens"), (-1124.44, -153.15, 18.5, "Red County"),
    (-1275.78, 53.68, 89.07, "Easter Bay Airport"), (-2430.0, 38.0, 51.0, "Hashbury"), (-2591.0, 162.0, 15.0, "Queens"),
    (-2591.0, -16.0, 17.0, "Hashbury"), (-2648.0, -5.0, 31.0, "Ocean Flats"), (-2593.0, 56.0, 16.0, "Queens"),
    (-1619.31, 1341.39, 11.3, "Esplanade North"), (-2307.0, 207.0, 42.0, "Garcia"), (-2343.0, -79.0, 38.0, "Garcia"),
    (-1906.66, 518.58, 61.71, "Downtown"),
)

# The horseshoes
HORSESHOES: Tuple[Tuple[float, float, float, str], ...] = (
    (1224.0, 2617.0, 11.0, "Prickle Pine"), (2323.0, 1284.0, 97.0, "The Camel's Toe"), (2035.0, 2305.0, 18.0, "The Emerald Isle"),
    (2491.0, 2263.0, 15.0, "Roca Escalante"), (1433.0, 2796.0, 20.0, "Yellow Bell Golf Course"), (2071.0, 712.0, 11.0, "Rockshore West"),
    (2239.0, 1839.0, 18.0, "The Clown's Pocket"), (2583.0, 2387.0, 16.0, "Roca Escalante"), (2864.0, 857.0, 13.0, "Rockshore East"),
    (2612.0, 2200.0, -1.0, "Old Venturas Strip"), (2274.0, 1507.0, 24.0, "Royal Casino"), (2184.0, 2529.0, 11.0, "Julius Thruway North"),
    (1863.0, 2314.0, 15.0, "Redsands East"), (2054.0, 2434.0, 166.0, "The Emerald Isle"), (1603.0, 1435.0, 11.0, "Las Venturas Airport"),
    (1362.92, 1015.24, 11.0, "Blackfield Intersection"), (2058.7, 2159.1, 16.0, "Redsands East"),
    (2003.0, 1672.0, 12.0, "Pirates in Men's Pants"), (2238.0, 1135.0, 49.0, "Come-A-Lot"),
    (1934.06, 988.79, 22.0, "The Four Dragons Casino"), (1768.0, 2847.0, 9.0, "Prickle Pine"),
    (1084.0, 1076.0, 11.0, "Greenglass College"), (2879.0, 2522.0, 11.0, "Creek"), (2371.0, 2009.0, 15.0, "Starfish Casino"),
    (1521.0, 1690.0, 10.6, "Las Venturas Airport"), (2417.0, 1281.0, 21.0, "The Camel's Toe"),
    (1376.0, 2304.0, 15.0, "Pilson Intersection"), (1393.0, 1832.0, 12.34, "Las Venturas Airport"), (984.0, 2563.0, 12.0, "Las Venturas"),
    (1767.0, 601.0, 13.0, "Randolph Industrial Estate"), (2108.0, 1003.0, 46.0, "Come-A-Lot"),
    (2705.98, 1862.52, 24.41, "Julius Thruway East"), (2493.0, 922.0, 16.0, "Las Venturas"), (1881.0, 2846.0, 11.0, "Prickle Pine"),
    (2020.0, 2352.0, 11.0, "The Emerald Isle"), (1680.3, 2226.86, 16.11, "Redsands West"), (1462.0, 936.0, 10.0, "LVA Freight Depot"),
    (2125.5, 789.23, 11.45, "Rockshore West"), (2588.0, 1902.0, 15.0, "Starfish Casino"), (919.0, 2070.0, 11.0, "Whitewood Estates"),
    (2173.0, 2465.0, 11.0, "The Emerald Isle"), (2031.25, 2207.33, 11.0, "The Emerald Isle"), (2509.0, 1144.0, 19.0, "Come-A-Lot"),
    (2215.0, 1968.0, 11.0, "Starfish Casino"), (2626.0, 2841.0, 11.0, "K.A.C.C. Military Fuels"),
    (2440.08, 2161.07, 20.0, "Old Venturas Strip"), (1582.0, 2401.0, 19.0, "Redsands West"), (2077.0, 1912.0, 14.0, "The Visage"),
    (970.0, 1787.0, 11.0, "Whitewood Estates"), (1526.22, 751.0, 29.04, "Blackfield Chapel"),
)

# The oysters
OYSTERS: Tuple[Tuple[float, float, float, str], ...] = (
    (979.0, -2210.0, -3.0, "Verdant Bluffs"), (2750.0, -2584.0, -5.0, "Ocean Docks"), (1279.0, -806.0, 85.0, "Mulholland"),
    (2945.13, -2051.93, -3.0, "Playa del Seville"), (67.0, -1018.0, -5.0, "Los Santos"), (2327.0, -2662.0, -5.0, "Los Santos"),
    (2621.0, -2506.0, -5.0, "Ocean Docks"), (1249.0, -2687.0, -1.0, "Los Santos"), (725.0, -1849.0, -5.0, "Verona Beach"),
    (723.0, -1586.0, -3.0, "Marina"), (155.0, -1975.0, -8.0, "Santa Maria Beach"), (1968.0, -1203.0, 17.0, "Glen Park"),
    (-2657.0, 1564.0, -6.0, "Gant Bridge"), (-1252.0, 501.0, -8.0, "Easter Basin"), (-1625.0, 4.0, -10.0, "Easter Basin"),
    (-1484.0, 1489.0, -10.0, "San Fierro"), (-2505.41, 1543.72, -22.56, "San Fierro Bay"), (-2727.0, -469.0, -5.0, "Missionary Hill"),
    (-1266.0, 966.0, -10.0, "Garver Bridge"), (-1013.0, 478.0, -7.0, "Easter Bay Airport"), (-1364.0, 390.0, -5.0, "Easter Basin"),
    (2578.0, 2382.0, 16.0, "Roca Escalante"), (2090.0, 1898.0, 8.0, "The Visage"), (2130.0, 1152.0, 7.0, "Come-A-Lot"),
    (2013.0, 1670.0, 7.0, "Pirates in Men's Pants"), (2531.0, 1569.0, 9.0, "Pilgrim"), (2998.0, 2998.0, -10.0, "Las Venturas"),
    (-832.0, 925.0, -2.0, "Tierra Robada"), (486.0, -253.0, -4.0, "Red County"), (-90.0, -910.0, -5.0, "Flint County"),
    (26.43, -1320.94, -10.04, "Flint County"), (-207.0, -1682.0, -8.0, "Flint County"), (-1672.0, -1641.0, -2.0, "Whetstone"),
    (-1175.0, -2639.0, -2.5, "Flint County"), (-1097.0, -2858.0, -8.0, "Flint County"), (-2889.0, -1042.0, -9.0, "Mount Chiliad"),
    (-659.0, 874.0, -2.0, "Tierra Robada"), (-955.0, 2628.0, 35.0, "Tierra Robada"), (-1066.0, 2197.0, 32.0, "Tierra Robada"),
    (40.0, -531.0, -8.0, "Red County"), (-765.0, 247.0, -8.0, "The Panopticon"), (2098.0, -108.0, -2.0, "Fisher's Lagoon"),
    (2767.0, 470.0, -8.0, "Frederick Bridge"), (-783.0, 2116.0, 35.0, "The Sherman Dam"), (-821.0, 1374.0, -8.0, "Tierra Robada"),
    (-2110.5, 2329.72, -7.5, "Tierra Robada"), (-1538.0, 1708.0, -3.27, "Tierra Robada"), (-2685.0, 2153.0, -5.0, "Gant Bridge"),
    (796.0, 2939.0, -5.0, "Bone County"), (2179.0, 235.0, -5.0, "Red County"),
)

# Where the ramps of the unique stunt jumps begin, in the order in which the script adds them
STUNTS: Tuple[Tuple[float, float, str], ...] = (
    (1939.14, -1968.05, "El Corona"), (2209.27, -1843.69, "Idlewood"), (1177.22, -1696.76, "Verona Beach"),
    (2278.29, -1357.86, "Jefferson"), (2335.35, -2163.95, "Ocean Docks"), (2825.93, -1582.66, "East Beach"),
    (2460.18, -2567.91, "Ocean Docks"), (1832.45, -2386.8, "Los Santos International"), (1839.74, -2514.48, "Los Santos International"),
    (2634.4, -2107.98, "Ocean Docks"), (2352.3, -1259.07, "East Los Santos"), (1013.16, -1270.36, "Market"),
    (-973.36, -223.23, "Red County"), (-2637.07, 780.39, "Santa Flora"), (-2520.2, 1169.2, "Juniper Hollow"),
    (-1794.98, 1211.61, "Downtown"), (-2659.55, 1533.67, "Gant Bridge"), (-1690.66, 1110.39, "Downtown"), (-2145.46, -112.03, "Doherty"),
    (-267.77, 2662.04, "Las Payasadas"), (-249.69, 2590.81, "Las Payasadas"), (-871.5, 2308.79, "Arco del Oeste"),
    (2073.71, 2366.65, "The Emerald Isle"), (2170.95, 2402.61, "The Emerald Isle"), (2418.06, 1353.23, "The Camel's Toe"),
    (2407.31, 1364.38, "The Camel's Toe"), (2784.76, 2208.72, "Creek"), (1482.38, 2037.0, "Redsands West"),
    (1976.4, 2593.69, "Julius Thruway North"), (1636.26, 2399.71, "Redsands West"), (2119.23, 2385.21, "The Emerald Isle"),
    (-2082.53, -2498.93, "Angel Pine"), (2112.41, 97.9, "Red County"), (-2100.41, -1743.6, "Mount Chiliad"),
    (-2287.67, -2800.78, "Whetstone"), (110.89, 2428.05, "Verdant Meadows"), (-894.5, 2693.2, "Valle Ocultado"),
    (89.99, -243.2, "Blueberry"), (160.8, -160.25, "Blueberry"), (-72.3, 17.7, "Blueberry Acres"), (-39.8, 53.3, "Blueberry Acres"),
    (638.75, -520.07, "Dillimore"), (1749.72, 779.6, "Randolph Industrial Estate"), (110.24, -257.99, "Blueberry"),
    (2125.64, 95.25, "Red County"), (-344.65, -9.88, "The Panopticon"), (-2589.18, 1164.37, "Paradiso"),
    (-2292.04, 1097.71, "Juniper Hollow"), (-2408.29, 723.3, "Juniper Hill"), (-2116.36, 925.68, "Calton Heights"),
    (-1903.19, 223.35, "Doherty"), (-1687.32, -162.2, "Easter Bay Airport"), (-1729.92, -364.53, "Easter Bay Airport"),
    (-1972.1, -543.09, "Foster Valley"), (2770.21, -1177.48, "East Beach"), (2248.84, -2463.26, "Ocean Docks"),
    (2248.83, -2627.62, "Ocean Docks"), (2326.12, -1508.75, "East Los Santos"), (1623.57, -1110.96, "Mulholland Intersection"),
    (1679.65, -962.22, "Mulholland Intersection"), (1667.17, -992.86, "Mulholland Intersection"), (347.0, -1662.3, "Rodeo"),
    (743.15, -1132.82, "Vinewood"), (1395.56, -1460.57, "Commerce"), (1586.49, 312.89, "Montgomery Intersection"),
    (2058.1, -2677.52, "Los Santos International"), (586.01, -1773.77, "Santa Maria Beach"), (2172.08, 2430.51, "The Emerald Isle"),
    (2176.13, 2268.2, "The Emerald Isle"), (-2213.77, -311.08, "Doherty"),
)

# What lies in the streets: variable, model, ammunition, place, area
STREET_PICKUPS: Tuple[Tuple[int, int, int, float, float, float, str], ...] = (
    (3031, 344, 10, 2832.0, 2405.0, 18.0, "Creek"), (3032, 365, 500, 2819.0, 1663.0, 11.0, "Sobell Rail Yards"),
    (3033, 343, 10, 2725.0, 2727.0, 11.0, "K.A.C.C. Military Fuels"), (3034, 361, 2000, 2649.0, 2733.0, 11.0, "K.A.C.C. Military Fuels"),
    (3035, 366, 3000, 2148.0, 2721.0, 11.0, "Spinybed"), (3036, 349, 30, 1345.0, 2367.0, 11.0, "Pilson Intersection"),
    (3037, 355, 60, 1625.0, 1944.0, 11.0, "Redsands West"), (3038, 350, 25, 1569.0, 2150.0, 11.0, "Redsands West"),
    (3039, 359, 10, 2072.0, 2370.0, 61.0, "The Emerald Isle"), (3040, 358, 20, 2225.0, 2530.0, 17.0, "Julius Thruway North"),
    (3041, 358, 20, 2337.0, 1806.0, 72.0, "The Clown's Pocket"), (3042, 356, 70, 2575.0, 1562.0, 16.0, "Pilgrim"),
    (3043, 353, 70, 2243.0, 1132.0, 11.0, "Come-A-Lot"), (3044, 362, 200, 2676.0, 836.0, 22.0, "Rockshore East"),
    (3045, 372, 50, 1761.0, 591.0, 10.0, "Red County"), (3046, 342, 20, 2809.0, 864.0, 21.0, "Rockshore East"),
    (3047, 355, 60, 1923.0, 1011.0, 22.0, "The Four Dragons Casino"), (3048, 351, 50, 1407.0, 1098.0, 11.0, "LVA Freight Depot"),
    (3049, 343, 10, 1319.0, 1636.0, 10.6, "Las Venturas Airport"), (3050, 352, 60, 1446.35, 1900.03, 11.0, "Redsands West"),
    (3051, 347, 30, 1098.0, 1681.0, 7.0, "Blackfield"), (3052, 350, 25, 924.0, 2138.0, 11.0, "Whitewood Estates"),
    (3053, 360, 10, 1155.0, 2341.0, 17.0, "Pilson Intersection"), (3054, 359, 10, 1646.0, 1349.0, 11.0, "Las Venturas Airport"),
    (3055, 344, 10, 1781.0, 2072.0, 11.0, "Harry Gold Parkway"), (3056, 344, 10, 2478.0, 1182.0, 22.0, "Come-A-Lot"),
    (3057, 338, 0, 2854.0, 944.0, 11.0, "Linden Side"), (3058, 334, 0, 2241.0, 2425.0, 11.0, "Roca Escalante"),
    (3059, 333, 0, 1418.0, 2774.0, 15.0, "Yellow Bell Golf Course"), (3060, 337, 0, 1393.0, 2174.0, 10.0, "Redsands West"),
    (3061, 341, 0, 1061.0, 2074.0, 11.0, "Whitewood Estates"), (3062, 371, 0, 2057.0, 2434.0, 166.0, "The Emerald Isle"),
    (3063, 339, 0, 2000.0, 1526.0, 15.0, "Pirates in Men's Pants"), (3064, 337, 0, 1997.0, 1658.0, 12.0, "Pirates in Men's Pants"),
    (3065, 365, 500, 2510.0, -1723.0, 19.0, "Ganton"), (3066, 346, 35, 2538.0, -1630.0, 14.0, "Ganton"),
    (3067, 352, 60, 2551.33, -1740.0, 6.49, "Ganton"), (3068, 350, 25, 2428.0, -1214.0, 36.0, "East Los Santos"),
    (3069, 348, 30, 2766.0, -2182.0, 11.0, "Ocean Docks"), (3070, 342, 20, 2142.0, -1804.0, 16.0, "Idlewood"),
    (3071, 353, 70, 1764.0, -1930.0, 14.0, "El Corona"), (3072, 347, 30, 1214.0, -1816.0, 17.0, "Conference Center"),
    (3073, 359, 10, 1740.0, -1231.0, 92.0, "Downtown Los Santos"), (3074, 353, 70, 2266.0, -1028.0, 59.0, "Las Colinas"),
    (3075, 365, 500, 2463.0, -1061.0, 60.0, "Las Colinas"), (3076, 358, 20, 2047.0, -1406.0, 68.0, "Jefferson"),
    (3077, 343, 10, 2213.0, -2283.0, 15.0, "Ocean Docks"), (3078, 343, 10, 1463.0, -1013.0, 27.0, "Downtown Los Santos"),
    (3079, 355, 60, 1308.97, -874.4, 40.0, "Mulholland"), (3080, 357, 30, 1102.0, -661.0, 114.0, "Mulholland"),
    (3081, 372, 50, 899.8, -792.08, 102.0, "Mulholland"), (3082, 346, 35, 338.0, -1875.0, 4.0, "Santa Maria Beach"),
    (3083, 342, 20, 397.0, -1924.0, 8.0, "Santa Maria Beach"), (3084, 344, 10, 886.0, -966.0, 37.0, "Vinewood"),
    (3085, 372, 50, 1408.0, -2380.0, 14.0, "Los Santos International"), (3086, 356, 70, 1379.0, -2547.0, 14.0, "Los Santos"),
    (3099, 344, 10, 2426.0, -1416.0, 24.0, "East Los Santos"), (3087, 334, 0, 259.0, 80.0, 1004.0, "Los Santos Police Station"),
    (3088, 321, 0, 261.0, 71.0, 1003.0, "Los Santos Police Station"), (3089, 333, 0, 1457.0, -792.0, 90.0, "Mulholland"),
    (3090, 341, 0, 2371.0, -2543.0, 3.0, "Los Santos"), (3091, 335, 0, 1124.0, -1335.0, 13.0, "Market"),
    (3092, 344, 10, 2197.0, -2475.0, 14.0, "Los Santos International"), (3093, 371, 0, 1528.22, -1357.99, 330.04, "Downtown Los Santos"),
    (3094, 339, 0, 1862.0, -1862.0, 14.0, "El Corona"), (3095, 331, 0, 1339.0, -1765.0, 14.0, "Commerce"),
    (3096, 341, 0, 2192.24, -1988.75, 13.42, "Willowfield"), (3097, 337, 0, 2459.0, -1708.0, 13.6, "Ganton"),
    (3098, 342, 20, 2441.0, -1013.0, 54.0, "Las Colinas"), (3100, 353, 70, -2678.0, -128.0, 4.0, "Ocean Flats"),
    (3101, 348, 30, -2212.0, 109.0, 35.0, "Garcia"), (3102, 356, 70, -2903.0, 784.0, 35.0, "Palisades"),
    (3103, 372, 50, -2665.0, 1452.0, 7.0, "Battery Point"), (3104, 363, 15, -2754.0, -400.0, 7.0, "Avispa Country Club"),
    (3105, 346, 35, -2206.0, -23.0, 35.0, "Garcia"), (3106, 349, 30, -1841.11, -74.22, 14.76, "Doherty"),
    (3107, 361, 2000, -1579.0, 29.45, 17.0, "Easter Basin"), (3108, 357, 30, -2094.0, -488.0, 36.0, "Foster Valley"),
    (3109, 355, 60, -1968.0, -923.0, 32.0, "Foster Valley"), (3110, 367, 50, -1945.0, -1088.0, 31.0, "Foster Valley"),
    (3111, 366, 3000, -1700.0, 415.0, 7.0, "Easter Basin"), (3112, 343, 10, -1386.0, 509.0, 4.0, "Easter Basin"),
    (3113, 352, 60, -1679.0, 1410.0, 7.0, "Esplanade North"), (3114, 361, 2000, -2132.52, 189.25, 35.54, "Doherty"),
    (3115, 360, 10, -1126.69, -150.82, 14.61, "Red County"), (3116, 362, 200, -1496.0, 591.0, 42.0, "Esplanade East"),
    (3117, 363, 15, -2542.26, 922.24, 67.12, "Paradiso"), (3118, 372, 50, -2092.0, 1121.0, 54.0, "Calton Heights"),
    (3119, 358, 20, -1629.0, 1167.0, 24.0, "Downtown"), (3120, 341, 0, -2083.0, 298.0, 42.0, "King's"),
    (3121, 336, 0, -2306.0, 93.0, 35.0, "Garcia"), (3122, 337, 0, -2796.42, 123.69, 6.84, "Ocean Flats"),
    (3123, 338, 0, -2135.0, 197.0, 35.0, "Doherty"), (3124, 339, 0, -2208.0, 696.0, 50.0, "Chinatown"),
    (3125, 331, 0, -2206.0, 961.0, 80.0, "Calton Heights"), (3126, 334, 0, -2222.0, -302.0, 43.0, "Doherty"),
    (3127, 335, 0, -1871.0, 351.0, 26.0, "Downtown"), (3128, 333, 0, -2715.0, -314.0, 7.0, "Avispa Country Club"),
    (3129, 341, 0, -2359.0, -82.0, 35.0, "Garcia"), (3130, 348, 30, -1870.0, -1625.0, 22.0, "Whetstone"),
    (3131, 366, 3000, -1627.0, -2692.0, 49.0, "Whetstone"), (3132, 352, 60, -2038.0, -2562.0, 31.0, "Angel Pine"),
    (3133, 357, 30, -1035.0, -2258.0, 70.0, "Back o Beyond"), (3134, 350, 25, 2366.0, 23.0, 28.0, "Palomino Creek"),
    (3135, 344, 10, 2255.0, -74.0, 32.0, "Palomino Creek"), (3136, 353, 70, 1296.0, 392.0, 20.0, "Montgomery"),
    (3137, 372, 50, 262.0, 38.0, 2.0, "Blueberry"), (3138, 355, 60, -121.0, -232.0, 1.0, "Red County"),
    (3139, 337, 0, -532.0, -106.0, 63.0, "The Panopticon"), (3140, 356, 70, 113.0, 1811.0, 18.0, "Restricted Area"),
    (3141, 348, 30, 36.0, 1372.0, 9.0, "Lil' Probe Inn"), (3142, 349, 30, 24.0, 969.0, 20.0, "Fort Carson"),
    (3143, 344, 10, -170.0, 1025.0, 20.0, "Fort Carson"), (3144, 346, 35, -639.0, 1181.0, 13.0, "Tierra Robada"),
    (3145, 355, 60, -585.0, 2714.0, 72.0, "Tierra Robada"), (3146, 366, 3000, -742.0, 2752.0, 47.0, "Valle Ocultado"),
    (3147, 349, 30, -932.02, 2649.92, 42.0, "Valle Ocultado"), (3148, 360, 10, -1317.0, 2509.0, 87.0, "Aldea Malvada"),
    (3149, 353, 70, -1474.0, 2577.0, 56.0, "El Quebrados"), (3150, 348, 30, -2352.0, 2456.0, 6.0, "Bayside Marina"),
    (3151, 342, 20, -2520.0, 2293.0, 5.0, "Bayside"), (3152, 361, 2000, -1358.0, -2115.0, 30.0, "Shady Creeks"),
    (3153, 352, 60, 119.0, 2409.0, 17.0, "Verdant Meadows"), (3154, 337, 0, -1809.0, -1662.0, 24.0, "Whetstone"),
    (3155, 371, 0, -2350.0, -1586.0, 485.0, "Mount Chiliad"), (3156, 333, 0, -2227.0, -2401.0, 31.4, "Angel Pine"),
    (3157, 337, 0, 2240.0, -83.0, 27.0, "Palomino Creek"), (3158, 338, 0, 294.0, -188.0, 2.0, "Blueberry"),
    (3159, 341, 0, -761.0, -126.0, 66.0, "The Panopticon"), (3160, 339, 0, -1568.0, 2718.0, 56.0, "El Quebrados"),
    (3161, 322, 0, -2401.0, 2360.0, 5.0, "Bayside"), (3162, 371, 0, -2679.0, 1933.0, 217.0, "Gant Bridge"),
    (3163, 337, 0, 637.0, 832.0, -43.0, "Hunter Quarry"), (3164, 341, 0, 680.0, 826.0, -39.0, "Hunter Quarry"),
    (3165, 341, 0, 752.0, 260.0, 27.0, "Red County"), (3166, 331, 0, -246.0, 2725.0, 63.0, "Las Payasadas"),
    (3167, 335, 0, -23.0, 2322.0, 24.0, "El Castillo del Diablo"), (3168, 363, 15, 1284.89, 278.57, 19.55, "Montgomery"),
    (3170, 355, 60, 2129.4, -2280.71, 14.42, "Ocean Docks"), (3171, 371, 0, -1542.86, 698.48, 139.27, "Downtown"),
    (3172, 353, 130, 2198.11, -1170.22, 33.5, "Jefferson"), (3173, 371, 0, -225.68, 1394.26, 172.01, "Bone County"),
    (3174, 371, 0, -773.04, 2423.499, 157.09, "Arco del Oeste"), (3175, 358, 20, 935.74, -926.05, 57.76, "Mulholland"),
    (3176, 337, 0, 842.98, -17.38, 64.2, "Fern Ridge"), (3177, 346, 35, 255.05, 84.06, 1002.45, "Los Santos Police Station"),
    (3178, 349, 30, 217.8, 76.4, 1005.05, "Los Santos Police Station"), (3179, 334, 0, 223.83, 120.45, 1010.21, "San Fierro Police Station"),
    (3180, 346, 35, 263.25, 109.79, 1004.62, "San Fierro Police Station"), (3181, 349, 30, 228.32, 114.43, 999.02, "San Fierro Police Station"),
    (3182, 334, 0, 247.45, 192.31, 1008.17, "Las Venturas Police Station"), (3183, 346, 35, 242.61, 196.32, 1008.17, "Las Venturas Police Station"),
    (3184, 349, 30, 240.78, 196.11, 1008.17, "Las Venturas Police Station"), (3185, 334, 0, 188.98, 158.22, 1003.03, "Las Venturas Police Station"),
    (3186, 371, 0, -1753.42, 885.34, 295.52, "Financial"), (3187, 367, 50, -2539.92, -598.62, 132.76, "Missionary Hill"),
    (3188, 367, 50, -2329.98, -165.36, 35.24, "Garcia"), (3189, 367, 50, -2721.24, -318.81, 7.52, "Avispa Country Club"),
    (3190, 367, 50, -2677.1, 234.99, 4.1, "Ocean Flats"), (3191, 367, 50, -2706.69, 375.87, 5.05, "City Hall"),
    (3192, 367, 50, -2550.11, 657.29, 14.73, "Santa Flora"), (3193, 367, 50, -2791.248, 771.55, 51.09, "Palisades"),
    (3194, 367, 50, -1770.81, 903.26, 25.39, "Financial"), (3195, 367, 50, -1713.01, 1368.24, 7.27, "Esplanade North"),
    (3196, 367, 50, -1851.32, 1302.29, 60.76, "Esplanade North"), (3197, 367, 50, -1635.03, 604.47, 40.64, "Downtown"),
    (3198, 367, 50, -1976.48, 670.5, 46.6, "Downtown"), (3199, 367, 50, -2038.41, 1111.41, 53.79, "Calton Heights"),
    (3200, 367, 50, -2048.8, 899.53, 53.89, "Calton Heights"), (3201, 367, 50, -2292.47, 722.54, 49.43, "Juniper Hill"),
    (3202, 367, 50, -1977.92, 113.85, 27.11, "Cranberry Station"), (3203, 367, 50, -1528.14, 160.02, 3.51, "Easter Basin"),
    (3204, 367, 50, -1771.26, -597.59, 16.63, "Easter Bay Airport"), (2512, 367, 50, 2495.81, -1700.64, 1017.84, "Ganton"),
    (3205, 326, 0, -2677.73, -192.35, 6.85, "Ocean Flats"), (3206, 341, 0, -2752.24, -272.29, 6.6, "Avispa Country Club"),
    (3207, 326, 0, -2617.47, -97.08, 4.0, "Ocean Flats"), (3208, 326, 0, -2777.19, -25.3, 6.87, "Ocean Flats"),
    (3209, 326, 0, -2774.11, 87.88, 6.8, "Ocean Flats"), (3210, 326, 0, -2770.62, 389.08, 4.28, "City Hall"),
    (3211, 339, 0, -2535.63, 51.7, 8.65, "Hashbury"), (3212, 326, 0, -2530.96, -34.1, 25.29, "Hashbury"),
    (3213, 326, 0, -1691.65, 946.77, 24.81, "Downtown"), (3214, 326, 0, -2664.52, 636.57, 14.247, "Santa Flora"),
    (3215, 361, 2000, -601.4, -1068.6, 23.67, "Flint County"), (3216, 326, 0, -377.22, -1048.05, 58.91, "Beacon Hill"),
    (3217, 326, 0, -45.59, -1148.53, 1.4, "Flint County"), (3218, 331, 0, 2428.499, -1679.27, 13.16, "Ganton"),
    (3219, 342, 20, 2820.01, -1426.52, 23.81, "East Beach"), (3220, 352, 60, 2790.34, -1427.49, 39.63, "East Beach"),
    (3221, 372, 50, 2574.06, -1134.2, 64.65, "Las Colinas"), (3222, 346, 35, 2423.89, -1117.45, 41.246, "Las Colinas"),
    (3223, 326, 0, 1296.16, -1081.89, 26.15, "Temple"), (3224, 326, 0, 1390.61, -800.43, 81.78, "Mulholland"),
    (3225, 336, 0, 1308.47, 2111.29, 10.72, "Redsands West"), (3226, 326, 0, 2183.12, 2396.83, 10.77, "The Emerald Isle"),
    (3227, 336, 0, 1081.13, 1603.7, 5.6, "Blackfield"), (3228, 335, 0, 777.87, 1948.12, 5.36, "Bone County"),
    (3230, 350, 25, 1706.35, 1242.02, 34.3, "Las Venturas Airport"), (3231, 362, 200, 2492.05, 2398.38, 4.53, "Roca Escalante"),
    (3232, 359, 10, 2055.36, 2435.36, 40.37, "The Emerald Isle"), (3233, 337, 0, 1888.27, 2877.26, 10.16, "Las Venturas"),
    (3234, 326, 0, 1420.94, 2519.88, 10.62, "Prickle Pine"), (3235, 326, 0, 1372.996, 2605.76, 10.88, "Prickle Pine"),
    (3236, 353, 70, 2293.69, 1982.29, 31.43, "Starfish Casino"), (3237, 339, 0, 2631.26, 1722.39, 11.03, "Pilgrim"),
    (3238, 326, 0, 2490.497, 1522.47, 10.58, "Pilgrim"), (3239, 326, 0, 455.46, -1485.9, 30.97, "Rodeo"),
    (3240, 362, 200, 244.98, 1859.19, 14.08, "Restricted Area"), (3243, 372, 50, 2529.72, -1678.56, 19.42, "Ganton"),
    (3244, 350, 15, 2254.38, -2261.69, 14.38, "Ocean Docks"), (3245, 358, 20, 2015.74, 1004.05, 39.1, "The Four Dragons Casino"),
    (3246, 339, 0, 2002.26, 981.39, 10.5, "The Four Dragons Casino"), (3256, 325, 0, 1928.68, -1774.21, 13.54, "Idlewood"),
    (3257, 325, 0, 1875.91, -1917.18, 15.03, "El Corona"), (3258, 325, 0, 2019.6, -1214.15, 21.47, "Glen Park"),
    (3259, 325, 0, 2209.77, -1001.69, 63.71, "Las Colinas"), (3260, 325, 0, 1000.34, -1858.58, 12.3, "Verona Beach"),
    (3262, 325, 0, 911.11, -1120.31, 24.03, "Vinewood"), (3263, 325, 0, 929.0, -750.0, 105.82, "Mulholland"),
    (3264, 325, 0, 1129.09, -2052.82, 69.0, "Verdant Bluffs"), (3265, 325, 0, -92.74, -1425.46, 12.75, "Flint Intersection"),
    (3266, 325, 0, -77.65, -1167.18, 2.16, "Flint County"), (3267, 325, 0, 34.0, -2649.0, 40.73, "Flint County"),
    (3268, 325, 0, -739.0, -1262.0, 68.12, "Flint County"), (3269, 325, 0, -2177.0, -2423.0, 30.63, "Angel Pine"),
    (3270, 325, 0, -615.0, -861.0, 105.72, "Flint County"), (3271, 325, 0, -2051.0, 948.0, 55.4, "Calton Heights"),
    (3272, 325, 0, -2658.0, -187.0, 4.18, "Ocean Flats"), (3273, 325, 0, -2649.0, 734.97, 27.96, "Santa Flora"),
    (3274, 325, 0, -1791.0, 481.0, 25.68, "Easter Basin"), (3275, 325, 0, -2797.0, 1182.0, 20.28, "Palisades"),
    (3276, 325, 0, -2589.62, -16.17, 3.97, "Hashbury"), (3277, 325, 0, -2865.0, 690.0, 23.43, "Palisades"),
    (3278, 325, 0, -2339.0, -453.0, 80.24, "Missionary Hill"), (3279, 325, 0, -1955.0, -748.0, 36.22, "Foster Valley"),
    (3280, 325, 0, -2420.03, 987.59, 45.3, "Juniper Hollow"), (3281, 325, 0, -326.56, 2215.37, 43.57, "Las Brujas"),
    (3282, 325, 0, -1319.0, 2705.0, 50.27, "Tierra Robada"), (3283, 325, 0, -2474.94, 2443.52, 16.03, "Bayside"),
    (3284, 325, 0, -1670.64, 2590.49, 81.37, "Tierra Robada"), (3285, 325, 0, -892.98, 1971.66, 60.61, "The Sherman Dam"),
    (3286, 325, 0, 1576.86, 2837.14, 10.83, "Prickle Pine"), (3287, 325, 0, 1492.72, 2773.76, 10.81, "Yellow Bell Golf Course"),
    (3288, 325, 0, 2642.03, 1125.74, 11.03, "Las Venturas"), (3289, 325, 0, 2025.24, 661.6, 10.93, "Rockshore West"),
    (3290, 325, 0, 2181.82, 1484.97, 11.36, "Royal Casino"), (3291, 325, 0, 2197.02, 2476.33, 11.0, "The Emerald Isle"),
    (3292, 325, 0, 2212.0, 2526.0, 10.81, "Julius Thruway North"), (3293, 325, 0, 2715.79, 1109.47, 6.7, "Julius Thruway East"),
    (3294, 325, 0, 2489.25, 918.28, 11.02, "Las Venturas"), (3295, 325, 0, 1472.08, 1890.09, 10.81, "Redsands West"),
    (3296, ARMOUR, 0, 2097.0, 2154.0, 14.0, "Redsands East"), (3297, ARMOUR, 0, 2435.0, 1663.0, 16.0, "Caligula's Palace"),
    (3298, ARMOUR, 0, 2500.0, 925.0, 11.0, "Las Venturas"), (3299, ARMOUR, 0, 2106.0, 1004.0, 11.0, "Come-A-Lot"),
    (3300, ARMOUR, 0, 1531.0, 925.0, 11.0, "LVA Freight Depot"), (3301, ARMOUR, 0, 1433.0, 1852.0, 10.8, "Las Venturas Airport"),
    (3302, ARMOUR, 0, 1000.0, 1068.0, 11.0, "Greenglass College"), (3303, ARMOUR, 0, 1269.0, 1352.0, 11.0, "Las Venturas Airport"),
    (3304, ARMOUR, 0, 2294.0, 547.0, 1.0, "Red County"), (3305, ARMOUR, 0, 2543.0, -1625.0, 12.0, "East Los Santos"),
    (3306, ARMOUR, 0, 2339.0, -1944.0, 13.0, "Willowfield"), (3307, ARMOUR, 0, 2767.0, -1192.0, 69.0, "East Beach"),
    (3308, ARMOUR, 0, 2112.0, -1990.0, 14.0, "Willowfield"), (3309, ARMOUR, 0, 2544.0, -1120.0, 62.0, "Las Colinas"),
    (3310, ARMOUR, 0, 1562.0, -1888.0, 14.0, "Verdant Bluffs"), (3311, ARMOUR, 0, 1086.0, -1806.0, 17.0, "Conference Center"),
    (3312, ARMOUR, 0, 253.0, 80.0, 1004.0, "Los Santos Police Station"), (3313, ARMOUR, 0, 1759.0, -2242.0, 1.0, "Los Santos International"),
    (3314, ARMOUR, 0, -2650.0, -198.0, 4.0, "Ocean Flats"), (3315, ARMOUR, 0, -2285.0, -24.0, 35.0, "Garcia"),
    (3316, ARMOUR, 0, -1863.0, 112.0, 15.0, "Doherty"), (3317, ARMOUR, 0, -1574.0, 1268.0, 1.27, "Esplanade East"),
    (3318, ARMOUR, 0, -2916.0, 992.0, 8.0, "Palisades"), (3319, ARMOUR, 0, -2513.0, 770.0, 35.0, "Juniper Hill"),
    (3320, ARMOUR, 0, -1394.0, -373.0, 6.0, "Easter Bay Airport"), (3321, ARMOUR, 0, -2303.0, -1606.0, 484.0, "Mount Chiliad"),
    (3322, ARMOUR, 0, -2092.0, -2330.0, 31.0, "Angel Pine"), (3323, ARMOUR, 0, -2260.0, 2568.0, 6.0, "Bayside Tunnel"),
    (3324, ARMOUR, 0, -902.0, 2689.0, 42.0, "Valle Ocultado"), (3325, ARMOUR, 0, -317.0, 2651.0, 67.0, "Las Payasadas"),
    (3326, ARMOUR, 0, 1325.0, 190.0, 19.0, "Montgomery"), (3327, ARMOUR, 0, 2487.0, 139.0, 27.0, "Palomino Creek"),
    (3328, ARMOUR, 0, 761.0, 380.0, 23.0, "Red County"), (3329, ARMOUR, 0, -51.0, -232.0, 7.0, "Red County"),
    (3330, ARMOUR, 0, 252.0, 2616.0, 17.0, "Verdant Meadows"), (3331, ARMOUR, 0, 212.0, 1807.0, 22.0, "Restricted Area"),
    (3332, ARMOUR, 0, 1291.76, -803.46, 1089.93, "Madd Dogg's Mansion"), (3333, ARMOUR, 0, 1715.12, -1673.51, 20.22, "Commerce"),
    (3334, ARMOUR, 0, 943.01, -939.83, 57.73, "Mulholland"), (3335, ARMOUR, 0, 275.17, 1859.7, 9.81, "Restricted Area"),
    (3337, ARMOUR, 0, 263.52, 83.14, 1001.04, "Los Santos Police Station"), (3338, ARMOUR, 0, 264.26, 117.07, 1008.81, "San Fierro Police Station"),
    (3339, ARMOUR, 0, 245.06, 195.94, 1008.17, "Las Venturas Police Station"), (3340, ARMOUR, 0, 215.85, 126.08, 1003.23, "San Fierro Police Station"),
    (3341, ARMOUR, 0, 2125.49, -2275.04, 20.52, "Ocean Docks"), (3343, ARMOUR, 0, 2230.45, -2286.0, 14.38, "Ocean Docks"),
    (3344, BRIBE, 0, 2743.0, 1316.0, 8.0, "Julius Thruway East"), (3345, BRIBE, 0, 2168.66, 2267.96, 15.34, "The Emerald Isle"),
    (3346, BRIBE, 0, 2408.0, 1389.0, 22.0, "Royal Casino"), (3347, BRIBE, 0, 2034.0, 842.0, 10.0, "Julius Thruway South"),
    (3348, BRIBE, 0, 2096.0, 1287.0, 10.8, "The Camel's Toe"), (3349, BRIBE, 0, 1987.0, 1543.0, 16.0, "Pirates in Men's Pants"),
    (3350, BRIBE, 0, 1854.0, 912.0, 10.8, "The Four Dragons Casino"), (3351, BRIBE, 0, 2540.38, 2527.85, 10.39, "Julius Thruway East"),
    (3352, BRIBE, 0, 1548.02, 1024.47, 10.39, "LVA Freight Depot"), (3353, BRIBE, 0, 1592.91, 2053.83, 10.26, "Redsands West"),
    (3354, BRIBE, 0, 1971.29, 2330.26, 10.41, "Redsands East"), (3355, BRIBE, 0, 1700.74, 1792.7, 10.41, "Las Venturas Airport"),
    (3356, BRIBE, 0, 2581.0, -1491.0, 24.0, "East Los Santos"), (3357, BRIBE, 0, 2296.0, -1696.0, 14.0, "Ganton"),
    (3358, BRIBE, 0, 2273.0, -1099.0, 38.0, "Las Colinas"), (3359, BRIBE, 0, 2716.0, -1048.0, 66.0, "Las Colinas"),
    (3360, BRIBE, 0, 2614.0, -2496.0, 33.0, "Ocean Docks"), (3361, BRIBE, 0, 1183.85, -1250.68, 14.7, "Market"),
    (3362, BRIBE, 0, 1970.0, -1158.0, 21.0, "Glen Park"), (3363, BRIBE, 0, 734.0, -1137.0, 18.0, "Vinewood"),
    (3364, BRIBE, 0, 2553.76, -2464.31, 13.62, "Ocean Docks"), (3365, BRIBE, 0, 1204.06, -1613.89, 13.28, "Verona Beach"),
    (3366, BRIBE, 0, 611.21, -1459.63, 14.01, "Rodeo"), (3367, BRIBE, 0, 1116.67, -719.91, 100.17, "Mulholland"),
    (3368, BRIBE, 0, -1903.1, -466.44, 25.18, "Foster Valley"), (3369, BRIBE, 0, -2657.0, -144.0, 4.0, "Ocean Flats"),
    (3370, BRIBE, 0, -2454.0, -166.0, 35.0, "Hashbury"), (3371, BRIBE, 0, -2009.0, 1227.0, 32.0, "Calton Heights"),
    (3372, BRIBE, 0, -2120.0, 96.39, 39.0, "Doherty"), (3373, BRIBE, 0, -2411.0, -334.0, 37.0, "Avispa Country Club"),
    (3374, BRIBE, 0, -1690.0, 450.0, 13.0, "Easter Basin"), (3375, BRIBE, 0, -1991.26, -1144.13, 29.69, "Foster Valley"),
    (3376, BRIBE, 0, -2636.13, -492.83, 70.09, "Missionary Hill"), (3377, BRIBE, 0, -2022.68, 345.98, 35.17, "King's"),
    (3378, BRIBE, 0, -2683.2, 784.13, 49.98, "Santa Flora"), (3379, BRIBE, 0, -1820.67, -154.12, 9.4, "Doherty"),
    (3380, BRIBE, 0, -736.0, 66.0, 24.0, "The Panopticon"), (3381, BRIBE, 0, 262.33, -149.12, 1.58, "Blueberry"),
    (3382, BRIBE, 0, 1643.0, 264.0, 20.0, "Montgomery Intersection"), (3383, BRIBE, 0, 601.98, 2150.38, 39.41, "Bone County"),
    (3384, BRIBE, 0, -1407.0, -2039.0, 1.0, "Shady Creeks"), (3385, BRIBE, 0, -2156.0, -2371.0, 31.0, "Angel Pine"),
    (3386, BRIBE, 0, -419.25, 1362.36, 12.21, "Bone County"), (3388, BRIBE, 0, 629.04, 2842.83, 25.21, "Bone County"),
    (3389, BRIBE, 0, 690.49, -209.59, 25.6, "Red County"), (3390, BRIBE, 0, 88.82, -125.1, 0.85, "Blueberry Acres"),
    (3391, BRIBE, 0, 215.69, 1089.1, 16.4, "Bone County"), (3392, BRIBE, 0, -2305.24, 2310.11, 4.98, "Bayside Marina"),
    (3393, BRIBE, 0, -213.61, 2717.44, 62.68, "Las Payasadas"),
)

# When Ammu-Nation's stock grows: (number of things on sale, the slot after which it is so). The first six are always there.
IN_STOCK: Dict[int, int] = {7: 26, 8: 30, 9: 34, 10: 44, 11: 46, 12: 64, 13: 53, 14: 63, 15: 82, 16: 86}
# What the shops sell: place in the game's price list, shop, name, price. Ammu-Nation's goods stand in the order of its stock.
GOODS: Tuple[Tuple[int, str, str, int], ...] = (
    (524, AMMU, "9mm", 200), (532, AMMU, "Tec9", 300), (531, AMMU, "Micro SMG", 500), (528, AMMU, "Shotgun", 600),
    (527, AMMU, "Grenades", 300), (543, AMMU, "Body Armor", 200), (533, AMMU, "SMG", 2000), (530, AMMU, "Sawnoff Shotgun", 800),
    (525, AMMU, "Silenced 9mm", 600), (541, AMMU, "Remote Explosives", 2000), (536, AMMU, "Rifle", 1000),
    (537, AMMU, "Sniper rifle", 5000), (534, AMMU, "AK47", 3500), (535, AMMU, "M4", 4500), (526, AMMU, "Desert Eagle", 1200),
    (529, AMMU, "Combat Shotgun", 1000), (513, CLUCKIN, "Cluckin' Little Meal", 2), (514, CLUCKIN, "Cluckin' Big Meal", 5),
    (515, CLUCKIN, "Cluckin' Huge Meal", 10), (516, CLUCKIN, "Salad Meal", 10), (517, PIZZA, "Buster", 2),
    (518, PIZZA, "Double D-Luxe", 5), (519, PIZZA, "Full Rack", 10), (520, PIZZA, "Salad Meal", 10), (509, BURGER, "Moo Kids Meal", 2),
    (510, BURGER, "Beef Tower", 5), (511, BURGER, "Meat Stack", 10), (512, BURGER, "Salad Meal", 5), (172, BINCO, "Black Tank", 10),
    (210, BINCO, "Green Hoody", 45), (175, BINCO, "White T-Shirt", 15), (176, BINCO, "L.S. T-Shirt", 10),
    (177, BINCO, "Sharps T-Shirt", 20), (215, BINCO, "Green Shirt", 40), (179, BINCO, "Checkered Shirt", 20),
    (180, BINCO, "Combat Jacket", 30), (181, BINCO, "Eris T-Shirt", 35), (182, BINCO, "Eris T-Shirt2", 35), (183, BINCO, "Track Top", 70),
    (246, BINCO, "Black Boxers", 10), (247, BINCO, "Heart Boxers", 12), (239, BINCO, "Woodland Camo", 55), (240, BINCO, "Urban Camo", 55),
    (241, BINCO, "Gray Pants", 55), (242, BINCO, "Olive Pants", 55), (243, BINCO, "Sweat Pants", 60), (244, BINCO, "Track Pants", 70),
    (248, BINCO, "Beige Pants", 35), (264, BINCO, "Green Jeans", 60), (252, BINCO, "Grn Track Pants", 40), (290, BINCO, "Sandals", 15),
    (291, BINCO, "Sandal & Socks", 20), (292, BINCO, "Flip-Flops", 15), (284, BINCO, "Cowboy Boots", 100),
    (285, BINCO, "Hi-Top Kicks", 50), (286, BINCO, "Hi-Top Sneaks", 100), (287, BINCO, "Green Low-Tops", 50),
    (288, BINCO, "Blue Low-Tops", 50), (345, BINCO, "Joke Glasses", 10), (346, BINCO, "Joke Mask", 20), (347, BINCO, "Eyepatch", 5),
    (350, BINCO, "Red Rag", 50), (351, BINCO, "Blue Rag", 50), (352, BINCO, "Green Rag", 50), (353, BINCO, "Black Rag", 50),
    (333, BINCO, "Pink Watch", 15), (334, BINCO, "Yellow Watch", 15), (321, BINCO, "Dogtags", 10), (322, BINCO, "Africa Pendant", 12),
    (362, BINCO, "Red Rag Back", 25), (363, BINCO, "Blue Rag Back", 25), (364, BINCO, "Green Rag Back", 25),
    (365, BINCO, "Black Rag Back", 25), (366, BINCO, "Red Rag Front", 25), (367, BINCO, "Blue Rag Front", 25),
    (368, BINCO, "Black Rag Front", 25), (369, BINCO, "Green Rag Front", 25), (370, BINCO, "Watch Cap", 15),
    (371, BINCO, "Trucker Hat", 5), (372, BINCO, "Cowboy Hat", 10), (373, BINCO, "Leopard Cowboy", 10),
    (184, PROLAPS, "Rimmers Jacket", 150), (185, PROLAPS, "R-Star Jacket", 200), (186, PROLAPS, "Dribblers Vest", 30),
    (187, PROLAPS, "Saint's Shirt", 30), (188, PROLAPS, "69ers T-Shirt", 50), (190, PROLAPS, "ProLaps T-Shirt", 50),
    (191, PROLAPS, "ProLaps Black T", 50), (189, PROLAPS, "Bandits Top", 70), (192, PROLAPS, "Track Top", 85),
    (195, PROLAPS, "Leisure Top", 30), (193, PROLAPS, "Slappers Top", 150), (194, PROLAPS, "Baseball T", 80),
    (249, PROLAPS, "Track Pants", 100), (250, PROLAPS, "Blk Track Pants", 120), (251, PROLAPS, "Blu Track Pants", 140),
    (253, PROLAPS, "Ball Shorts", 60), (254, PROLAPS, "Boxing Shorts", 60), (255, PROLAPS, "Dribbler Shorts", 60),
    (256, PROLAPS, "Leisure Pants", 50), (293, PROLAPS, "Mid-Top Sneaker", 115), (294, PROLAPS, "Black Hi-Tops", 70),
    (295, PROLAPS, "Blue Hi-Tops", 65), (296, PROLAPS, "Green Hi-Tops", 60), (297, PROLAPS, "Red Sneakers", 80),
    (298, PROLAPS, "Blue Sneakers", 75), (299, PROLAPS, "White Sneakers", 70), (300, PROLAPS, "White Mid-Tops", 70),
    (301, PROLAPS, "Black Mid-Tops", 70), (302, PROLAPS, "Boxing Shoes", 70), (323, PROLAPS, "Stop Watch", 20),
    (324, PROLAPS, "Saints Chain", 25), (335, PROLAPS, "Pro-Laps White", 440), (336, PROLAPS, "Pro-Laps Black", 700),
    (354, PROLAPS, "Aviators", 150), (355, PROLAPS, "Sun Glasses", 150), (378, PROLAPS, "Green Cap", 40),
    (379, PROLAPS, "Grn Cap (Back)", 40), (380, PROLAPS, "Grn Cap (Side)", 40), (381, PROLAPS, "Grn Cap (Tilt)", 40),
    (382, PROLAPS, "Grn Cap (Up)", 40), (376, PROLAPS, "Boxing Helmet", 80), (377, PROLAPS, "Hockey Mask", 40),
    (374, PROLAPS, "Fullface Helmet", 150), (375, PROLAPS, "MotoX Helmet", 100), (383, PROLAPS, "Helmut", 100),
    (196, SUBURBAN, "White Heat T", 35), (197, SUBURBAN, "Bobo Ape T", 115), (198, SUBURBAN, "Red Bobo T", 80),
    (199, SUBURBAN, "Base 5 T", 80), (200, SUBURBAN, "Suburban T", 60), (201, SUBURBAN, "Mercury Hood", 70),
    (202, SUBURBAN, "Base 5 Hood", 105), (203, SUBURBAN, "Rockstar Hood", 120), (204, SUBURBAN, "Vest & T-Shirt", 30),
    (205, SUBURBAN, "Grn Windbreaker", 30), (206, SUBURBAN, "Blk Windbreaker", 30), (207, SUBURBAN, "Rockstar Sweat", 60),
    (257, SUBURBAN, "Gray Shorts", 30), (258, SUBURBAN, "Olive Shorts", 30), (259, SUBURBAN, "Gray Chonglers", 50),
    (260, SUBURBAN, "Green Chonglers", 50), (261, SUBURBAN, "Red Chonglers", 50), (262, SUBURBAN, "Blue Chonglers", 50),
    (263, SUBURBAN, "Green Shorts", 30), (265, SUBURBAN, "Red Jeans", 60), (303, SUBURBAN, "Black Hi-Tops", 55),
    (304, SUBURBAN, "Red Hi-Tops", 55), (305, SUBURBAN, "Orange Hi-Tops", 50), (306, SUBURBAN, "White Low-Tops", 70),
    (307, SUBURBAN, "Gray Low-Tops", 65), (308, SUBURBAN, "Black Low-Tops", 65), (309, SUBURBAN, "White Hi-Tops", 80),
    (310, SUBURBAN, "Strap Sneakers", 80), (357, SUBURBAN, "Red Tint", 200), (358, SUBURBAN, "Blue Tint", 220),
    (326, SUBURBAN, "Silver Cuban", 200), (330, SUBURBAN, "L.S. Chain", 50), (337, SUBURBAN, "Face Watch", 70),
    (338, SUBURBAN, "Face Black", 120), (384, SUBURBAN, "Red Cap", 40), (385, SUBURBAN, "Red Cap (Back)", 40),
    (386, SUBURBAN, "Red Cap (Side)", 40), (387, SUBURBAN, "Red Cap (Tilt)", 40), (388, SUBURBAN, "Red Cap (Up)", 40),
    (389, SUBURBAN, "Blue Cap", 40), (390, SUBURBAN, "Blue Cap (Back)", 40), (391, SUBURBAN, "Blue Cap (Side)", 40),
    (392, SUBURBAN, "Blue Cap (Tilt)", 40), (393, SUBURBAN, "Blue Cap (Up)", 40), (394, SUBURBAN, "Black Skully", 60),
    (395, SUBURBAN, "Green Skully", 60), (208, ZIP, "Blue Hoody", 65), (209, ZIP, "Black Hoody", 65), (174, ZIP, "Striped T-Shirt", 10),
    (211, ZIP, "Brown Shirt", 40), (212, ZIP, "Sky Blue Shirt", 40), (213, ZIP, "Yellow Shirt", 40), (214, ZIP, "Gray Shirt", 40),
    (178, ZIP, "Plaid Shirt", 20), (216, ZIP, "Cream Logo T", 35), (217, ZIP, "Gray Logo T", 35), (218, ZIP, "Jean Jacket", 90),
    (219, ZIP, "Bowling shirt", 70), (266, ZIP, "Beige Khakis", 150), (267, ZIP, "Olive Khakis", 150), (270, ZIP, "Black Khakis", 150),
    (271, ZIP, "Blue Khakis", 150), (268, ZIP, "Beige Shorts", 80), (269, ZIP, "Blue Shorts", 80), (311, ZIP, "Gray Boots", 125),
    (312, ZIP, "Red Boots", 135), (313, ZIP, "Brown Boots", 115), (314, ZIP, "Hiking Boots", 110), (325, ZIP, "Leaf Chain", 100),
    (327, ZIP, "Gold Cuban", 350), (339, ZIP, "Zip Blue", 100), (340, ZIP, "Zip Gold", 220), (348, ZIP, "Black Shades", 100),
    (349, ZIP, "Brown Shades", 150), (396, ZIP, "Black Sun Hat", 20), (397, ZIP, "Plaid Sun Hat", 20), (398, ZIP, "Cap", 40),
    (399, ZIP, "Cap (Back)", 40), (400, ZIP, "Cap (Side)", 40), (401, ZIP, "Cap Tilted", 40), (402, ZIP, "Cap Rim Up", 40),
    (220, VICTIM, "Hooded Jacket", 75), (225, VICTIM, "Gray Jacket", 1620), (226, VICTIM, "Black Jacket", 300),
    (227, VICTIM, "Biker Jacket", 320), (228, VICTIM, "Chore Coat", 320), (229, VICTIM, "Hawaiian Shirt", 200),
    (230, VICTIM, "Blue Hawaiian", 300), (231, VICTIM, "Sports Jacket", 450), (272, VICTIM, "Leather Pants", 875),
    (273, VICTIM, "Leather Chaps", 80), (274, VICTIM, "Gray Pants", 800), (275, VICTIM, "Black Pants", 800),
    (276, VICTIM, "Jean Shorts", 1000), (315, VICTIM, "Cowboy Boots", 500), (316, VICTIM, "Biker Boots", 145),
    (317, VICTIM, "Snake Skin", 1000), (328, VICTIM, "Silver Chain", 450), (329, VICTIM, "Gold Chain", 550),
    (341, VICTIM, "Gold Gnocchi", 1500), (342, VICTIM, "Silver Gnocchi", 3000), (359, VICTIM, "Black Shades", 500),
    (356, VICTIM, "Green Tint", 400), (403, VICTIM, "Red Beret", 900), (404, VICTIM, "Black Beret", 900), (405, VICTIM, "Black Cap", 40),
    (406, VICTIM, "Black Cap (Back)", 40), (407, VICTIM, "Black Cap (Side)", 40), (408, VICTIM, "Black Cap (Tilt)", 40),
    (409, VICTIM, "Black Cap (Up)", 40), (223, VICTIM, "Madd Tagg T", 30), (224, VICTIM, "Green Tagg T", 30),
    (222, VICTIM, "Loc-Down T", 200), (221, VICTIM, "Loc-Down Vest", 300), (235, DIDIER, "Tweed Jacket", 5500),
    (232, DIDIER, "Red Jacket", 4000), (233, DIDIER, "Blue Jacket", 3000), (234, DIDIER, "Yellow Jacket", 6000),
    (236, DIDIER, "Tuxedo", 7000), (237, DIDIER, "Green Jacket", 5500), (238, DIDIER, "Letterman Top", 1525),
    (277, DIDIER, "Red Pants", 2000), (278, DIDIER, "Blue Pants", 2500), (279, DIDIER, "Yellow Pants", 4000),
    (280, DIDIER, "Tweed Pants", 3000), (281, DIDIER, "Tuxedo Pants", 3000), (282, DIDIER, "Green Pants", 1500),
    (318, DIDIER, "Black Shoes", 2500), (319, DIDIER, "Brown Shoes", 1100), (320, DIDIER, "Spats", 350),
    (332, DIDIER, "Cross Chain", 5000), (331, DIDIER, "Dollar Chain", 2000), (360, DIDIER, "Black Shades", 600),
    (361, DIDIER, "Black Rim", 800), (343, DIDIER, "Gold Crowex", 8000), (344, DIDIER, "Silver Crowex", 5000),
    (410, DIDIER, "Dark Trilby", 300), (411, DIDIER, "Light Trilby", 300), (412, DIDIER, "Black Derby", 500),
    (413, DIDIER, "Red Derby", 600), (414, DIDIER, "Blue Derby", 600), (415, DIDIER, "Yellow Derby", 700),
    (417, DIDIER, "Green Derby", 550), (416, DIDIER, "Gray Boater", 800), (418, DIDIER, "Black Boater", 700),
    (458, BARBER, "Cesar & 'stash", 50), (459, BARBER, "Cesar & Goatee", 100), (457, BARBER, "Cesar & Beard", 80),
    (451, BARBER, "Afro", 150), (452, BARBER, "Afro & 'stash", 200), (460, BARBER, "Afro & Goatee", 300),
    (453, BARBER, "Afro & Beard", 250), (455, BARBER, "FlatTop", 500), (442, BARBER, "Jheri Curl", 350), (443, BARBER, "Cornrow", 500),
    (438, BARBER, "High Fade", 150), (429, BARBER, "Blonde Hair", 50), (433, BARBER, "Pink Hair", 200), (454, BARBER, "Blonde Afro", 300),
    (444, BARBER, "Blonde Cornrow", 550), (439, BARBER, "High Afro", 150), (440, BARBER, "Wedge", 150), (445, BARBER, "Detail Cut", 400),
    (446, BARBER, "Groove Cut", 500), (447, BARBER, "Mohawk", 200), (448, BARBER, "Blonde Mohawk", 250),
    (449, BARBER, "Pink Mohawk", 400), (430, BARBER, "Red Hair", 200), (431, BARBER, "Blue Hair", 200), (432, BARBER, "Green Hair", 200),
    (434, BARBER, "Bald Head", 10), (436, BARBER, "Bald & 'stash", 25), (437, BARBER, "Bald & Goatee", 35),
    (435, BARBER, "Bald & Beard", 50), (441, BARBER, "Slope", 200), (450, BARBER, "Mohawk & Beard", 250),
    (456, BARBER, "Elvis Hair", 1000), (462, TATTOO, "Grave", 45), (464, TATTOO, "Gun", 50), (471, TATTOO, "Africa", 90),
    (474, TATTOO, "Cross", 70), (476, TATTOO, "Grove St.", 150), (479, TATTOO, "Westside", 200), (480, TATTOO, "Los Santos", 150),
    (482, TATTOO, "Gun", 450), (484, TATTOO, "Gun", 50), (487, TATTOO, "Bullet", 90), (489, TATTOO, "Los Santos", 80),
    (490, TATTOO, "Los Santos", 45), (491, TATTOO, "Los Santos", 50), (492, TATTOO, "Los Santos", 100), (493, TATTOO, "Los Santos", 65),
    (496, TATTOO, "Grove", 70), (497, TATTOO, "Grove", 125), (498, TATTOO, "Grove", 100), (503, TATTOO, "Angel", 450),
    (505, TATTOO, "Dagger", 350), (461, TATTOO, "Weed", 50), (466, TATTOO, "Rose", 80), (468, TATTOO, "Aztec", 40),
    (470, TATTOO, "Clown", 60), (472, TATTOO, "Cross", 25), (473, TATTOO, "Cross", 40), (477, TATTOO, "San Andreas", 250),
    (478, TATTOO, "San Fierro", 350), (488, TATTOO, "Rasta", 125), (495, TATTOO, "Weed", 40), (501, TATTOO, "Jail", 30),
    (502, TATTOO, "God's Gift", 200), (504, TATTOO, "Mayan Bird", 550), (508, TATTOO, "Mayan Face", 525), (463, TATTOO, "Spider", 60),
    (465, TATTOO, "Cross", 70), (467, TATTOO, "Clown", 30), (469, TATTOO, "Web", 50), (475, TATTOO, "Mary", 100),
    (481, TATTOO, "Card", 200), (483, TATTOO, "Crown", 125), (486, TATTOO, "Homeboy", 100), (494, TATTOO, "O.G.", 90),
    (499, TATTOO, "Dice", 90), (500, TATTOO, "Dice", 50), (506, TATTOO, "Masks", 600), (507, TATTOO, "Cross", 500),
)
# What waits at home for who has found everything of a kind: name, model, ammunition, place, what for
TAG, PHOTO, SHOE = "Johnson House", "Doherty Garage", "Four Dragons Casino"
STASHES: Tuple[Tuple[str, str, int, int, Tuple[float, float, float]], ...] = (
    (TAG, "AK-47", 355, 120, (2499.390, -1707.463, 1014.249)), (TAG, "Tec-9", 372, 120, (2499.514, -1709.640, 1014.249)),
    (TAG, "Sawn-off Shotgun", 350, 60, (2493.491, -1708.237, 1014.932)), (TAG, "Molotov Cocktails", 344, 20, (2493.553, -1706.863, 1015.132)),
    (PHOTO, "Sniper Rifle", 358, 60, (-2035.773, 139.434, 28.336)), (PHOTO, "Micro SMG", 352, 120, (-2038.430, 139.628, 28.336)),
    (PHOTO, "Shotgun", 349, 120, (-2038.664, 137.469, 28.336)), (PHOTO, "Grenades", 342, 20, (-2035.474, 137.251, 28.336)),
    (SHOE, "M4", 356, 60, (2021.879, 1001.467, 10.320)), (SHOE, "SMG", 353, 120, (2025.286, 1001.496, 10.320)),
    (SHOE, "Combat Shotgun", 351, 120, (2021.327, 1013.349, 10.320)), (SHOE, "Satchel Charges", 363, 20, (2023.775, 1013.527, 10.520)),
)

WEAPON_MODELS: Dict[int, str] = {
    321: "Purple Toy", 322: "White Toy", 325: "Flowers", 326: "Cane", 331: "Brass Knuckles", 333: "Golf Club", 334: "Nightstick", 335: "Knife",
    336: "Baseball Bat", 337: "Shovel", 338: "Pool Cue", 339: "Katana", 341: "Chainsaw", 342: "Grenades", 343: "Tear Gas", 344: "Molotov Cocktails",
    346: "Pistol", 347: "Silenced Pistol", 348: "Desert Eagle", 349: "Shotgun", 350: "Sawn-off Shotgun", 351: "Combat Shotgun", 352: "Micro SMG",
    353: "SMG", 355: "AK-47", 356: "M4", 357: "Country Rifle", 358: "Sniper Rifle", 359: "Rocket Launcher", 360: "Heat-Seeking Launcher",
    361: "Flamethrower", 362: "Minigun", 363: "Satchel Charges", 364: "Detonator", 365: "Spray Can", 366: "Fire Extinguisher", 367: "Camera",
    368: "Night Vision Goggles", 369: "Thermal Goggles", 371: "Parachute", 372: "Tec-9"}
PICKUP_NAMES: Dict[int, str] = {**WEAPON_MODELS, ARMOUR: "Body Armor", BRIBE: "Police Bribe"}

# in the order of the game's own lists
IMPORTS: Tuple[Tuple[str, ...], ...] = (
    ("Buffalo", "Sentinel", "Infernus", "Camper", "Admiral", "Patriot", "Sanchez", "Stretch", "Feltzer", "Remington"),
    ("Cheetah", "Rancher", "Stallion", "Tanker", "Comet", "Slamvan", "Blista Compact", "Stafford", "Sabre", "FCR-900"),
    ("Banshee", "Super GT", "Journey", "Huntley", "BF Injection", "Blade", "Freeway", "Mesa", "ZR-350", "Euros"))

RACES: Tuple[Tuple[int, str, int], ...] = (
    (1, "Little Loop", 1), (2, "Backroad Wanderer", 1), (3, "City Circuit", 1), (4, "Vinewood", 1), (5, "Freeway", 1), (6, "Into the Country", 1),
    (9, "Dirtbike Danger", 3), (10, "Bandito County", 3), (11, "Go-Go Karting", 3), (12, "San Fierro Fastlane", 3), (13, "San Fierro Hills", 3),
    (14, "Country Endurance", 3), (15, "San Fierro to Las Venturas", 5), (16, "Dam Rider", 5), (17, "Desert Tricks", 5), (18, "Las Venturas Ringroad", 5),
    (19, "World War Ace", 4), (20, "Barnstorming", 4), (21, "Military Service", 4), (22, "Chopper Checkpoint", 4), (23, "Whirly Bird Waypoint", 4),
    (24, "Heli Hell", 4))
RACE_WON = 2300             # a flag for each race

DRIVING, PILOT, BOAT, BIKE = "Driving School", "Pilot School", "Boat School", "Bike School"
# school, region, lessons with the variable of the best score, points for bronze and gold
SCHOOLS: Tuple[Tuple[str, int, Tuple[Tuple[str, int], ...]], ...] = (
    (DRIVING, 3, (("The 360", 107), ("The 180", 105), ("Whip and Terminate", 98), ("Pop and Control", 96), ("Burn and Lap", 94), ("Cone Coil", 103),
                  ("The '90'", 91), ("Wheelie Weave", 101), ("Spin and Go", 92), ("P.I.T. Maneuver", 102), ("Alley Oop", 100), ("City Slicking", 97))),
    (PILOT, 4, (("Takeoff", 1942), ("Land Plane", 1943), ("Circle Airstrip", 1944), ("Circle Airstrip and Land", 1945), ("Helicopter Takeoff", 1946),
                ("Land Helicopter", 1947), ("Destroy Targets", 1948), ("Loop-the-Loop", 1949), ("Barrel Roll", 1950), ("Parachute Onto Target", 1951))),
    (BIKE, 5, (("The 360", 2164), ("The 180", 2165), ("The Wheelie", 2166), ("Jump & Stop", 2167), ("The Stoppie", 2168), ("Jump & Stoppie", 2169))))
BOAT_LESSONS = ("Basic Seamanship", "Plot a Course", "Fresh Slalom", "Flying Fish", "Land, Sea and Air")
BOAT_BRONZE, BOAT_GOLD = 1970, 1972      # flags, three for each lesson

GIRLFRIENDS: Tuple[Tuple[str, int, int], ...] = (("Denise", 359, 1), ("Michelle", 360, 3), ("Helena", 361, 2), ("Barbara", 362, 4), ("Katie", 363, 3))

# What a check looks at. Numbers below STAT are variables of the script.
STAT, TAGGED, JUMPED, BOUGHT = 0xC000, 0xD000, 0xD100, 0xE000

STORY, SIDE_MISSION, RACE, SCHOOL, SCHOOL_GOLD = "Mission", "Side Mission", "Race", "School", "School Gold Medal"
SIDE_JOB, PROPERTY, IMPORT = "Side Job", "Property", "Export Car"
TAG_CHECK, SNAPSHOT, HORSESHOE, OYSTER, COLLECTION = "Gang Tag", "Snapshot", "Horseshoe", "Oyster", "Collection Reward"
STUNT, STASH, STREET_WEAPON, STREET_ITEM = "Unique Stunt", "Stash Weapon", "Street Weapon", "Street Item"
GUN_SHOP, FOOD_SHOP, CLOTHES, GIRLFRIEND, TERRITORY = "Gun Shop", "Food Shop", "Clothes", "Girlfriend", "Territory"
CATEGORIES: Tuple[str, ...] = (
    STORY, SIDE_MISSION, RACE, SCHOOL, SCHOOL_GOLD, SIDE_JOB, PROPERTY, IMPORT, TAG_CHECK, SNAPSHOT, HORSESHOE, OYSTER, COLLECTION, STUNT, STASH,
    STREET_WEAPON, STREET_ITEM, GUN_SHOP, FOOD_SHOP, CLOTHES, GIRLFRIEND, TERRITORY)

Place = Tuple[float, float, float]


class Check(NamedTuple):
    code: int
    name: str
    category: str
    region: int                 # story.REGIONS; 0 = everywhere
    number: int                 # within its category: slot, mission, tag...
    variable: int = 0           # done when this variable of the game (see STAT) reaches `least`; 0 if it is something else
    least: int = 1
    places: Tuple[Place, ...] = ()      # where the pickup lies
    needs_item: str = ""        # an item without which it cannot be there
    own: str = ""               # like `variable`, but one of the patch's own counters (missions.State)
    after: int = 0              # the slot that has to be passed first
    story: int = 0              # another one, but only if side content opens with the story
    price: int = 0
    reward: int = 0             # what the original pays for it once
    collects: str = ""          # it takes `amount` of this collectible
    amount: int = 0


def contact_name(key: str) -> str:
    return story.CONTACT[key].name.split(" (")[0]


def story_check(number: int) -> str:
    """A marker by the person it belongs to and the mission the original has there: "Cesar 2: Wu Zi Mu"."""
    slot = story.SLOT[number]
    row = [s.number for s in story.contact_slots(slot.contact)]
    place = f" {row.index(number) + 1}" if len(row) > 1 else ""
    return f"{contact_name(slot.contact)}{place}: {slot.name}"


def stash_item(place: str, name: str) -> str:
    return f"{place} {name}"


# Side content that the original opens in the course of its story: (how the names of the checks begin, the slot after which it is
# there). What only waits there for another part of the state is not in this list: the whole map is open.
WITH_STORY: Tuple[Tuple[str, int], ...] = (
    (f"{BARBER}:", 12), (f"{TATTOO}:", 12), (f"{CLUCKIN}:", 12), (f"{PIZZA}:", 12), (f"{BURGER}:", 12),
    ("Ganton Gym", 15), ("Cobra Martial Arts", 15), ("Below the Belt Gym", 15),
    (f"{BINCO}:", 16), (f"{PROLAPS}:", 16), (f"{SUBURBAN}:", 16), (f"{AMMU}:", 21), ("Shooting Range", 21),
    ("Girlfriend: Denise", 22), ("Girlfriend: Helena", 38), ("Trucking", 43),
    (f"{ZIP}:", 47), *((f"Bought: {name}", 47) for name in ("Calton Heights", "Paradiso", "Hashbury", "Chinatown", "Doherty", "Queens")),
    ("Bought: Zero's RC Shop", 49), (f"{DRIVING}:", 50), (f"{BIKE}:", 50), (f"{BOAT}:", 50), ("Valet Parking", 51),
    ("Bought: Wang Cars", 63),              # and the driving school, which opens before
    ("Export List", 69), (f"{PILOT}:", 78), ("Bought: Verdant Meadows Airstrip", 78),
    ("Race: ", 78),                         # and the driving school
    # after the pilot school
    (f"{VICTIM}:", 78), *((f"Bought: {name}", 78) for name in (
        "Rockshore West", "Prickle Pine", "Whitewood Estates", "Redsands West", "Pirates in Men's Pants", "The Camel's Toe",
        "Old Venturas Strip", "The Clown's Pocket", "Creek")),
    ("Quarry", 85), (f"{DIDIER}:", 92))


class Collectible(NamedTuple):
    """What is counted, "3 of 50". Each one is an item, and only the received ones count: its place just sends a check."""
    item: str
    category: str       # the checks at the places
    count: int
    counter: int        # the number that the game counts them with, like `variable` of a check
    prize: int = 0      # what the original pays for all of them


COLLECTIBLES: Tuple[Collectible, ...] = (
    Collectible("Gang Tag", TAG_CHECK, len(TAGS), 801), Collectible("Snapshot", SNAPSHOT, len(SNAPSHOTS), STAT + 231, 100000),
    Collectible("Horseshoe", HORSESHOE, len(HORSESHOES), STAT + 241, 100000), Collectible("Oyster", OYSTER, len(OYSTERS), STAT + 243, 100000))


def opened_after(name: str) -> int:
    """The slot after which the original opens something; 0 for the start."""
    return next((slot for begins, slot in WITH_STORY if name.startswith(begins)), 0)


def _make() -> List[Check]:
    checks: List[Check] = []
    add = checks.append
    ls, country, sf, desert, lv = 1, 2, 3, 4, 5
    for s in story.SLOTS:
        x, y, _ = story.spot(s.number).where
        add(Check(100 + s.number, story_check(s.number), STORY, story.region_at(x, y), s.number, own=f"passed_{s.number}", reward=s.money))

    # schools
    for k, (school, region, lessons) in enumerate(SCHOOLS):
        for i, (name, variable) in enumerate(lessons, 1):
            add(Check(300 + 20 * k + i, f"{school}: {name}", SCHOOL, region, 20 * k + i, variable, 70))
            add(Check(1300 + 20 * k + i, f"{school}: {name} (Gold)", SCHOOL_GOLD, region, 20 * k + i, variable, 100))
    for i, name in enumerate(BOAT_LESSONS):
        add(Check(361 + i, f"{BOAT}: {name}", SCHOOL, desert, 61 + i, BOAT_BRONZE + 3 * i))
        add(Check(1361 + i, f"{BOAT}: {name} (Gold)", SCHOOL_GOLD, desert, 61 + i, BOAT_GOLD + 3 * i))

    for i, name, region in RACES:
        add(Check(400 + i, f"Race: {name}", RACE, region, i, RACE_WON + i))

    for i, (name, region, variable, least) in enumerate((
            ("Ganton Gym: Beat the Trainer", ls, 8152, 1), ("Cobra Martial Arts: Beat the Trainer", sf, 8153, 1),
            ("Below the Belt Gym: Beat the Trainer", lv, 8157, 1), ("Los Santos Forum: 8-Track", ls, 2325, 1),
            ("Los Santos Forum: Blood Bowl", ls, 1941, 1), ("Bandit Stadium: Dirt Track", lv, 2326, 1), ("Bandit Stadium: Kickstart", lv, 90, 1),
            ("BMX Challenge", ls, 2794, 1), ("NRG-500 Challenge", sf, 2795, 1), ("Beat the Cock: Triathlon", 0, 1806, 1),
            ("Chiliad Challenge 1: Scotch Bonnet Yellow Route", country, 1799, 2), ("Chiliad Challenge 2: Birdseye Winder", country, 1799, 3),
            ("Chiliad Challenge 3: Cobra Run", country, 1801, 1), ("Shooting Range: Pistol", 0, 8123, 3), ("Shooting Range: Micro SMG", 0, 8123, 6),
            ("Shooting Range: Shotgun", 0, 8123, 9), ("Shooting Range: AK-47", 0, 1861, 1)), 1):
        add(Check(430 + i, name, SIDE_MISSION, region, i, variable, least))

    n = 450
    for what, variable, steps, more in (
            ("Taxi Driver: {} fares", 180, (5, 10, 20, 30, 40, 50), 0), ("Paramedic: level {}", 8210, (2, 4, 6, 8, 10, 12), 1),
            ("Firefighter: level {}", 8212, (2, 4, 6, 8, 10, 12), 1), ("Vigilante: level {}", 8226, (2, 4, 6, 8, 10, 12), 1),
            ("Burglary: ${} stolen", 1790, (1000, 2500, 5000, 10000), 0), ("Pimping: level {}", STAT + 210, (2, 4, 6, 8, 10), 0),
            ("Trucking: job {}", 8158, tuple(range(1, 9)), 0)):
        for step in steps:
            n += 1
            add(Check(n, what.format(step), SIDE_JOB, 0, step, variable, step + more))
    for name, region, variable, least in (
            *((f"Quarry: job {i}", desert, 8170, i) for i in range(1, 7)), ("Quarry: job 7", desert, 1493, 1),
            *((f"Valet Parking: level {i}", sf, 1848, cars) for i, cars in enumerate((3, 7, 12, 18), 1)), ("Valet Parking: level 5", sf, 1900, 1),
            ("Freight Train: level 1", 0, 8239, 1), ("Freight Train: level 2", 0, 8238, 1),
            ("Courier: Los Santos", ls, 1992, 1), ("Courier: San Fierro", sf, 1994, 1), ("Courier: Las Venturas", lv, 1993, 1)):
        n += 1
        add(Check(n, name, SIDE_JOB, region, n - 450, variable, least))

    for p in story.PROPERTIES:
        add(Check(600 + p.index, f"Bought: {p.name}", PROPERTY, story.region_at(p.x, p.y), p.index, own=f"bought_{p.index}", price=p.price))
    for i, cars in enumerate(IMPORTS):
        for k, car in enumerate(cars):
            add(Check(640 + 10 * i + k, f"Export List {i + 1}: {car}", IMPORT, sf, 10 * (i + 1) + k, own=f"cars_{k}", least=i + 1))

    def named(what: str, first: int, category: str, table, make) -> None:
        for i, row in enumerate(table):
            add(Check(first + i, f"{what} {i + 1} ({row[-1]})", category, story.region_at(row[0], row[1]), i + 1, **make(i, row)))

    named("Stunt Jump", 700, STUNT, STUNTS, lambda i, row: dict(variable=JUMPED + i, reward=500))
    named("Gang Tag", 800, TAG_CHECK, TAGS, lambda i, row: dict(variable=TAGGED + i, least=229))
    named("Snapshot", 910, SNAPSHOT, SNAPSHOTS, lambda i, row: dict(places=(row[:3],), reward=100))
    named("Horseshoe", 1000, HORSESHOE, HORSESHOES, lambda i, row: dict(places=(row[:3],), reward=100))
    named("Oyster", 1100, OYSTER, OYSTERS, lambda i, row: dict(places=(row[:3],), reward=100))
    for first, thing in zip((1200, 1210, 1220, 1230), COLLECTIBLES):
        for i in range(1, thing.count // 10 + 1):
            add(Check(first + i, f"{10 * i} {thing.item}s", COLLECTION, 0, first + i, thing.counter, 10 * i,
                      reward=thing.prize * (10 * i == thing.count), collects=thing.item, amount=10 * i))
    for i in range(1, 8):
        add(Check(1240 + i, f"{10 * i} Stunt Jumps", COLLECTION, 0, 1240 + i, STAT + 145, 10 * i))
    for i, (place, name, model, _, spot) in enumerate(STASHES, 1):
        add(Check(1250 + i, f"{place}: {name}", STASH, story.region_at(*spot[:2]), i, places=(spot,), needs_item=stash_item(place, name)))
    for i, (name, variable, region) in enumerate(GIRLFRIENDS):
        for k, least in enumerate((50, 100)):
            add(Check(1270 + 2 * i + k, f"Girlfriend: {name} {least}%", GIRLFRIEND, region, 2 * i + k, variable, least))
    for i, least in enumerate((1, 2, 3, 5, 8, 12, 16, 20, 25, 30), 1):
        add(Check(1280 + i, f"{least} Territor{'y' if least == 1 else 'ies'} Taken Over", TERRITORY, ls, least, STAT + 234, least, after=21))

    together = Counter((shop, name) for _, shop, name, _ in GOODS)
    seen: Counter = Counter()
    for i, shop, name, price in GOODS:
        seen[shop, name] += 1
        label = f"{shop}: {name}" + (f" {seen[shop, name]}" if together[shop, name] > 1 else "")
        kind = GUN_SHOP if shop == AMMU else FOOD_SHOP if shop in (CLUCKIN, PIZZA, BURGER) else CLOTHES
        add(Check(1500 + i, label, kind, 0, i, BOUGHT + i, least=3, price=price,
                  after=IN_STOCK.get(1 + [row[0] for row in GOODS].index(i), 0) if kind == GUN_SHOP else 0))

    together = Counter((row[1], row[-1]) for row in STREET_PICKUPS)
    seen = Counter()
    for variable, model, _, x, y, z, area in STREET_PICKUPS:
        seen[model, area] += 1
        label = f"{PICKUP_NAMES[model]} ({area})" + (f" {seen[model, area]}" if together[model, area] > 1 else "")
        region = INSIDE.get(area) or story.region_at(x, y)
        add(Check(variable, label, STREET_WEAPON if model in WEAPON_MODELS else STREET_ITEM, region, variable, places=((x, y, z),)))
    return [c._replace(story=opened_after(c.name)) for c in checks]


# rooms are far above the map, and not above their doors
INSIDE = {"Los Santos Police Station": story.LOS_SANTOS, "San Fierro Police Station": story.SAN_FIERRO,
          "Las Venturas Police Station": story.LAS_VENTURAS, "Madd Dogg's Mansion": story.LOS_SANTOS}


CHECKS: Tuple[Check, ...] = tuple(_make())
CHECK_BY_NAME: Dict[str, Check] = {c.name: c for c in CHECKS}
BIT: Dict[str, int] = {c.name: i for i, c in enumerate(CHECKS)}
# the switches behind the items for the stashes, in the order of the grant variables
STASH_GRANTS: Tuple[str, ...] = tuple(stash_item(place, name) for place, name, *_ in STASHES)
# the patch's own counters behind some of the checks
OWN_COUNTERS: Tuple[str, ...] = tuple(dict.fromkeys(c.own for c in CHECKS if c.own and c.category == IMPORT))


def _check() -> None:
    if len({c.code for c in CHECKS}) != len(CHECKS) or len(CHECK_BY_NAME) != len(CHECKS):
        codes, names = Counter(c.code for c in CHECKS), Counter(c.name for c in CHECKS)
        raise ValueError(f"two checks share a code or a name: {[c for c in codes if codes[c] > 1]} {[c for c in names if names[c] > 1]}")
    for c in CHECKS:
        if bool(c.places) + bool(c.variable) + bool(c.own) != 1:
            raise ValueError(f"{c.name}: exactly one of a variable, a counter and a place")
        if c.after and c.after not in story.SLOT or c.category not in CATEGORIES:
            raise ValueError(f"{c.name} waits for something that does not exist")
        if c.story and c.story not in story.SLOT:
            raise ValueError(f"{c.name} opens with a slot that does not exist")
    unused = [begins for begins, _ in WITH_STORY if not any(c.name.startswith(begins) for c in CHECKS)]
    if unused:
        raise ValueError(f"no check is called {unused}")
    spots = sorted((tuple(int(v * 8) for v in p), c.name) for c in CHECKS for p in c.places)
    for (a, one), (b, other) in zip(spots, spots[1:]):
        if a == b:
            raise ValueError(f"two pickups in one place: {one} and {other}")


_check()

# The weapons that are items: (name, the game's number, ammunition, how often)
WEAPONS: Tuple[Tuple[str, int, int, int], ...] = (
    ("Brass Knuckles", 1, 1, 1), ("Baseball Bat", 5, 1, 1), ("Katana", 8, 1, 2), ("Chainsaw", 9, 1, 2), ("Flowers", 14, 1, 1),
    ("Pistol", 22, 120, 4), ("Silenced Pistol", 23, 120, 3), ("Desert Eagle", 24, 60, 4), ("Shotgun", 25, 50, 4),
    ("Sawn-off Shotgun", 26, 60, 3), ("Combat Shotgun", 27, 50, 4), ("Micro SMG", 28, 240, 4), ("Tec-9", 32, 240, 4), ("SMG", 29, 240, 4),
    ("AK-47", 30, 180, 4), ("M4", 31, 200, 4), ("Country Rifle", 33, 25, 3), ("Sniper Rifle", 34, 20, 2), ("Rocket Launcher", 35, 6, 2),
    ("Heat-Seeking Launcher", 36, 6, 1), ("Flamethrower", 37, 400, 2), ("Minigun", 38, 500, 1), ("Molotov Cocktails", 18, 10, 3),
    ("Grenades", 16, 10, 3), ("Satchel Charges", 39, 10, 2), ("Spray Can", 41, 1000, 2), ("Camera", 43, 100, 2), ("Parachute", 46, 1, 2))

# What a side job gives for good, and the check that stands at its end. The items are called "Upgrade: ..."
UPGRADES: Tuple[Tuple[str, str], ...] = (
    ("Never Get Tired", "Burglary: $10000 stolen"),
    ("Fireproof", "Firefighter: level 12"),
    ("More Armor", "Vigilante: level 12"),
    ("More Health", "Paramedic: level 12"),
    ("Taxi Nitro", "Taxi Driver: 50 fares"),
)
