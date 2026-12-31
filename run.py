import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import places
if os.name == 'nt': # Windows gives a background program nowhere to write, so keep our own log
    places.make(); sys.stdout = sys.stderr = open(os.path.join(places.LOGS, 'job-hunter.log'), 'a', encoding='utf-8', buffering=1)
if sys.platform == 'darwin' and 'SSL_CERT_FILE' not in os.environ: # Python from python.org comes without the certificates that secure pages need; the Mac has them
    import ssl
    if not ssl.get_default_verify_paths().cafile and os.path.exists('/etc/ssl/cert.pem'): os.environ['SSL_CERT_FILE'] = '/etc/ssl/cert.pem'
from base.server import main
main()
