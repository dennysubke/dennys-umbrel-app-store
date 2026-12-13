# Tie initialization to the database, including when the account is renamed
# or removed. Commit the starter agents and this marker together.
User.transaction do
  metadata = User.connection_pool.internal_metadata
  unless metadata["umbrel_huginn_initialized"]
    unless User.exists?
      password = ENV.fetch("SEED_PASSWORD")
      owner = User.new(username: "admin", email: "admin@example.invalid",
                       password: password, password_confirmation: password,
                       invitation_code: User::INVITATION_CODES.first, admin: true)
      owner.save!
      DefaultScenarioImporter.seed(owner)
    end
    metadata["umbrel_huginn_initialized"] = "1"
  end
end
