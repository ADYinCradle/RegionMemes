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
    static final ModConfigSpec SPEC = BUILDER.build();

    private SuppressionConfig() {}
}
