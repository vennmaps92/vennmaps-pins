import json, os
NAME = json.load(open('/home/claude/pilots/names48.json'))
HP = dict(AL=("Cheaha Mountain",2413),AZ=("Humphreys Peak",12633),AR=("Mount Magazine",2753),CA=("Mount Whitney",14505),CO=("Mount Elbert",14440),CT=("Mount Frissell slope",2380),DE=("Ebright Azimuth",448),FL=("Britton Hill",345),GA=("Brasstown Bald",4784),ID=("Borah Peak",12662),IL=("Charles Mound",1235),IN=("Hoosier Hill",1257),IA=("Hawkeye Point",1670),KS=("Mount Sunflower",4039),KY=("Black Mountain",4139),LA=("Driskill Mountain",535),ME=("Mount Katahdin",5267),MD=("Hoye-Crest",3360),MA=("Mount Greylock",3489),MI=("Mount Arvon",1979),MN=("Eagle Mountain",2301),MS=("Woodall Mountain",806),MO=("Taum Sauk Mountain",1772),MT=("Granite Peak",12807),NE=("Panorama Point",5429),NV=("Boundary Peak",13147),NH=("Mount Washington",6288),NJ=("High Point",1803),NM=("Wheeler Peak",13161),NY=("Mount Marcy",5344),NC=("Mount Mitchell",6684),ND=("White Butte",3506),OH=("Campbell Hill",1549),OK=("Black Mesa",4973),OR=("Mount Hood",11249),PA=("Mount Davis",3213),RI=("Jerimoth Hill",812),SC=("Sassafras Mountain",3560),SD=("Black Elk Peak",7242),TN=("Clingmans Dome",6643),TX=("Guadalupe Peak",8751),UT=("Kings Peak",13528),VT=("Mount Mansfield",4393),VA=("Mount Rogers",5729),WA=("Mount Rainier",14411),WV=("Spruce Knob",4863),WI=("Timms Hill",1951),WY=("Gannett Peak",13809))
ME_ = dict(AL=500,AZ=4100,AR=650,CA=2900,CO=6800,CT=500,DE=60,FL=100,GA=600,ID=5000,IL=600,IN=700,IA=1100,KS=2000,KY=750,LA=100,ME=600,MD=350,MA=500,MI=900,MN=1200,MS=300,MO=800,MT=3400,NE=2600,NV=5500,NH=1000,NJ=250,NM=5700,NY=1000,NC=700,ND=1900,OH=850,OK=1300,OR=3300,PA=1100,RI=200,SC=350,SD=2200,TN=900,TX=1700,UT=6100,VT=1000,VA=950,WA=1700,WV=1500,WI=1050,WY=6700)
AREA = dict(AL=52420,AZ=113990,AR=53179,CA=163695,CO=104094,CT=5543,DE=2489,FL=65758,GA=59425,ID=83569,IL=57914,IN=36420,IA=56273,KS=82278,KY=40408,LA=52378,ME=35380,MD=12406,MA=10554,MI=96714,MN=86936,MS=48432,MO=69707,MT=147040,NE=77348,NV=110572,NH=9349,NJ=8723,NM=121590,NY=54555,NC=53819,ND=70698,OH=44826,OK=69899,OR=98379,PA=46054,RI=1545,SC=32020,SD=77116,TN=42144,TX=268596,UT=84897,VT=9616,VA=42775,WA=71298,WV=24230,WI=65496,WY=97813)
CNT = dict(AL=67,AZ=15,AR=75,CA=58,CO=64,CT=8,DE=3,FL=67,GA=159,ID=44,IL=102,IN=92,IA=99,KS=105,KY=120,LA=64,ME=16,MD=23,MA=14,MI=83,MN=87,MS=82,MO=114,MT=56,NE=93,NV=16,NH=10,NJ=21,NM=33,NY=62,NC=100,ND=53,OH=88,OK=77,OR=36,PA=67,RI=5,SC=46,SD=66,TN=95,TX=254,UT=29,VT=14,VA=95,WA=39,WV=55,WI=72,WY=23)
NP = dict(AL=0,AZ=3,AR=1,CA=9,CO=4,CT=0,DE=0,FL=3,GA=0,ID=1,IL=0,IN=1,IA=0,KS=0,KY=1,LA=0,ME=1,MD=0,MA=0,MI=1,MN=1,MS=0,MO=1,MT=2,NE=0,NV=1,NH=0,NJ=0,NM=2,NY=0,NC=1,ND=1,OH=1,OK=0,OR=1,PA=0,RI=0,SC=1,SD=2,TN=1,TX=2,UT=5,VT=0,VA=1,WA=3,WV=1,WI=0,WY=2)
YR = dict(AL=1819,AZ=1912,AR=1836,CA=1850,CO=1876,CT=1788,DE=1787,FL=1845,GA=1788,ID=1890,IL=1818,IN=1816,IA=1846,KS=1861,KY=1792,LA=1812,ME=1820,MD=1788,MA=1788,MI=1837,MN=1858,MS=1817,MO=1821,MT=1889,NE=1867,NV=1864,NH=1788,NJ=1787,NM=1912,NY=1788,NC=1789,ND=1889,OH=1803,OK=1907,OR=1859,PA=1787,RI=1790,SC=1788,SD=1889,TN=1796,TX=1845,UT=1896,VT=1791,VA=1788,WA=1889,WV=1863,WI=1848,WY=1890)
POP = dict(NY=20201249,VT=643077,NH=1377529,MA=7029917,DE=989948,NJ=9288994,WA=7705281,ID=1839106,KS=2937880,CO=5773714)
PAIRS = [("CO","WY","Rocky Mountain","Yellowstone"),("UT","AZ","Arches","the Grand Canyon"),("NV","ID","Great Basin","Craters of the Moon"),
 ("OR","CA","Crater Lake","Yosemite"),("MT","ND","Glacier","Theodore Roosevelt"),("NE","SD","Chimney Rock","Mount Rushmore"),
 ("OK","KS","Black Mesa","the Flint Hills"),("TX","NM","Big Bend","White Sands"),("MO","AR","the Gateway Arch","Hot Springs"),
 ("IA","MN","the Field of Dreams","the Boundary Waters"),("IL","WI","Chicago deep dish","Wisconsin cheese curds"),("MI","OH","Sleeping Bear Dunes","Cuyahoga Valley"),
 ("KY","IN","Mammoth Cave","the Indiana Dunes"),("TN","NC","the Smokies","the Blue Ridge Parkway"),("AL","GA","Gulf Shores","Savannah"),
 ("MS","LA","Delta blues","New Orleans jazz"),("GA","SC","Savannah","Charleston"),("VA","MD","Shenandoah","Chesapeake crabs"),
 ("WV","PA","New River Gorge","Gettysburg"),("NY","VT","the Adirondacks","the Green Mountains"),("NH","MA","the White Mountains","Cape Cod"),
 ("DE","NJ","Rehoboth Beach","the Jersey Shore"),("WA","ID","Mount Rainier","Sun Valley"),("KS","CO","Monument Rocks","Garden of the Gods")]
