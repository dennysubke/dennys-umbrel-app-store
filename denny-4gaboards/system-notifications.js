// 3.3.17 still registers the instance and looks up its public IP when
// SYSTEM_NOTIFICATIONS_DISABLED=true. Skip that startup task on Umbrel.
// Local board activity and in-app mentions are handled separately.
module.exports = { setupSystemNotifications: async () => {} };
