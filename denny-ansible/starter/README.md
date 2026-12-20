# Ansible on Umbrel

Build a Markdown directory for a home lab. The only host in this project is the **app container**. The three example addresses are text and Ansible never connects to them.

## Try the included playbook

1. Open `inventory.yml` and edit the example services. Save your changes.
2. Open `site.yml` to see how Ansible checks each entry and renders the table.
3. Choose **Terminal → Run Task** and select **Ansible: Preview changes**. The green lines show what Ansible would write.
4. Choose **Ansible: Build local directory**. Open `SERVICES.md` and select **Open Preview**.
5. Run the same task again. With no edits, the recap should show `changed=0`.

## Use the terminal

Choose **Terminal → New Terminal**. Run these commands one at a time in the Ansible folder.

```bash
ansible-inventory --graph
ansible-playbook site.yml --syntax-check
ansible-playbook site.yml --check --diff
ansible-playbook site.yml
```

## Bring your own project

Keep this example intact by creating a separate folder under `~/Ansible`. Open the project with **File → Open Folder**. Review its configuration, roles, plugins and tasks before trusting it. Use a dedicated SSH key and verify the host fingerprint before the first connection. Keep secrets out of playbook files, diffs and source control.

[Ansible documentation](https://docs.ansible.com/projects/ansible/latest/) · [Umbrel setup guide](https://github.com/dennysubke/dennys-umbrel-app-store/tree/master/denny-ansible)
