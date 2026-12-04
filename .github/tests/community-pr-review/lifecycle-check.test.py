"""Synthetic Docker/API observations; these are not an executed Umbrel boot."""
import copy
import runpy
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
check = runpy.run_path(str(HERE / 'lifecycle-check.py'))['check_observation']


def fixture(app):
    manifest = yaml.safe_load((ROOT / app / 'umbrel-app.yml').read_text())
    compose = yaml.safe_load((ROOT / app / 'docker-compose.yml').read_text())
    # Concrete observations model native OS 2.0: no proxy sidecar, stable
    # underscore names and Downloads rewritten away from data/storage.
    shapes = {
        'denny-gladys': [
            ('gladys', '/gladys', [('/var/lib/gladysassistant', '/var/lib/gladysassistant')], False),
        ],
        'denny-overleaf': [
            ('web', '/denny-overleaf_web_1', [('/var/lib/sharelatex', '/home/umbrel/umbrel/app-data/denny-overleaf/data/sharelatex')], False),
            ('mongo', '/denny-overleaf_mongo_1', [('/data/db', '/home/umbrel/umbrel/app-data/denny-overleaf/data/mongo')], False),
            ('redis', '/denny-overleaf_redis_1', [('/data', '/home/umbrel/umbrel/app-data/denny-overleaf/data/redis')], False),
            ('mongo-init-replica', '/denny-overleaf_mongo-init-replica_1', [], True),
        ],
        'denny-vidbee': [
            ('web', '/denny-vidbee_web_1', [], False),
            ('api', '/denny-vidbee_api_1', [
                ('/data/vidbee', '/home/umbrel/umbrel/app-data/denny-vidbee/data'),
                ('/app/.data', '/home/umbrel/umbrel/app-data/denny-vidbee/data'),
                ('/data/downloads', '/home/umbrel/umbrel/home/Downloads/vidbee'),
            ], False),
            ('init_permissions', '/denny-vidbee_init_permissions_1', [], True),
        ],
    }[app]
    containers = []
    for service, name, mounts, completed in shapes:
        containers.append({
            'Name': name,
            'Config': {'Labels': {'com.docker.compose.project': app, 'com.docker.compose.service': service},
                       'Image': compose['services'][service]['image']},
            'State': {'Running': not completed, 'Status': 'exited' if completed else 'running', 'ExitCode': 0,
                      **({} if completed else {'Health': {'Status': 'healthy'}})},
            'HostConfig': {'NetworkMode': 'host' if app == 'denny-gladys' else 'umbrel_main_network'},
            'Mounts': [{'Destination': destination, 'Source': source, 'RW': True} for destination, source in mounts],
        })
    gateway = copy.deepcopy(compose['services'].get('app_proxy', {}).get('environment'))
    return [app, manifest, compose, [{'id': app, 'version': manifest['version'], 'port': manifest['port']}],
            {'state': 'ready'}, containers, gateway]


class LifecycleObservationTests(unittest.TestCase):
    def test_native_gateway_has_no_sidecar_and_initializers_may_exit_successfully(self):
        for app in ('denny-gladys', 'denny-overleaf', 'denny-vidbee'):
            with self.subTest(app=app):
                check(*fixture(app))

    def test_missing_gateway_config_is_rejected(self):
        values = fixture('denny-vidbee')
        values[-1] = None
        with self.assertRaisesRegex(AssertionError, 'Missing rendered'):
            check(*values)

    def test_failed_initializers_are_rejected(self):
        for app in ('denny-overleaf', 'denny-vidbee'):
            with self.subTest(app=app):
                values = fixture(app)
                values[5][-1]['State']['ExitCode'] = 1
                with self.assertRaisesRegex(AssertionError, 'Initializer failed'):
                    check(*values)

    def test_missing_web_settings_mount_is_rejected(self):
        values = fixture('denny-vidbee')
        values[5][1]['Mounts'] = [mount for mount in values[5][1]['Mounts'] if mount['Destination'] != '/app/.data']
        with self.assertRaisesRegex(AssertionError, 'Incorrect writable persistent'):
            check(*values)

    def test_legacy_downloads_path_is_rejected(self):
        values = fixture('denny-vidbee')
        values[5][1]['Mounts'][-1]['Source'] = '/home/umbrel/umbrel/data/storage/downloads/vidbee'
        with self.assertRaisesRegex(AssertionError, 'Incorrect writable persistent'):
            check(*values)

    def test_unhealthy_service_is_rejected(self):
        values = fixture('denny-overleaf')
        values[5][1]['State']['Health']['Status'] = 'unhealthy'
        with self.assertRaisesRegex(AssertionError, 'Not healthy'):
            check(*values)

    def test_auth_disabled_by_rendering_is_rejected(self):
        values = fixture('denny-vidbee')
        values[-1]['PROXY_AUTH_ADD'] = 'false'
        with self.assertRaisesRegex(AssertionError, 'Wrong rendered gateway setting'):
            check(*values)


if __name__ == '__main__':
    unittest.main(verbosity=2)
