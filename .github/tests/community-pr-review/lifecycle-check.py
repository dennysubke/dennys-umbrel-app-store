"""Assert a disposable Umbrel host's observed package, service and mount state."""
import json
import sys
from pathlib import Path

import yaml

def check_observation(app, manifest, compose, apps, app_state, observed, gateway=None):
    installed = [entry for entry in apps if entry['id'] == app]
    assert len(installed) == 1, 'App missing or duplicated in the native Umbrel app list'
    assert installed[0]['version'] == manifest['version'], 'Installed version differs from the candidate'
    assert installed[0]['port'] == manifest['port'], 'Umbrel exposes the wrong app port'
    assert app_state['state'] == 'ready', 'Umbrel is not ready'
    services = {}
    for container in observed:
        labels = container['Config'].get('Labels') or {}
        if labels.get('com.docker.compose.project') == app:
            service = labels['com.docker.compose.service']
            assert service not in services, 'Duplicate service container: ' + service
            services[service] = container
    assert 'app_proxy' not in services, 'umbrelOS 2.0 implements its app gateway inside umbreld'
    for service, config in compose['services'].items():
        if service == 'app_proxy':
            assert gateway is not None, 'Missing rendered native app-gateway.json'
            for key in ('APP_HOST', 'APP_PORT', 'PROXY_AUTH_ADD'):
                assert str(gateway[key]) == str(config['environment'][key]), (key, 'Wrong rendered gateway setting')
            continue
        assert service in services, 'Missing service: ' + service
        actual = services[service]
        expected_name = config.get('container_name', app + '_' + service + '_1')
        assert actual['Name'] == '/' + expected_name, (service, 'Umbrel container naming changed')
        if 'image' in config:
            assert actual['Config']['Image'] == config['image'], (service, 'Wrong pinned image')
        state = actual['State']
        if service in ('mongo-init-replica', 'init_permissions'):
            assert state['Status'] == 'exited' and state['ExitCode'] == 0, (service, 'Initializer failed')
        else:
            assert state['Running'], (service, 'Not running')
            if 'Health' in state:
                assert state['Health']['Status'] == 'healthy', (service, 'Not healthy')

    base = '/home/umbrel/umbrel/app-data/' + app + '/data'
    expected_mounts = {
        'denny-gladys': [('gladys', '/var/lib/gladysassistant', '/var/lib/gladysassistant')],
        'denny-overleaf': [('web', '/var/lib/sharelatex', base + '/sharelatex'),
                          ('mongo', '/data/db', base + '/mongo'), ('redis', '/data', base + '/redis')],
        'denny-vidbee': [('api', '/data/vidbee', base), ('api', '/app/.data', base),
                        ('api', '/data/downloads', '/home/umbrel/umbrel/home/Downloads/vidbee')],
    }[app]
    for service, destination, source in expected_mounts:
        mounts = [mount for mount in services[service]['Mounts'] if mount['Destination'] == destination]
        assert len(mounts) == 1 and mounts[0]['Source'] == source and mounts[0]['RW'], (
            service, destination, 'Incorrect writable persistent bind mount', mounts,
        )
    if app == 'denny-gladys':
        assert 'watchtower' not in services, 'Global updater unexpectedly installed'
        assert services['gladys']['HostConfig']['NetworkMode'] == 'host'


if __name__ == '__main__':
    root, app, directory = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    manifest = yaml.safe_load((root / app / 'umbrel-app.yml').read_text())
    compose = yaml.safe_load((root / app / 'docker-compose.yml').read_text())
    read = lambda name: json.loads((directory / name).read_text())
    gateway = read('gateway.json') if 'app_proxy' in compose['services'] else None
    check_observation(app, manifest, compose, read('apps.json'), read('state.json'), read('containers.json'), gateway)
    print('PASS: native Umbrel version, port, gateway, service state and persistent mount mapping')
