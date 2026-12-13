import type { ConfigSchema } from "./config.d";

const teamMode = process.env.SUROI_MODE;
if (teamMode !== "solo" && teamMode !== "duo" && teamMode !== "squad") {
    throw new Error("Set SUROI_MODE to solo, duo or squad.");
}

// No upstream demonstration roles, remote API, or developer access.
export const Config: ConfigSchema = {
    $schema: "config.schema.json",
    hostname: "0.0.0.0",
    port: 8000,
    teamMode,
    map: "normal",
    spawn: { mode: "default" },
    minTeamsToStart: 2,
    maxPlayersPerGame: 32,
    maxGames: 2,
    maxCustomTeams: 32,
    mapScaleRanges: [
        { minPlayers: 0, maxPlayers: 8, scale: 0.75, maxMajorBuildings: 4 },
        { minPlayers: 9, maxPlayers: 16, scale: 0.875, maxMajorBuildings: 6 }
    ]
};