def pf(n): return f"{n/1e6:.1f} million" if n >= 1e6 else f"{round(n,-3):,}"
def c(n): return f"{n:,}"
def make(a, b, xa, xb):
    R = []
    R.append({"t":"HIGHEST PEAK","kind":"peak","a":[HP[a][0],HP[a][1],c(HP[a][1])+" ft"],"b":[HP[b][0],HP[b][1],c(HP[b][1])+" ft"],"win":"a" if HP[a][1]>HP[b][1] else "b"})
    if ME_[a] != ME_[b]:
        R.append({"t":"AVERAGE ELEVATION","kind":"bar","a":["above sea level",ME_[a],c(ME_[a])+" ft"],"b":["above sea level",ME_[b],c(ME_[b])+" ft"],"win":"a" if ME_[a]>ME_[b] else "b"})
    R.append({"t":"TOTAL AREA","kind":"bar","a":["land and water",AREA[a],c(AREA[a])+" sq mi"],"b":["land and water",AREA[b],c(AREA[b])+" sq mi"],"win":"a" if AREA[a]>AREA[b] else "b"})
    if CNT[a] != CNT[b]:
        R.append({"t":"COUNTIES","kind":"bar","a":["counties",CNT[a],str(CNT[a])],"b":["counties",CNT[b],str(CNT[b])],"win":"a" if CNT[a]>CNT[b] else "b"})
    if NP[a] != NP[b]:
        R.append({"t":"NATIONAL PARKS","kind":"dots","a":["",NP[a],str(NP[a])],"b":["",NP[b],str(NP[b])],"win":"a" if NP[a]>NP[b] else "b"})
    if len(R) < 5 and YR[a] != YR[b]:
        R.append({"t":"STATEHOOD","kind":"bar","a":["older wins",YR[a],str(YR[a])],"b":["older wins",YR[b],str(YR[b])],"win":"a" if YR[a]<YR[b] else "b"})
    if len(R) < 5:
        R.append({"t":"POPULATION","kind":"bar","a":["2020 census",POP[a],pf(POP[a])],"b":["2020 census",POP[b],pf(POP[b])],"win":"a" if POP[a]>POP[b] else "b"})
    assert len(R) == 5, (a, b, len(R))
    return {"pair":f"{a}-{b}","a":a,"b":b,"tagline":"Neighbors. Rivals. Who wins round two?","a_name":NAME[a],"b_name":NAME[b],"rounds":R,
            "bonus":{"title":"WHICH WOULD YOU VISIT?","sub":"","a":[xa,"",""],"b":[xb,"",""],"q":"Your pick?","cta":"Comment below"}}
if __name__ == "__main__":
    os.makedirs("fo2data", exist_ok=True)
    for a, b, xa, xb in PAIRS:
        d = make(a, b, xa, xb)
        json.dump(d, open(f"fo2data/{a}-{b}.json", "w"), indent=1)
