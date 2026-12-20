# Ansible on Umbrel

Use [Ansible](https://github.com/ansible/ansible) from the integrated terminal in [code-server](https://github.com/coder/code-server). This independent community package includes Ansible 15.1.0, its collections, ansible-core 2.22.1, Python 3.13.18, Git and OpenSSH. One workspace is shared by everyone with access to the app.

## First run

1. Install **Ansible** from Denny’s Umbrel App Store. Keep **Require Umbrel login** enabled. On the first start, allow a few minutes for GitHub and PyPI downloads.
2. Trust your Umbrel’s local certificate and open the app from the dashboard, normally at [https://umbrel.local:18622](https://umbrel.local:18622). After the Umbrel login, enter the **app password** from the app’s credentials. No separate username is required.
3. Review the [starter project](starter) and trust that folder when prompted. Open the Explorer and select `README.md`. A desktop browser with a keyboard is recommended.
4. Choose **Terminal → Run Task** to check syntax, preview changes or build the service directory. You can also choose **Terminal → New Terminal** and run the following commands in `~/Ansible`.

```bash
ansible --version
ansible-inventory --graph
ansible-playbook site.yml --syntax-check
ansible-playbook site.yml --check --diff
ansible-playbook site.yml
ansible-playbook site.yml
```

The example writes `SERVICES.md` inside the project. Its addresses are sample text. No external server is contacted. A second run without edits should report `changed=0`. Change one entry in `inventory.yml` and preview the diff again. Some modules cannot simulate changes, and diffs can contain secrets. See [check and diff modes](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_checkmode.html).

## Manage your own machines

- Create a separate folder in the app home for each project. Open it with **File → Open Folder**. Upload trusted files with the Explorer or use Git in the terminal. Review configuration, inventories, roles, plugins and tasks before running them.
- Use the address of a machine you administer. The app has its own network namespace. The name `localhost` refers to the editor container. Most Linux modules also need Python on the managed host.
- Use a dedicated, minimally privileged SSH account. Keep private keys in `~/.ssh` with mode `0600`. Check the server fingerprint independently before accepting it on the first SSH connection. Keep host key checking enabled.
- Start with a single host. In your own project directory, inspect the inventory with `ansible-inventory -i inventory.yml --graph`. Run only playbooks you trust. Use [Ansible Vault](https://docs.ansible.com/projects/ansible/latest/vault_guide/index.html) for secrets and keep the vault password separate.
- Additional collections can go in `~/.ansible/collections`. Some need extra Python or system libraries. The bundled runtime is read-only. For your own Python dependencies use a virtual environment under your home directory.

## Storage and security

The editor has shell access and outbound network connectivity. Anyone admitted to it can read its projects and keys and act on their behalf. Keep the app private. It has no host network, Docker socket, Umbrel Files mount or privileged mode. Both containers run as UID 1000 with a read-only root filesystem, dropped capabilities and privilege escalation disabled. Only the authenticated Umbrel proxy exposes the editor. Its built-in port proxy is disabled.

| App data | Contents |
| --- | --- |
| `data/home/Ansible` | Editable starter project and any files you place there |
| `data/home` | User settings, SSH keys, known hosts, projects and user-installed tools |
| `data/runtime` | Regenerable Python and Ansible installation, excluded from backups |

Back up the home directory securely before uninstalling. Treat backups as sensitive. The example is seeded once. Existing files are preserved on restart. The setup container has no access to the editor home or its password. It checks the Python archive and all Python wheels against SHA-256 hashes before installation. Cached starts reuse the runtime. Restoring to a different architecture rebuilds it. Recreate any architecture-specific user environments separately.

## References

[Ansible package](https://pypi.org/project/ansible/15.1.0/) · [ansible-core](https://pypi.org/project/ansible-core/2.22.1/) · [code-server](https://github.com/coder/code-server/releases/tag/v4.151.0) · [Python distribution](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) · [Ansible community mark](https://github.com/ansible/logos/blob/main/community-marks/Ansible-Community-Mark-Mango.svg)
