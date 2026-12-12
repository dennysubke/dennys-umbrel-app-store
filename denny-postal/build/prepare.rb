# frozen_string_literal: true

require "openssl"
require "securerandom"

Dir.chdir(File.dirname(ENV.fetch("POSTAL_CONFIG_FILE_PATH")))
File.umask(0o077)
host = ENV.fetch("POSTAL_SMTP_HOSTNAME")
labels = host.split(".", -1)
abort "Expected a fully qualified SMTP hostname" unless host.size <= 253 && labels.size >= 2 &&
  labels.all? { |s| s.match?(/\A[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\z/i) }

def store(path, data)
  tmp = ".#{path}.#{SecureRandom.hex(6)}"
  File.write(tmp, data)
  File.rename(tmp, path)
end

unless File.exist?("postal.yml")
  store("postal.yml", "version: 2\n# Optional Postal settings, e.g. smtp for management notifications.\n")
end
unless File.exist?("signing.key")
  abort "Restore the original signing.key from backup" if File.exist?(".initialized")
  store("signing.key", OpenSSL::PKey::RSA.new(2048).to_pem)
end
abort "Invalid signing.key" unless OpenSSL::PKey::RSA.new(File.read("signing.key")).private?

# Never replace a certificate or key supplied by the administrator.
if File.exist?("smtp.cert") || File.exist?("smtp.key")
  cert = OpenSSL::X509::Certificate.new(File.read("smtp.cert"))
  key = OpenSSL::PKey.read(File.read("smtp.key"))
  abort "SMTP key does not match the certificate" unless cert.check_private_key(key)
  abort "SMTP certificate does not cover #{host}" unless OpenSSL::SSL.verify_certificate_identity(cert, host)
  abort "SMTP certificate is not valid now" unless Time.now.between?(cert.not_before, cert.not_after)
  exit
end

key_path = "local.key"
cert_path = "local.cert"
store(key_path, OpenSSL::PKey::RSA.new(2048).to_pem) unless File.exist?(key_path)
key = OpenSSL::PKey::RSA.new(File.read(key_path))
if File.exist?(cert_path)
  old = OpenSSL::X509::Certificate.new(File.read(cert_path))
  exit if old.check_private_key(key) && old.not_after > Time.now + 30 * 86400 &&
          OpenSSL::SSL.verify_certificate_identity(old, host)
end

cert = OpenSSL::X509::Certificate.new
cert.version = 2
cert.serial = SecureRandom.random_number(2**128) + 1
cert.subject = cert.issuer = OpenSSL::X509::Name.new([["CN", host[0, 64]]])
cert.public_key = key.public_key
cert.not_before = Time.now - 300
cert.not_after = Time.now + 365 * 86400
extensions = OpenSSL::X509::ExtensionFactory.new
cert.add_extension(extensions.create_extension("basicConstraints", "CA:FALSE", true))
cert.add_extension(extensions.create_extension("subjectAltName", "DNS:#{host}"))
cert.add_extension(extensions.create_extension("extendedKeyUsage", "serverAuth"))
cert.sign(key, OpenSSL::Digest.new("SHA256"))
store(cert_path, cert.to_pem)
