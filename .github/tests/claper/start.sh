set -eu
umask 077
export RELEASE_COOKIE="$SECRET_KEY_BASE"
export RELEASE_TMP=/tmp
export DATABASE_URL="postgres://claper:${CLAPER_PASSWORD}@db:5432/claper"
unset CLAPER_PASSWORD
/app/bin/claper eval '
IO.puts("stage-migrating")
Claper.Release.migrate()
IO.puts("stage-seeding")
{:ok, :ready, _} = Ecto.Migrator.with_repo(Claper.Repo, fn repo ->
  file = Application.app_dir(:claper, "priv/repo/seeds.exs")
  [before_admin, rest] = String.split(File.read!(file), "# Create default admin user if no users exist")
  [_, settings] = String.split(rest, "# Seed global settings defaults")
  Code.eval_string(before_admin, [], file: file)
  alias Claper.Accounts
  if repo.aggregate(Accounts.User, :count, :id) == 0 do
    role = repo.get_by!(Accounts.Role, name: "admin")
    {:ok, owner} = Accounts.register_user(%{role_id: role.id, email: "owner@example.invalid", first_name: "Studio", last_name: "Host", password: System.fetch_env!("INITIAL_PASSWORD"), confirmed_at: NaiveDateTime.utc_now() |> NaiveDateTime.truncate(:second)})
    true = repo.get!(Accounts.User, owner.id).role_id == role.id
  end
  IO.puts("stage-settings")
  Code.eval_string(settings, [], file: file)
  :ready
end)
' >/tmp/bootstrap.log 2>&1 || { grep -oE 'stage-[a-z]+|[a-z_]+\.exs?:[0-9]+|[A-Za-z.]+(Exception|Error)|permission denied|eacces|failed|not found' /tmp/bootstrap.log || true; echo 'Claper database setup failed' >&2; exit 1; }
rm -f /tmp/bootstrap.log
unset INITIAL_PASSWORD
exec /app/bin/claper start
