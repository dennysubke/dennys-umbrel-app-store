import secrets

def seed(call):
    cfg=call('GetConfig',{})
    cfg['instance']='observatory'
    call('SetConfig',cfg)
    call('AddRepo',{'repo':{'id':'Vault','uri':'/work/Vault','password':secrets.token_urlsafe(32)}})
    cfg=call('GetConfig',{})
    cfg['plans']=[dict(id=name,repo='Vault',paths=['/work/'+name],schedule={'disabled':True}) for name in ['Studio','Fieldnotes']]
    call('SetConfig',cfg)
    for plan in cfg['plans']:
        call('Backup',{'value':plan['id']})
