"""Mines, mining works and mining-era settlements of the Mineral King district.

Coordinates are UTM zone 11N (EPSG:32611) metres unless given as lon/lat.

Location quality ("q"):
  "topo"  - point read from a symbol printed on the USGS Mineral King 7.5' quadrangle (1988),
            or the USGS USMIN feature digitised from that map. Good to roughly +/- 30 m.
  "text"  - placed from a written description in the sources (history or mine report). Approximate.
"""

# ---- Mines and prospects --------------------------------------------------------------------
# lon/lat for USMIN records (WGS84); xy for points placed from written descriptions.
MINES = [
    dict(name="Empire Mine", lonlat=(-118.584859, 36.465461), q="topo", tier=1,
         text="Adits at c. 10,000 and 10,400 ft; one cut a limestone cave holding lead-silver carbonate. "
              "Opened c. 1875, bought by Thomas Fowler 1878, worked until 1880. Sphalerite, galena, "
              "arsenopyrite, scheelite (tungsten)."),
    dict(name="White Chief Mine", lonlat=(-118.591337, 36.410703), q="topo", tier=1,
         text="Really the New England Co.'s Loop Tunnel, driven by Chinese miners in 1875 and never "
              "finished. Galena and blende, about $35 a ton in silver. Three shafts follow the "
              "marble–granite contact above it."),
    dict(name="Lady Franklin Mine", lonlat=(-118.571861, 36.422340), q="topo", tier=1,
         text="On Franklin Creek in a 20 ft bed of marble between slates. Heavy, fine-grained ore: "
              "arsenopyrite with lead, zinc, copper and antimony. Three shafts run northwest from the adit. "
              "The park also lists a shallow flooded shaft beside the creek."),
    dict(name="Chihuahua Mine", lonlat=(-118.576083, 36.445849), q="topo", tier=1,
         text="Below the rim of Chihuahua Bowl, named for Mexico's silver districts. Lead ore."),
    # Below: placed from the state mine reports (Tucker 1919, Franke 1930) by matching reported
    # elevation, landmark, section and rock contact against the DEM, the 1988 topo's section lines
    # and Sisson & Moore's geology. ring = drawn uncertainty radius (m), a judgement, not a survey.
    dict(name="Comanche", xy=(356262, 4033385), q="text", tier=2, ring=150, ft="9,600",
         text="50 ft shaft on a 12 in zinc vein, on the ridge between Eagle and Mosquito creeks."),
    dict(name="Dolly Varden", xy=(355965, 4032480), q="text", tier=2, ring=220, ft="10,000",
         text="25 ft incline on a quartz vein in granite, lead-zinc with high silver. Same ridge."),
    dict(name="McGinnis Group", xy=(358262, 4036388), q="text", tier=2, ring=200, ft="10,600",
         text="San Jose, McGinnis, Mankin, Aida V. and Zinc Blende claims, on the ridge north of "
              "Monarch Creek: at least eight shafts, 10 to 30 ft deep, on lead-zinc veins."),
    dict(name="Empire Extension North", xy=(357980, 4037150), q="text", tier=2, ring=200,
         text="Patented claim northwest of the Empire. Short crosscut tunnel, several shallow shafts."),
    dict(name="White Horse", xy=(358612, 4036815), q="text", tier=2, ring=200, ft="11,400",
         text="Short tunnels and shallow shafts; zinc and lead where limestone meets granite."),
    dict(name="Young America", xy=(359082, 4037571), q="text", tier=2, ring=220,
         text="With the Rothschild and Zinc King claims, at the head of Cliff Creek. Zinc-lead."),
    dict(name="Lady Emma", xy=(359050, 4035690), q="text", tier=2, ring=290, ft="10,100",
         text="Shaft on 4 ft of ore in Monarch canyon. Two spots fit; the ring takes in both."),
    # Not in the state reports. White Chief Discovery: the five founding claims lay end to end on the lode,
    # 1,500 ft each: the Discovery, three to the north, one to the south (Di Silvestro 2023). Goodhue had the
    # first extension north and Sinn the third, so Loop's must be the second: centre to centre 3,000 ft.
    # The point is 3,000 ft from the Loop Tunnel down the mapped marble-granite contact; the ring is half a claim.
    dict(name="White Chief Discovery", xy=(357392, 4029785), q="text", tier=2, ring=230,
         text="Crabtree and Belden's first claim, July 1873. Set 3,000 ft south of the Loop Tunnel "
              "from the order of the five founding claims."),
    # Black Wolf: at the first steep drop of Monarch Creek above the road (lidar).
    dict(name="Black Wolf", xy=(357185, 4035372), q="text", tier=2, ring=120,
         text="Adit about 50 ft long at Black Wolf Falls on Monarch Creek, listed in the park's 1999 "
              "mine inventory. An 1870s report gave the lode 37.5% copper."),
    dict(name="Annie Fox", xy=(358270, 4033000), q="text", tier=2, ring=250, ft="8,000",
         text="Copper. With Gray Wolf and Galena Boss, prospect shafts and short tunnels along a "
              "limestone-slate contact. That contact lies above 8,500 ft in the section reported."),
    dict(name="Lion's Nest", xy=(358425, 4032480), q="text", tier=2, ring=200,
         text="South of the Annie Fox. Crosscut tunnel driven 400 ft and stopped short of the ore."),
    dict(name="Cherokee", xy=(359596, 4033010), q="text", tier=2, ring=300, ft="10,600",
         text="Gold in arsenical pyrite; 20 ft shaft, 25 ft tunnel. Known only to a broad ridge."),
    dict(name="Franklin Fair", xy=(358200, 4032520), q="text", tier=2, ring=110,
         text="Prospect where Franklin canyon meets Farewell canyon."),
    dict(name="Silver King & Silver Queen", xy=(359500, 4032130), q="text", tier=2, ring=250, ft="10,000",
         text="Two lead-zinc claims in Franklin canyon, described too alike to tell apart."),
    dict(name="Silver Lake & Dry Bone", xy=(360170, 4032506), q="text", tier=2, ring=180, ft="10,600",
         text="Open cuts on rich zinc ore north of Lower Franklin Lake, called Silver Lake in 1904."),
    dict(name="Lady Alice", xy=(356940, 4034330), q="text", tier=2, ring=250,
         text="Antimony. Shallow prospect holes south of the East Mineral King cabins, west bank."),
]

