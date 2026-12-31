import json,os,secrets
from pathlib import Path
os.umask(0o077)
listeners=[{'port':port,'type':'http','tls':tls,'bind_addresses':['127.0.0.1'],'resources':[{'names':['client'],'compress':False}]} for port,tls in [(18448,False),(18449,True)]]
config={'server_name':'studio.invalid','public_baseurl':'https://localhost:18449/','report_stats':False,'listeners':listeners,'database':{'name':'sqlite3','args':{'database':'studio.db'}},'media_store_path':'media','signing_key_path':'studio.signing.key','registration_shared_secret':secrets.token_hex(32),'macaroon_secret_key':secrets.token_hex(32),'federation_domain_whitelist':[],'trusted_key_servers':[],'suppress_key_server_warning':True,'allow_public_rooms_over_federation':False,'enable_registration':False,'url_preview_enabled':False,'tls_certificate_path':'certs/studio.cert','tls_private_key_path':'certs/studio.key'}
Path('server.yaml').write_text(json.dumps(config))
Path('account').write_text(secrets.token_hex(24))
