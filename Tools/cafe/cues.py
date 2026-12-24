import csv,sys
from pathlib import Path
folder=Path(sys.argv[1])
dest=Path("Docs/Art/cafe_news")
lines={r['file']:r for r in csv.DictReader(open('Dialogue/Telugu/cafe_lines.csv',encoding='utf-8-sig'))}
events=list(csv.DictReader((folder/'timeline.csv').open(encoding='utf-8-sig')))
def stamp(frame):
 ms=round(int(frame)*1000/24)
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
cues=[]
with (dest/'cafe_timing.csv').open('w',encoding='utf-8-sig',newline='') as table:
 writer=csv.writer(table,lineterminator='\n')
 writer.writerow(['file','speaker','in','out','seconds','telugu','english'])
 for a,b in zip(events,events[1:]):
  key=a['cue']
  if not key:continue
  line=lines[key]; start=stamp(a['frame']);end=stamp(b['frame'])
  person={'reporter_001':'Coast Live','reporter_004':'Coast Live','reporter_002':'City Desk','reporter_003':'Morning News'}.get(key,line['character'])
  writer.writerow([key+'.wav',person,start,end,round((int(b['frame'])-int(a['frame']))/24,3),line['telugu_line'],line['english_meaning']])
  cues.append(f"{len(cues)+1}\n{start} --> {end}\n{line['telugu_line']}\n")
assert len(cues)==22,len(cues)
(dest/'cafe_te.srt').write_text('\n'.join(cues),encoding='utf8',newline='\n')
print(len(cues),'cues',events[-1]['frame'],'frames')
