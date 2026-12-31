import json,sys,secrets
from pathlib import Path
folder=Path(sys.argv[1])
for kind,name,data in [('endpointlz','Studio Radio',dict(token=secrets.token_hex(18))),('blackbox','Listening Journal',dict(endpoint='http://'+sys.argv[2]+':8444/scrobble',payloadStyle='listenbrainz'))]:
    (folder/(kind+'.json')).write_text(json.dumps([dict(id=kind+'studio',name=name,data=data,enable=True)]))
