package dev.beatjapgun.power.io;

import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class DirectTransferConfig {
    private static final ModConfigSpec SPEC;
    static final ModConfigSpec.IntValue INTERVAL, RETRY, BATCH;

    static {
        var builder = new ModConfigSpec.Builder();
        INTERVAL = builder.defineInRange("interval_ticks", 10, 1, 1200);
        RETRY = builder.comment("Push interval after two consecutive failures, at least interval_ticks.")
                .defineInRange("blocked_ticks", 40, 1, 1200);
        BATCH = builder.defineInRange("batch_limit", 64, 1, 64);
        SPEC = builder.build();
    }

    private DirectTransferConfig() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-io-server.toml");
    }
}
