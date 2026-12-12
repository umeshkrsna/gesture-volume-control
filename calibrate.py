"""Save validated dimensionless pinch/palm calibration, no manual code edits."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from controller import Config

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--min',type=float,required=True);p.add_argument('--max',type=float,required=True);p.add_argument('--out',type=Path,default=Path('calibration.json'));a=p.parse_args()
    try:config=Config(min_ratio=a.min,max_ratio=a.max)
    except ValueError as error:p.error(str(error))
    a.out.write_text(json.dumps(asdict(config),indent=2)+'\n',encoding='utf-8');print(f'Saved {a.out}')
