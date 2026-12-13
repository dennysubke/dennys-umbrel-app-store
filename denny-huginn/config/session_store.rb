# Umbrel terminates HTTPS. HSTS would also affect unrelated HTTP apps
# on other ports of the same host.
Rails.application.config.assume_ssl = true
Rails.application.config.ssl_options = { hsts: false }
Rails.application.config.session_store :cookie_store, key: "_denny_huginn_session",
                                       secure: true, httponly: true, same_site: :lax
