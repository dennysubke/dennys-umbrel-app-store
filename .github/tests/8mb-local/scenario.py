def verify(page, phase, fixture, version):
    import time
    page.get_by_text('Drop your video to compress', exact=True).first.wait_for()
    api = page.request
    path = '/api/settings/retention-hours'
    if phase == 'install':
        assert api.put(path, data={'hours': 3}).ok
    assert api.get(path).json()['hours'] == 3
    if phase != 'install':
        return
    upload = api.post('/api/upload', multipart={'file': {'name':'sample.mp4','mimeType':'video/mp4','buffer':(fixture/'sample.mp4').read_bytes()}, 'target_size_mb':'1','audio_bitrate_kbps':'128'})
    assert upload.ok, upload.status
    meta = upload.json()
    assert meta['duration_s'] > 1
    job = api.post('/api/compress',data={'job_id':meta['job_id'],'filename':meta['filename'],'target_size_mb':1,'target_video_bitrate_kbps':240,'video_codec':'libx264','audio_codec':'none','container':'mp4'})
    assert job.ok, job.status
    endpoint = '/api/jobs/'+job.json()['task_id']
    for _ in range(90):
        state = api.get(endpoint+'/status').json()['state']
        assert state not in ('FAILURE','CANCELED'), state
        if state == 'SUCCESS': break
        time.sleep(2)
    assert state == 'SUCCESS'
    video = api.get(endpoint+'/download')
    assert video.ok and video.body()[4:8] == b'ftyp' and len(video.body()) > 1000
