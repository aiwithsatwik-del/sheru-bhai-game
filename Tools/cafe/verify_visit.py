"""Inspect the complete 24 fps picture log and match speech files to cues.

Run after the test player exits. The vertex bands in contacts.csv are broad
proximity tests, not collision manifolds. Review flagged frames in context.
"""
import argparse
import csv
import json
from pathlib import Path
import wave


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('take', type=Path)
    cli.add_argument('--voices', type=Path, default=Path('Incoming/Voices'))
    args = cli.parse_args()
    take = args.take
    assert (take / "report.txt").read_text().startswith("PASS")
    timeline = read(take / 'timeline.csv')
    frames = read(take / 'contacts.csv')
    assert len(frames) == int(timeline[-1]['frame']) and timeline[-1]['phase'] == 'end'
    assert all(int(row['frame']) == i for i, row in enumerate(frames))
    assert len(list((take / 'frames').glob('*.jpg'))) == len(frames)
    shots = read(take / 'shots.csv')
    assert [int(r['shot']) for r in shots] == list(range(16))
    flagged = {}
    for key in ['hand_in_table', 'body_in_table', 'seat_back', 'garment_clearance']:
        if key not in frames[0]:
            continue
        events = []
        for i, row in enumerate(frames):
            value = float(row[key])
            if not (value < .2 if key == 'garment_clearance' else value > 0):
                continue
            if events and events[-1][1] == i-1:
                events[-1][1] = i
            else:
                events.append([i, i])
        flagged[key] = events
    reach = sorted(float(r['wrist_error']) for r in frames if float(r['wrist_error']) >= 0)
    tray = [float(r['tray_delta']) for r in frames if float(r['tray_delta']) >= 0]
    present, missing, cut = [], [], {}
    for start, end in zip(timeline, timeline[1:]):
        cue = start['cue']
        if not cue:
            continue
        path = args.voices/(cue+'.wav')
        if not path.is_file():
            missing.append(cue)
            continue
        with wave.open(str(path),'rb') as stream:
            duration = stream.getnframes()/stream.getframerate()
        window = (int(end['frame'])-int(start['frame']))/24
        present.append(cue)
        if duration > window + 1/24:
            cut[cue] = round(duration-window, 3)
    result = dict(frames=len(frames), speech=len(present), missing=missing,
                  overrun_seconds=cut, wrist_p95_m=reach[int(.95*len(reach))],
                  wrist_max_m=max(reach), tray_max_m=max(tray), review_ranges=flagged)
    (take / 'audit.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='review_ranges'}))
    print('Flagged frame counts', {k:sum(b-a+1 for a,b in ranges) for k,ranges in flagged.items()})
    if cut or missing or max(tray) > .002:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
