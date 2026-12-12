# frozen_string_literal: true

require File.expand_path("config/environment")
marker = File.join(File.dirname(Postal.config_file_path), ".initialized")
unless File.exist?(marker)
  if !User.exists?
    User.create!(admin: true, first_name: "Postal", last_name: "Admin",
                 email_address: "admin@postal.local", email_verified_at: Time.now.utc,
                 password: ENV.fetch("INITIAL_ADMIN_PASSWORD"))
  end
  File.write(marker, "1\n")
end