# Individual shafts and tunnels described by Tucker (1919, pp. 950-954), as (kind, x, y, note).
# None was surveyed. "loose" = the report gives a direction but no distance.
#  Empire: the USMIN adit symbol points north (3 deg), so it is taken as the upper tunnel (N 25 E); the
#    lower crosscut is 400 ft SW, where the lidar reads 10,019 ft against 10,000 ft reported.
#  White Chief: on the mapped marble-granite contact. The first shaft is where that contact is 150 ft
#    above the tunnel mouth.
#  Lady Franklin: stepped back from the USMIN adit, taken as Tucker's 50 ft tunnel, along strike (N 50 W).
#  McGinnis: strung along the reported N 45 W strike and the mapped tactite-granite contact, so
#    the spacing is reported but the string as a whole is only as good as the ring.
#  Neighbours under about 90 ft apart are spread to that distance so the symbols can be read.
WORKINGS = {
    "Empire Mine": [
        ("tunnel", 357921, 4036647, "lower crosscut, 600 ft, c. 10,000 ft"),
        ("tunnel", 358020, 4036824, "50 ft tunnel at the shaft level"),
        ("shaft", 358051, 4036855, "main shaft, met by the upper tunnel 400 ft in"),
        ("shaft", 358051, 4036916, "10 ft shaft to the north; loose")],
    "White Chief Mine": [
        ("shaft", 357294, 4030580, "10 ft"),
        ("shaft", 357297, 4030549, "18 ft, 100 ft south of the last"),
        ("shaft", 357331, 4030435, "100 ft deep, further south; loose")],
    "Lady Franklin Mine": [
        ("shaft", 359086, 4032003, "8 ft, 200 ft north of the 50 ft tunnel"),
        ("shaft", 359020, 4032058, "Lady Franklin prospect shaft, 300 ft northwest of the last"),
        ("shaft", 358993, 4032080, "Mohawk, 10 ft, 50 ft northwest of the last")],
    "McGinnis Group": [
        ("shaft", 358133, 4036517, "San Jose no. 1, 25 ft"),
        ("shaft", 358154, 4036496, "San Jose no. 2, 10 ft"),
        ("shaft", 358176, 4036474, "San Jose, 10 ft"),
        ("shaft", 358176, 4036520, "San Jose incline, 20 ft, 150 ft north of the last"),
        ("shaft", 358277, 4036326, "McGinnis, 25 ft"),
        ("shaft", 358297, 4036303, "McGinnis, 30 ft"),
        ("shaft", 358304, 4036337, "McGinnis prospect hole, 10 ft"),
        ("shaft", 358335, 4036271, "at the Bessie V. vein crossing; loose")],
}

# On record but with no position that fits the description; listed in the gazetteer only.
UNLOCATED = ("Crystal (20 ft shaft), Franklin Canon Iron, Sequoia Silver-Lead (45 ft tunnel down the "
             "East Fork), Monarch, Bearhive (antimony, 4 mi south), Kaweah Molybdenum.")

# ---- Mills, tramway, structures (read off the 1988 topo unless noted) ---------------------
EMPIRE_MILL = (356950, 4035975)
EMPIRE_MINE_STRUCT = (357750, 4036515)      # unlabelled building symbol below the Empire adits
CRABTREE_CABIN = (357165, 4032070)
USMM = {"USMM 1": (357370, 4031050), "USMM 2": (356815, 4035320)}
DAMS = {  # Mt. Whitney Power Co. concrete dams (hydroelectric storage, early 1900s; not mining)
    "Monarch": (359900, 4035230), "Crystal": (359820, 4034120),
    "Franklin": (360030, 4031790), "Eagle": (356120, 4031420),
}

