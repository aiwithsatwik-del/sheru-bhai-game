# Coast Café dialogue

The current game and scene render use silent Telugu dialogue with mouth movement. These 23 lines are from `Dialogue/Telugu/cafe_lines.csv`. The second greeting plays on a return visit. The three reporters are the hornbill, bear and tigress, in that order.

| Cue | Speaker | Telugu subtitle | English meaning |
|---|---|---|---|
| host_003 | Receptionist | నమస్కారం సార్! మీకు ఏం కావాలి సార్? | Namaskaram, sir! What would you like, sir? |
| host_005 | Receptionist | మళ్లీ వచ్చారా సార్! ఈ రోజు ఏం కావాలి? | You came again, sir! What would you like today? |
| sheru_040 | Sheru Bhai | ఇవి తీసుకురా. | Bring these. |
| host_006 | Receptionist | ఇప్పుడే సార్! ఒక్క పరుగులో తెస్తాను! | Right now, sir! I'll run and bring it! |
| host_007 | Receptionist | షేరు భాయ్ వచ్చారు! షేరు భాయ్ వచ్చారు! | Sheru Bhai is here! Sheru Bhai is here! |
| chef_001 | Chef | జోక్ చేస్తున్నావా? నిజంగానా?! | Are you kidding me? Really?! |
| chef_002 | Chef | వావ్! ఆగు, ఫాస్ట్‌గా చేసేస్తాను! | Wow! Wait, I'll make it fast! |
| host_010 | Receptionist | ఇదిగోండి సార్, వేడివేడిగా! మీ కోసమే. | Here you are, sir, piping hot! Just for you. |
| sheru_041 | Sheru Bhai | బాగుంది. | Good. |
| host_011 | Receptionist | ఎలా ఉంది సార్? ఇదిగోండి బిల్లు. | How was it, sir? Here is the bill. |
| host_012 | Receptionist | సార్... ఏమీ అనుకోకపోతే... చిన్న టిప్ ఏమైనా? | Sir... if you don't mind... maybe a small tip? |
| sheru_042 | Sheru Bhai | చిన్నదా? షేరు దగ్గర చిన్నవి ఉండవు. కోటి రూపాయలు, తీసుకో. | Small? Sheru has nothing small. One crore rupees, take it. |
| host_013 | Receptionist | కో... కోటి రూపాయలా?! మా అమ్మకి ఫోన్ చేయాలి సార్! | One... one crore rupees?! I have to call my mother, sir! |
| host_015 | Receptionist | చెఫ్! కోటి రూపాయల టిప్! | Chef! A tip of one crore rupees! |
| reporter_001 | Coast Live | షేరు భాయ్! నిజంగా కోటి రూపాయల టిప్ ఇచ్చారా?! | Sheru Bhai! Did you really give a tip of one crore rupees?! |
| sheru_043 | Sheru Bhai | టీ బాగుంది. | The tea was good. |
| reporter_002 | City Desk | కోటి రూపాయలు సార్! ఎందుకు ఇచ్చారు? | One crore rupees, sir! Why did you give it? |
| sheru_044 | Sheru Bhai | చిల్లర లేదు. | I didn't have change. |
| reporter_003 | Morning News | మీ మనసు బంగారం సార్! రాష్ట్రమంతా మీ గురించే మాట్లాడుతోంది! | You have a heart of gold, sir! The whole state is talking about you! |
| sheru_045 | Sheru Bhai | మాట్లాడనివ్వండి. | Let them talk. |
| host_020 | Receptionist | మా షేరు భాయ్! | Our Sheru Bhai! |
| reporter_004 | Coast Live | సార్, ఒక్క చివరి ప్రశ్న! రేపు ఏం చేస్తారు? | Sir, one last question! What will you do tomorrow? |
| sheru_046 | Sheru Bhai | మళ్లీ టీ తాగుతా. | I'll have tea again. |

## Recording handoff

Use the cue column for the recording names. To hear an approved take in the game, import the WAV under `Game/Assets/Resources/Voices` using its cue name, for example `sheru_043.wav`. The dialogue controller checks for a recording before each line. It follows the clip duration when the recording is longer than the minimum reading time.

The video master is silent. Its subtitle file and timing table follow the recorded frames, including the pauses between the people speaking. The return greeting `host_005` does not play on the first visit.
