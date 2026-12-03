# frozen_string_literal: true

# Run inside Discourse's locked database migration, before the forum accepts requests.
state = PluginStore.new("umbrel_discourse")
placeholder = "forumadmin@umbrel.invalid"
mailbox = ENV["UMBREL_ADMIN_EMAIL"].presence
User.transaction do
  if (id = state.get("bootstrap_user_id"))
    # The Umbrel owner can replace the initial placeholder once. Subsequent
    # address and password changes belong to the forum account.
    admin = User.find_by(id: id)
    if mailbox && admin&.admin? && admin.email == placeholder
      admin.update!(email: mailbox)
      admin.activate
    end
  elsif !User.human_users.exists? && SiteSetting.has_login_hint?
    admin = User.create!(
      username: "forumadmin", email: mailbox || placeholder,
      password: ENV.fetch("UMBREL_ADMIN_PASSWORD"), active: true, approved: true
    )
    admin.grant_admin!
    admin.change_trust_level!(1)
    admin.activate
    state.set("bootstrap_user_id", admin.id)
    SiteSetting.invite_only = true
  end
end
