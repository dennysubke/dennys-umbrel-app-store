"""Serve the published BookLogr client and API on one authenticated origin."""
import os
from pathlib import Path
from flask import Flask, send_from_directory
from api.app import app as api
from api.models import db, Profile, UserSettings
from api.auth.models import User, Verification

api.config['PROFILE_PICTURE_FOLDER']='/app/instance/pictures'
client=Flask('booklogr_client',static_folder=None)

@client.route('/',defaults={'name':'index.html'})
@client.route('/<path:name>')
def ui(name):
    if '.' not in name.rsplit('/',1)[-1]:name='index.html'
    return send_from_directory('/client',name)


def application(env,respond):
    path=env['PATH_INFO']
    if path=='/v1/register':
        respond('403 Forbidden',[('Content-Type','text/plain')]);return [b'Registration disabled']
    def same_origin(status,headers,*args):
        headers=[(k,v) for k,v in headers if not k.lower().startswith('access-control-')]
        headers.extend([('Referrer-Policy','no-referrer'),('X-Content-Type-Options','nosniff')])
        return respond(status,headers,*args)
    return (api if path.startswith('/v1/') else client)(env,same_origin)


if __name__=='__main__':
    with api.app_context():
        if not User.query.first():
            account=User(email='reader@example.com',name='Reader',role='user',password=User.generate_hash(os.environ['BOOKLOGR_PASSWORD']))
            db.session.add(account)
            db.session.flush()
            db.session.add_all([Verification(user_id=account.id,status='verified',code=None,code_valid_until=None),Profile(owner_id=account.id,display_name='Reader',visibility='hidden'),UserSettings(owner_id=account.id)])
            db.session.commit()
