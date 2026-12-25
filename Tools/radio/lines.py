"""The words of RJ Kiraak Kaaki, the crow on the car radio. This file is the only place to change them.

Usage: python Tools/radio/lines.py
Writes Dialogue/Telugu/radio_lines.csv and one small text for each line in Dialogue/Telugu/05_radio_kaaki, for the voice recordings,
and Game/Assets/Resources/Radio/lines.txt, which the game reads. Never give an old number to a new line: recordings go by the number.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

# number | station: lion, coast, dhol | when he says it | acting | Telugu | English
#   hello: Sheru gets in.   song: a new song begins.   ad: a made-up advertisement.   night, sunset, rain: the sky.   crash, fast, slow: how Sheru drives.
LINES = """
1 | lion | hello | shouting, excited | కావ్ కావ్! నేనే మీ ఆర్జే కిరాక్ కాకి! లయన్ ఎఫ్ఎమ్‌కి స్వాగతం! | Caw caw! It's me, your RJ Kiraak Kaaki! Welcome to Lion FM!
2 | lion | hello | whispers, then shouting | ఎవరో కారెక్కారు... వాసన చూస్తే తెలుస్తోంది. షేరు భాయ్! | Somebody got into a car... I can tell by the smell. Sheru Bhai!
3 | lion | hello | proud | రేడియో పెట్టారా? శభాష్! ఇప్పుడు మీ కారు విలువ డబుల్ అయింది. | You turned on the radio? Well done! Now your car is worth double.
4 | lion | hello | warmly | సీటు బెల్టు పెట్టుకున్నారా? పెట్టుకోండి. నా పాట వింటే ఎగిరిపడతారు! | Is your seat belt on? Put it on. My song will throw you into the air!
5 | lion | song | excited | తర్వాతి పాట నాకోసం నేనే అడిగాను. నేనే ఒప్పుకున్నాను! | I asked for the next song myself. And I said yes to myself!
6 | lion | song | proud | ఈ పాట నేను పాడాల్సింది. కానీ ఊళ్లో కిటికీలు పగిలిపోతాయని ఆపేశారు. | I was supposed to sing this one. They stopped me, because all the windows in town would break.
7 | lion | song | laughing | డాన్స్ రాకపోయినా పర్లేదు. తల ఊపండి, చాలు! | It's fine if you can't dance. Just nod your head, that's enough!
8 | lion | song | serious | డాక్టర్ గారు చెప్పారు, రోజుకి మూడు పాటలు. భోజనం తర్వాత! | The doctor said three songs a day. After meals!
9 | lion | song | shouting | సౌండ్ పెంచండి! పక్క కారు వాళ్లు కూడా ఫ్రీగా వినాలి! | Turn it up! The people in the next car should hear it for free too!
10 | lion | song | dreamy | నాకు చిన్నప్పుడు కోకిల అవ్వాలని కల. ఇప్పుడు కోకిలలకి నేనే కల! | As a child I dreamed of being a cuckoo. Now the cuckoos dream of being me!
11 | lion | song | sneaky | బ్రేకింగ్ న్యూస్! షెరిని గారి లడ్డూలు మళ్లీ మాయం. అనుమానం ఒక మేక మీద. | Breaking news! Sherini's laddus have vanished again. The suspect is a goat.
12 | lion | song | serious | ఇప్పుడే అందిన వార్త. గేటు దగ్గర బాడీగార్డ్ నవ్వాడు. శాస్త్రవేత్తలు పరిశీలిస్తున్నారు. | News just in. The bodyguard at the gate smiled. Scientists are looking into it.
13 | lion | song | laughing | ట్రాఫిక్ రిపోర్ట్! రోడ్డు మీద ఒక ఆవు కూర్చుంది. హారన్ కొడితే, తిరిగి హారన్ కొట్టింది! | Traffic report! A cow is sitting on the road. Somebody honked at it, and it honked back!
14 | lion | song | complaining | నా జీతం పెంచమని అడిగాను. ఇంకో మైకు ఇచ్చారు! | I asked for more pay. They gave me another microphone!
15 | lion | ad | salesman, very fast | ఈ కార్యక్రమం సమర్పించు వారు, కాకి కళ్లజోళ్లు! పెట్టుకుంటే ఏమీ కనపడదు, కానీ మీరు అందంగా కనిపిస్తారు! | This show is brought to you by Kaaki Sunglasses! You can't see a thing in them, but you look great!
16 | lion | ad | salesman, very fast | తుస్సు హెయిర్ ఆయిల్! సింహానికి జూలు, మనిషికి జుట్టు, గుడ్డుకి కూడా గ్యారంటీ! | Thussu Hair Oil! A mane for lions, hair for people, and guaranteed even on an egg! (Thussu is slang for a dud.)
17 | lion | ad | salesman, very fast | మీ కారు గీతలు పడిందా? బాధపడకండి. దాన్ని డిజైన్ అని చెప్పండి! గ్యారేజ్‌కి రండి! | Is your car scratched? Don't be sad. Say it's a design! Come to the garage!
18 | lion | night | whispers | రాత్రి అయింది. అందరూ పడుకున్నారు. అందుకే గట్టిగా మాట్లాడతా... కావ్! | It's night. Everyone's asleep. That's why I'll speak loudly... caw!
19 | lion | night | spooky | చీకట్లో నల్ల కాకిని ఎలా కనిపెడతారు? కనిపెట్టలేరు! అందుకే నేను సూపర్ స్టార్! | How do you find a black crow in the dark? You can't! That's why I'm a superstar!
20 | lion | sunset | dreamy | ఆకాశం బంగారు రంగులోకి మారింది. షేరు భాయ్ కొనేశారేమో! | The sky has turned gold. Maybe Sheru Bhai bought it!
21 | lion | rain | excited | వాన పడుతోంది! వేడి వేడి మిర్చి బజ్జీ ఉన్నవాళ్లు వెంటనే స్టూడియోకి రండి! | It's raining! Anyone with hot chilli bajjis, come to the studio at once!
22 | lion | rain | complaining | నా రెక్కలు తడిసిపోయాయి. ఇప్పుడు నేను ఆర్జే కాదు, తడిసిన కాకిని! | My wings are wet. Now I'm no RJ, just a wet crow!
23 | lion | crash | startled | అయ్యో! ఏంటా శబ్దం? డ్రమ్స్ మేం వాయిస్తాం, మీరు వాయించకండి! | Oh no! What was that sound? We play the drums here, not you!
24 | lion | crash | serious | గోడ తప్పుకోలేదు కదా? గోడలు అలాగే ఉంటాయి. మొండివి! | The wall didn't move, did it? Walls are like that. Stubborn!
25 | lion | crash | laughing | శభాష్! కారు ఇప్పుడు కొత్త షేప్‌లో ఉంది! | Bravo! The car has a new shape now!
26 | lion | fast | screaming | మెల్లగా భాయ్! నా ఈకలు రాలిపోతున్నాయి! | Slowly, Bhai! My feathers are falling out!
27 | lion | fast | breathless | ఇంత స్పీడా? పాట మీ వెనకాల పరుగెడుతోంది! | That fast? The song is running along behind you!
28 | lion | slow | bored | కారు ఆగిపోయిందా? పర్లేదు, ఫోటోలు తీసుకోండి. మీకు అది కూడా స్టైలే! | Has the car stopped? Never mind, take photos. On you, even that is style!
29 | coast | hello | whispers, calm | ఇది కోస్ట్ ఎఫ్ఎమ్. ఇక్కడ అరవకూడదట. అందుకే... కావ్... | This is Coast FM. They say I can't shout here. So... caw...
30 | coast | song | dreamy | కళ్లు మూసుకుని సముద్రాన్ని ఊహించుకోండి. వద్దు వద్దు! మీరు డ్రైవ్ చేస్తున్నారు! | Close your eyes and imagine the sea. No, no! You're driving!
31 | coast | song | whispers | అలలు వస్తాయి, అలలు వెళ్తాయి. నా జీతం మాత్రం రాదు. | Waves come, waves go. Only my pay never comes.
32 | coast | night | softly | చందమామ కూడా మన స్టేషనే వింటున్నాడు. మొహం చూడండి, ఎంత ప్రశాంతంగా ఉందో! | Even the moon listens to our station. Look at his face, how peaceful it is!
33 | dhol | hello | shouting | ఢోల్ ఎఫ్ఎమ్! ఇక్కడ మాటలు తక్కువ, దరువు ఎక్కువ! | Dhol FM! Fewer words, more beat!
34 | dhol | song | shouting, excited | తీన్మార్ మొదలైంది! స్టీరింగ్ మాత్రం వదలకండి! | The teenmaar has begun! Just don't let go of the steering wheel!
35 | dhol | song | hungry | బిర్యానీ లేని పెళ్లి, దరువు లేని పాట... రెండూ నేరమే! | A wedding without biryani, a song without a beat... both are crimes!
36 | dhol | fast | screaming | కారు కూడా డాన్స్ చేస్తోంది! ఆపకండి... అంటే, బ్రేకులు గుర్తున్నాయి కదా? | Even the car is dancing! Don't stop... I mean, you do remember the brakes?
"""
WHEN = {"hello": "Sheru gets into a car", "song": "A new song begins", "ad": "Made-up advertisement", "night": "At night", "sunset": "At sunset", "rain": "In the rain",
        "crash": "Sheru crashed", "fast": "Sheru drives very fast", "slow": "The car stands still"}
STATION = {"lion": "Lion FM", "coast": "Coast FM", "dhol": "Dhol FM"}


def main():
    rows = [[c.strip() for c in l.split("|")] for l in LINES.strip().splitlines()]
    for r in rows:
        assert len(r) == 6 and r[1] in STATION and r[2] in WHEN, r
        assert re.search("[\u0c00-\u0c7f]", r[4]) and not re.search("[A-Za-z]", r[4]), r
    assert len({r[0] for r in rows}) == len(rows)
    talk = ROOT / "Dialogue/Telugu"
    folder = talk / "05_radio_kaaki"
    folder.mkdir(parents=True, exist_ok=True)
    with open(talk / "radio_lines.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "character", "when", "telugu_line", "english_meaning"])
        for n, station, when, acting, telugu, english in rows:
            w.writerow([f"kaaki_{int(n):03}", "RJ Kiraak Kaaki", f"{WHEN[when]} ({STATION[station]})", f"[{acting}] {telugu}", english])
    for n, _, _, acting, telugu, _ in rows:
        (folder / f"kaaki_{int(n):03}.txt").write_text(f"[{acting}] {telugu}", encoding="utf-8")
    (ROOT / "Game/Assets/Resources/Radio/lines.txt").write_text("".join(f"kaaki_{int(r[0]):03}|{r[1]}|{r[2]}|{r[4]}\n" for r in rows), encoding="utf-8")
    print(len(rows), "lines")


if __name__ == "__main__":
    main()
