package dev.beatjapgun.particle;

import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.ModConfigSpec.IntValue;

public final class FireParticleConfig {
    record Counts(IntValue flash, IntValue smoke, IntValue dust) {}

    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();
    static final Counts HANDHELD = counts("handheld", 4, 1, 2);
    static final Counts MOUNTED = counts("mounted", 5, 1, 3);
    static final Counts MORTAR = counts("mortar", 16, 8, 24);
    private static final ModConfigSpec SPEC = BUILDER.build();

    private FireParticleConfig() {}

    private static Counts counts(String group, int flash, int smoke, int dust) {
        BUILDER.comment("Per-shot counts for flash, muzzle smoke and block-hit dust. Set a count to 0 to disable that effect.",
                "Smoke along an arc is extra and only appears when smoke is above 0.",
                "Client particle settings apply. Hit sparks and vanilla explosion clouds are separate.").push(group);
        var counts = new Counts(BUILDER.defineInRange("flash", flash, 0, 24),
                BUILDER.defineInRange("smoke", smoke, 0, 12), BUILDER.defineInRange("dust", dust, 0, 48));
        BUILDER.pop();
        return counts;
    }

    public static void register(ModContainer container) {
        FireParticles.TYPES.register(container.getEventBus());
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-particles-server.toml");
    }
}
