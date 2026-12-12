# Created and owned by Shoukhin.
import argparse,json
from pathlib import Path
from core import run,publish,verify
def main():
    p=argparse.ArgumentParser();p.add_argument("input");g=p.add_mutually_exclusive_group();g.add_argument("--publish",action="store_true");g.add_argument("--verify",action="store_true");p.add_argument("--primary");p.add_argument("--secondary");p.add_argument("--source");a=p.parse_args()
    try:
        with Path(a.input).open("rb") as f:b=f.read(262145)
        if len(b)>262144:raise ValueError("input limit")
        d=json.loads(b.decode("utf-8"))
        if a.publish:
            if not a.source or not a.primary:raise ValueError("source and primary required")
            r=publish(d,a.source,a.primary,a.secondary)
        elif a.verify:
            if not a.primary or a.source:raise ValueError("primary required; source not needed")
            r=verify(d,a.primary,a.secondary)
        else:
            if a.source or a.primary or a.secondary:raise ValueError("select operation")
            r=run(d)
        print(json.dumps(r,indent=2))
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError):p.error("handoff refused or incomplete; inspect job locally before retrying")
if __name__=="__main__":main()
