import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import places
if os.name == 'nt': # Windows gives a background program nowhere to write, so keep our own log
    places.make(); sys.stdout = sys.stderr = open(os.path.join(places.LOGS, 'job-hunter.log'), 'a', encoding='utf-8', buffering=1)
from base.server import main
main()
