"""Reproduce controller behavior without camera, model, or system audio access."""
import csv
import hashlib
import json
from pathlib import Path
import platform
import statistics
import time
from controller import Controller

def replay():
    controller=Controller();rows=[]
    for frame in range(360):
        t=frame/30
        phase='low pinch' if t<2 else 'wide pinch' if t<4 else 'held fist' if t<6 else 'hand lost' if t<7 else 'open / rearm' if t<8 else 'held fist again' if t<10 else 'low pinch again'
        state=controller.update(t,0.3 if t<2 or t>=10 else 1.8,fist=4<=t<6 or 8<=t<10,detected=not(6<=t<7))
        rows.append(dict(frame=frame,time_seconds=round(t,4),phase=phase,**state))
    assert sum(r['event']=='mute-toggle' for r in rows)==2
    assert all(not r['emit'] for r in rows if r['phase']=='hand lost')
    out=Path('evidence');out.mkdir(exist_ok=True)
    with (out/'replay.csv').open('w',newline='',encoding='utf-8') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    durations=[]
    for _ in range(100):
        c=Controller();start=time.perf_counter_ns()
        for i in range(300):c.update(i/30,ratio=1.2)
        durations.append((time.perf_counter_ns()-start)/300/1000)
    result=dict(kind='synthetic controller replay and CPU-only microbenchmark',frames=len(rows),fist_toggles=2,
        no_hand_commands=0,benchmark=dict(unit='microseconds per update',median=statistics.median(durations),p95=sorted(durations)[94],
        samples=100,updates_per_sample=300,python=platform.python_version(),platform=platform.platform()),
        warning='Not webcam recognition accuracy, end-to-end audio latency, or a user study.',
        sha256=hashlib.sha256((out/'replay.csv').read_bytes()).hexdigest())
    (out/'replay_metrics.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    points=' '.join(f'{55+r["time_seconds"]*70:.1f},{275-r["volume"]*210:.1f}' for r in rows)
    markers=''.join(f'<line x1="{55+r["time_seconds"]*70:.1f}" x2="{55+r["time_seconds"]*70:.1f}" y1="45" y2="275" stroke="#9a512b" stroke-dasharray="4 4"/>' for r in rows if r['event']=='mute-toggle')
    table=''.join(f'<tr><td>{r["time_seconds"]:.1f}</td><td>{r["phase"]}</td><td>{r["volume"]:.1%}</td><td>{r["muted"]}</td><td>{r["event"]}</td></tr>' for r in rows if r['frame']%30==0 or r['event']=='mute-toggle')
    page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Gesture controller replay | Umesh Nakkala</title><style>body{{font-family:'Segoe UI',Arial,sans-serif;max-width:1050px;margin:40px auto;padding:0 24px;color:#172d27}}h1{{font:400 46px Georgia,serif;letter-spacing:-1px}}p{{line-height:1.65;max-width:75ch;color:#52655d}}aside{{padding:16px 24px;background:#e8f1eb;border-left:4px solid #285d49}}svg{{width:100%;height:auto}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:12px;border-bottom:1px solid #d5e0d9;text-align:left}}.wrap{{overflow:auto}}a{{color:#285d49}}</style></head><body><header><a href="https://github.com/umeshkrsna/gesture-volume-control">umesh. / interaction studies</a></header><main><h1>One gesture. One action.</h1><aside><strong>Synthetic controller replay — no webcam or audio changes</strong><p>360 scripted frames, 12 simulated seconds, two sustained fist gestures, two mute toggles, zero commands while tracking is lost.</p></aside><h2>Follow the control signal</h2><p>The green line is the stored volume setting. Dashed orange lines mark mute toggles. Muting preserves the stored volume; it does not make this line zero. Exact events are listed below.</p><svg viewBox="0 0 940 350" role="img" aria-label="Volume setting over twelve simulated seconds; mute toggles near 4.3 and 8.3 seconds"><line x1="55" x2="895" y1="275" y2="275" stroke="#bdcfc3"/><text x="10" y="65" font-size="13">100%</text><text x="20" y="280" font-size="13">0%</text><text x="55" y="310" font-size="13">0 s</text><text x="870" y="310" font-size="13">12 s</text>{markers}<polyline points="{points}" fill="none" stroke="#285d49" stroke-width="3"/></svg><div class="wrap"><table><caption>One-second samples and every mute event from replay.csv</caption><thead><tr><th scope="col">Time (s)</th><th scope="col">Scripted input</th><th scope="col">Stored volume</th><th scope="col">Muted</th><th scope="col">Event</th></tr></thead><tbody>{table}</tbody></table></div><h2>What this proves</h2><p>The same pure controller used by the webcam app clamps volume, limits changes, holds a fist before toggling, waits for an open hand before rearming, and sends no commands when the hand is absent. It does not prove camera recognition reliability or system-audio performance.</p><p>Reproduce with <code>python replay.py</code> and inspect <code>evidence/replay.csv</code>, <code>replay_metrics.json</code>, and the unit tests. The measured timing is CPU-only controller execution, not camera or audio latency.</p></main></body></html>'''
    (out/'index.html').write_text(page,encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__=='__main__':replay()
