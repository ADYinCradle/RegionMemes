package dev.beatjapgun.emplaced.suppression;

import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.ModConfigSpec.DoubleValue;
import net.neoforged.neoforge.common.ModConfigSpec.IntValue;

final class SuppressionConfig {
    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();
    static final DoubleValue LIGHT = BUILDER.defineInRange("burst.light_distance", 2.0, 0, 16);
    static final DoubleValue HEAVY = BUILDER.defineInRange("burst.heavy_distance", 1.0, 0, 16);
    static final IntValue WINDOW = BUILDER.defineInRange("burst.window_ticks", 20, 1, 1200);
    static final IntValue PASSES = BUILDER.defineInRange("burst.passes", 3, 1, 100);
    static final DoubleValue EXTRA = BUILDER.defineInRange("blast.extra_distance", 4.0, 0, 32);
    static final IntValue LIGHT_NAUSEA = BUILDER.defineInRange("effects.light_nausea_ticks", 110, 1, 72000);
    static final IntValue HEAVY_NAUSEA = BUILDER.defineInRange("effects.heavy_nausea_ticks", 140, 1, 72000);
    static final IntValue BLINDNESS = BUILDER.defineInRange("effects.blindness_ticks", 26, 1, 72000);
    static final IntValue COOLDOWN = BUILDER.defineInRange("effects.nausea_cooldown_ticks", 200, 0, 72000);
    static final ModConfigSpec.BooleanValue TINNITUS = BUILDER.define("tinnitus.enabled", true);
    static final Ring LIGHT_RING = ring("light", 40, .08, .55);
    static final Ring HEAVY_RING = ring("heavy", 80, .14, .94);
    static final ModConfigSpec SPEC = BUILDER.build();

    record Ring(IntValue ticks, DoubleValue volume, DoubleValue reduction) {}

    private static Ring ring(String grade, int ticks, double volume, double reduction) {
        String key = "tinnitus." + grade + "_";
        return new Ring(BUILDER.defineInRange(key + "ticks", ticks, 4, 200),
                BUILDER.defineInRange(key + "volume", volume, 0, .25),
                BUILDER.defineInRange(key + "reduction", reduction, 0, .98));
    }

    private SuppressionConfig() {}
}
