def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    api=page.context.request
    assert api.get(origin+'/').json()['version']==version
    url=origin+'/collections/field_notes'
    if phase=='install':
        assert api.put(url,data={'vectors':{'size':3,'distance':'Cosine'}}).ok
        points=[dict(id=1,vector=[1,0,0],payload={'plant':'white willow'}),dict(id=2,vector=[0,1,0],payload={'plant':'beech'})]
        assert api.put(url+'/points?wait=true',data={'points':points}).json()['result']['status']=='completed'
    hit=api.post(url+'/points/query',data={'query':[1,0,0],'limit':1,'with_payload':True}).json()['result']['points'][0]
    assert hit['id']==1 and hit['score']>0.99 and hit['payload']['plant']=='white willow'
    page.goto(origin+'/dashboard#/collections/field_notes')
    page.get_by_text('white willow',exact=False).first.wait_for()
