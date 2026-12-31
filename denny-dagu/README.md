# Dagu on Umbrel

A local workflow scheduler with a visual run history

## Initial setup

Open Dagu through Umbrel and immediately set a unique administrator name and password. Keep this instance private. Anyone able to run jobs can act as Dagu, including reading and overwriting its configuration, logs and authentication data. Never import untrusted workflows or add secrets to output.

## A local example

Create a workflow named `packing-list`, save the following definition and start it manually. Open Executions and select the run to inspect its output.

```yaml
name: packing-list
steps:
  - name: check
    run: printf 'Notebook and compass'
```

## Scope

This single-node edition uses UTC and internal networking. No Docker socket, host mounts, remote agents, extra ports, browser terminal or privileged sandbox workers are configured. Jobs share one user and are not isolated from each other. Use only tools available in the image. Screenshots from Dagu illustrate workflow design, logs and artifacts; sample workflows are not installed.

## Persistence

The full Dagu home, including `dags`, is stored under `data/storage`. An offline one-shot helper sets ownership of that directory only. Stop Dagu and back up the entire folder privately before uninstalling. Restore only trusted data with matching ownership while the app is stopped.
