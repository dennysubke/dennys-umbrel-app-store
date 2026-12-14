package bisq.network.p2p.network;

import bisq.network.tor.BridgeConfig;
import bisq.network.tor.TorSandboxConfig;
import bisq.network.tor.TorService;
import bisq.network.tor.TorTransportConfig;
import bisq.network.tor.controller.exceptions.TorBootstrapFailedException;
import java.nio.file.Files;
import java.util.List;
import java.util.Map;
import java.util.Set;

// Exercise the bundled Tor in a new container without network access.
// As in Bisq's LocalEmbeddedTorStartTest, only the bootstrap timeout is expected.
public class TorSmoke {
    public static void main(String[] args) throws Exception {
        var dir = Files.createTempDirectory("bisq-tor");
        var sandbox = new TorSandboxConfig(true, true, false, 1, "bisq1", "");
        var bridge = BridgeConfig.custom(List.of("192.0.2.1:1 0123456789ABCDEF0123456789ABCDEF01234567"));
        var config = new TorTransportConfig(dir, 4000, 1000, false, Set.of(), Map.of(), false, bridge, sandbox);
        var tor = new TorService(config, new BisqTorPlatformServices());
        try {
            tor.initialize().join();
            throw new AssertionError("Unexpected network access");
        } catch (RuntimeException error) {
            Throwable cause = error;
            while (cause.getCause() != null) cause = cause.getCause();
            if (!(cause instanceof TorBootstrapFailedException) || !tor.getSandboxStatus().isSandboxed()) {
                throw error;
            }
            System.out.println("Sandboxed Tor started and reached bootstrap offline.");
        } finally {
            tor.shutdown().join();
        }
    }
}
