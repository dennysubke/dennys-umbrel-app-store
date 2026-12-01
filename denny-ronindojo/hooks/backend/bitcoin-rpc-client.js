/*!
 * SPDX-License-Identifier: AGPL-3.0-only
 * lib/bitcoind_rpc/rpc-client.js
 * Copyright © 2019 – Katana Cryptographic Ltd. All Rights Reserved.
 * Umbrel adaptation (2026-12-01): accept both Bitcoin Core and Bitcoin Knots
 * when the selected provider responds to the Dojo RPC readiness check.
 */

import { RPCClient } from "@dojo-tools/bitcoin-rpc";
import keysFile from "../../keys/index.js";
import network from "../bitcoin/network.js";
import Logger from "../logger.js";
import util from "../util.js";

const keys = keysFile[network.key];

/**
 * @typedef {import('@dojo-tools/bitcoin-rpc').RPCOptions} RPCOptions
 */

/**
 * Wrapper for bitcoind rpc client
 * @param {RPCOptions=} options
 * @returns {RPCClient}
 */
export const createRpcClient = (options = {}) => {
	return new RPCClient({
		host: keys.bitcoind.rpc.host,
		port: keys.bitcoind.rpc.port,
		protocol: "http",
		username: keys.bitcoind.rpc.user,
		password: keys.bitcoind.rpc.pass,
		timeout: 2 * 60 * 1000, // 2 minutes
		...options,
	});
};

/**
 * Check if an error returned by bitcoin-rpc-client
 * is a connection error.
 * @param {string} error - error message
 * @returns {boolean} returns true if message related to a connection error
 */
export const isConnectionError = (error) => {
	if (typeof error !== "string") return false;

	const isTimeoutError = error.includes("connect ETIMEDOUT");
	const isConnRejected = error.includes("Connection Rejected");

	return isTimeoutError || isConnRejected;
};

/**
 * Check if the rpc api is ready to process requests
 * @returns {Promise<void>}
 */
export const waitForBitcoindRpcApi = async () => {
	const client = createRpcClient();
	for (;;) {
		try {
			const info = await client.getnetworkinfo();
			if (Number.isInteger(info?.version) && typeof info.subversion === "string") return;
		} catch {
			// The node may still be starting or loading its block index.
		}
		Logger.info("Bitcoind RPC: waiting for the selected Bitcoin provider.");
		await util.delay(20000);
	}
};