# ---- Mining-era camps and towns (from written history; positions approximate) -------------
CAMPS = [
    dict(name="Beulah", xy=(357010, 4035060), q="text",
         text="Miners' town of 1874 on four mill sites, named by vote for the Biblical promised land. "
              "Platted by the New England Co. in 1875; now the East Mineral King cabins."),
    dict(name="Harry's Bend", xy=(356640, 4035420), q="text",
         text="Harry O'Farrell's house, later 'Dog Town'. New England Co. sawmill from 1875."),
    dict(name="Mineral King", xy=(357650, 4033250), q="text",
         text="Rival town of 1874 near Aspen Flat (Ford's Camp), by miners who disliked 'Beulah'."),
    dict(name="Harmonville", xy=(358380, 4031900), q="text",
         text="Camp of 1875 in Lone Horse (Farewell) Canyon, with regular Sunday services."),
    dict(name="New England Tunnel", xy=(358120, 4032700), q="text",
         text="Dug by about forty Chinese labourers with their own camp. The company failed in 1877 "
              "without producing a bar of bullion."),
]

# ---- Lines (UTM), traced from the 1988 USGS Mineral King and Silver City 7.5' quads ---------
ROAD = [  # Mineral King Wagon & Toll Road (1879); today's road follows it in the valley
    (354300, 4035880), (354500, 4035850), (354800, 4035700), (354950, 4035580), (355050, 4035400),
    (355250, 4035330), (355550, 4035330), (355800, 4035400), (356100, 4035460), (356300, 4035500),
    (356500, 4035480), (356600, 4035470), (356800, 4035430), (356990, 4035370), (357050, 4035200),
    (357100, 4035000), (357150, 4034800), (357130, 4034650),
]
TRAILS = {
    "Timber Gap": [(356610, 4035480), (356600, 4035600), (356680, 4035740), (356780, 4035860),
                   (356900, 4035990), (356990, 4035930), (356990, 4036050), (357080, 4036150),
                   (357200, 4036100), (357330, 4036200), (357380, 4036400), (357350, 4036550),
                   (357150, 4036750), (357000, 4036880), (356850, 4036990), (356714, 4037077)],
    "Empire Mine": [(356850, 4036990), (357000, 4037050), (357250, 4036900), (357600, 4036750),
                    (357870, 4036600), (357950, 4036680), (358010, 4036730)],
    "Sawtooth": [(356960, 4035420), (357000, 4035560), (357300, 4035610), (357700, 4035640),
                 (357880, 4035690), (357900, 4035450), (358000, 4035250), (358200, 4035150),
                 (358300, 4035250), (358400, 4035000), (358600, 4035200), (358750, 4035180),
                 (359000, 4035300), (359300, 4035420), (359500, 4035300), (359700, 4035420)],
    "Crystal Lake": [(358400, 4035000), (358600, 4034800), (358700, 4034640), (358800, 4034600),
                     (358850, 4034400), (359000, 4034320), (359100, 4034280), (359500, 4034280),
                     (359600, 4034350), (359750, 4034300), (359850, 4034130)],
    "White Chief": [(357000, 4034800), (357020, 4034600), (357000, 4034300), (357050, 4034100),
                    (357120, 4033950), (357200, 4033750), (357250, 4033600), (357300, 4033450),
                    (357330, 4033330), (357350, 4033200), (357380, 4033000), (357400, 4032800),
                    (357400, 4032600), (357400, 4032300),
                    (357380, 4032200), (357250, 4032200), (357220, 4032100), (357280, 4031800),
                    (357350, 4031500), (357370, 4031100), (357380, 4030900), (357300, 4030700),
                    (357310, 4030500)],
    "Eagle Lake": [(357330, 4033330), (357200, 4033360), (357000, 4033370), (356950, 4033300),
                   (356850, 4033150), (356750, 4033000), (356700, 4032800), (356680, 4032700),
                   (356600, 4032600), (356450, 4032550),
                   (356300, 4032480), (356150, 4032250), (356180, 4032000), (356150, 4031700),
                   (356100, 4031450)],
    "Farewell Gap": [(357160, 4034720), (357280, 4034350), (357350, 4034050), (357450, 4033850),
                     (357550, 4033700), (357600, 4033550), (357700, 4033400), (357800, 4033200),
                     (357870, 4033000), (357950, 4032800), (358050, 4032620), (358100, 4032400),
                     (358200, 4032250), (358350, 4032150), (358450, 4032000),
                     (358520, 4031700), (358550, 4031500), (358600, 4031330), (358700, 4031000),
                     (358800, 4030700), (358800, 4030400), (358900, 4030200), (358950, 4029950),
                     (359079, 4029395)],
    "Franklin Lakes": [(358700, 4031600), (358750, 4031900), (358900, 4032050), (359000, 4032080),
                       (359100, 4032020), (359300, 4032050), (359350, 4032250), (359450, 4032320),
                       (359600, 4032150), (359800, 4032000), (359900, 4031850), (360030, 4031790)],
}
