"""Read-only identity evidence from a local clip (no pose/ball inference).

Run from backend: .venv/Scripts/python audit_player_identity.py VIDEO_ID
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video_id')
    parser.add_argument('--frames', default='134,550,1254,1300,1390,1500,3000,6000,9000,12000,15000')
    parser.add_argument('--database', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = args.output or root / 'data/debug/x23-identity' / args.video_id
    out.mkdir(parents=True, exist_ok=True)
    database = args.database or root / 'data/app.db'
    con = sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    video = dict(con.execute('SELECT * FROM videos WHERE id=?', (args.video_id,)).fetchone())
    entries = sorted((e for row in con.execute("SELECT payload FROM overlays WHERE video_id=? AND source='pass2'", (args.video_id,))
                      for e in json.loads(row['payload'])), key=lambda e: e['f'])
    con.close()
    by_f = {e['f']: e for e in entries}
    frames = sorted({min(by_f, key=lambda f: abs(f - int(target))) for target in args.frames.split(',')})
    cap = cv2.VideoCapture(video['path'])
    tiles, evidence = [], []
    try:
        for f in frames:
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, image = cap.read()
            if not ok:
                raise RuntimeError(f'Cannot decode frame {f}')
            row = np.zeros((310, 800, 3), dtype=np.uint8)
            ps = sorted(by_f[f].get('players', []), key=lambda p: p.get('num') or p['id'])
            for i, p in enumerate(ps[:4]):
                x1, y1, x2, y2 = (int(v) for v in p['box'])
                crop = image[max(0, y1):y2, max(0, x1):x2]
                if not crop.size:
                    continue
                crop = cv2.resize(crop, (140, 230))
                row[55:285, i * 200:i * 200 + 140] = crop
                cv2.putText(row, f'P{p.get("num")} tid={p.get("track_id")}', (i * 200, 40), 0, .5, (255,255,255), 1)
            cv2.putText(row, f'frame {f} / {f / video["fps"]:.2f}s', (4, 18), 0, .55, (0,255,255), 1)
            tiles.append(row)
            evidence.append({'f': f, 'players': [{k:p.get(k) for k in ('id','num','track_id','box','cxy','id_ambiguous')} for p in ps]})
    finally:
        cap.release()
    for start in range(0, len(tiles), 4):
        cv2.imwrite(str(out / f'crops-{start // 4}.jpg'), np.vstack(tiles[start:start+4]))
    (out / 'observations.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(json.dumps({'video': video['filename'], 'frames': frames, 'entries':len(entries), 'output':str(out)}))


if __name__ == '__main__':
    main()
