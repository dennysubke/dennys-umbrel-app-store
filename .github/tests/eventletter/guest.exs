alias Keila.{Contacts, Polls, Repo}

Application.load(:keila)
{:ok, path, _} = Ecto.Migrator.with_repo(Repo, fn _ ->
  poll = Repo.one!(Polls.Poll)
  {:ok, contact} = Contacts.create_contact(poll.project_id, %{"email" => "guest@example.org"})
  {:ok, 1} = Polls.add_participants(poll, [contact.id])
  {:ok, opened} = Polls.open_poll(poll)
  [guest] = Polls.get_poll_participants(opened)
  "/p/#{guest.id}/#{guest.link_version}/" <>
    Polls.answer_link_hmac(guest.id, guest.link_version)
end)
IO.puts(path)
