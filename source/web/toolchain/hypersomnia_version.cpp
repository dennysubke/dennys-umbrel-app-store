/*
	timestamp: [disabled]
	argc: 4
	argv: 
		/build/prebuilt-version/version_file_generator
		/usr/bin/git
		/src/hypersomnia/src/hypersomnia_version.cpp.in
		/build/web/generators_output/generated/hypersomnia_version.cpp
*/

#include "hypersomnia_version.h"

#if WAS_VERSION_GENERATOR_BUILT
#include "augs/string/typesafe_sprintf.h"
#include "game/cosmos/entity_id.h"
#include "augs/string/typesafe_sscanf.h"

hypersomnia_version::hypersomnia_version() :
	commit_tag("4.5.0"),
	commit_message("CHANGELOG 4.5.0: the space station tutorial's lines - calm ambient music; nebulae, stars and planets."),
	commit_date("Thu Nov 12 02:55:19 2026"),
	commit_hash("6388105856a7d93d1b322f137c3a8a65bea76277"),
	working_tree_changes({
		"CMakeLists.txt",
		"src/application/network/client_adapter.h",
		"src/application/network/network_adapters.cpp",
		"src/application/setups/client/client_setup.cpp",
	})
{
}

std::string hypersomnia_version::get_summary() const {
	return typesafe_sprintf(
		"Hypersomnia version %x\n"
		"Build date: %x\n"
		"Commit message:\n%x\n",
		get_version_string(),
		commit_date,
		commit_message.size() < 30 ? commit_message : commit_message.substr(0, 30) + "(...)"
	);
}

std::string hypersomnia_version::get_version_string() const {
	return commit_tag;
}

#else

hypersomnia_version::hypersomnia_version() :
	commit_tag(""),
	commit_message("Unknown"),
	commit_date("Unknown"),
	commit_hash("Unknown"),
	working_tree_changes({})
{
}

std::string hypersomnia_version::get_summary() const {
	return "Unknown revision.\nVersion file generator was excluded from build.\n";
}

std::string hypersomnia_version::get_version_string() const {
	return "unknown";
}

#endif
