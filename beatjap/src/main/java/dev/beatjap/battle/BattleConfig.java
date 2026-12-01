package dev.beatjap.battle;

import net.neoforged.neoforge.common.ModConfigSpec;

public final class BattleConfig {
    static final int MAX_FORCE = 48;
    static final ModConfigSpec SPEC;
    static final ModConfigSpec.BooleanValue ENABLED;
    static final ModConfigSpec.BooleanValue VANILLA_RAIDS;
    static final ModConfigSpec.BooleanValue VANILLA_PATROLS;
    static final ModConfigSpec.IntValue FIRST_DAY;
    static final ModConfigSpec.DoubleValue DAILY_CHANCE;
    static final ModConfigSpec.IntValue COOLDOWN_DAYS;
    static final ModConfigSpec.IntValue TIMEOUT_MINUTES;
    static final ModConfigSpec.IntValue WAVE_INTERVAL_SECONDS;
    static final ModConfigSpec.IntValue SMALL_THRESHOLD;
    static final ModConfigSpec.IntValue LARGE_THRESHOLD;
    static final ModConfigSpec.IntValue SMALL_FORCE;
    static final ModConfigSpec.IntValue MEDIUM_FORCE;
    static final ModConfigSpec.IntValue LARGE_FORCE;
    static final ModConfigSpec.DoubleValue MEDIUM_SCORE;
    static final ModConfigSpec.DoubleValue LARGE_SCORE;
    static final ModConfigSpec.DoubleValue DAY_WEIGHT;
    static final ModConfigSpec.DoubleValue ARMOR_WEIGHT;
    static final ModConfigSpec.DoubleValue MARKER_WEIGHT;

    static {
        var builder = new ModConfigSpec.Builder();
        ENABLED = builder.define("enabled", true);
        VANILLA_RAIDS = builder.comment("Allow vanilla raids if their vanilla checks also pass.")
                .define("allow_vanilla_raids", false);
        VANILLA_PATROLS = builder.comment("Allow vanilla illager patrols if their vanilla checks also pass.")
                .define("allow_vanilla_patrols", false);
        FIRST_DAY = builder.comment("First eligible Overworld day. A new world starts on day 1.")
                .defineInRange("first_day", 5, 1, Integer.MAX_VALUE);
        DAILY_CHANCE = builder.comment("Once per eligible player per day. Default mean: one successful roll per five days.")
                .defineInRange("daily_chance", 0.20, 0.0, 1.0);
        COOLDOWN_DAYS = builder.comment("Overworld days between starts in the same 4-by-4 chunk cell.")
                .defineInRange("site_cooldown_days", 3, 0, Integer.MAX_VALUE);
        TIMEOUT_MINUTES = builder.comment("Game ticks at 20 TPS. The time spent with the server stopped does not count.")
                .defineInRange("timeout_minutes", 15, 1, 120);
        WAVE_INTERVAL_SECONDS = builder.defineInRange("wave_interval_seconds", 30, 1, 120);
        SMALL_THRESHOLD = builder.comment("Maximum force for the Skirmish suffix.")
                .defineInRange("small_name_threshold", 8, 1, MAX_FORCE);
        LARGE_THRESHOLD = builder.comment("Maximum force for the Battle suffix. At least the small threshold.")
                .defineInRange("large_name_threshold", 20, 1, MAX_FORCE);
        builder.push("development");
        SMALL_FORCE = builder.defineInRange("small_force", 6, 1, MAX_FORCE);
        MEDIUM_FORCE = builder.defineInRange("medium_force", 14, 1, MAX_FORCE);
        LARGE_FORCE = builder.comment("Force sizes are clamped to at least the previous tier's size.")
                .defineInRange("large_force", 26, 1, MAX_FORCE);
        MEDIUM_SCORE = builder.defineInRange("medium_score", 24.0, 0.0, 1_000_000.0);
        LARGE_SCORE = builder.comment("Minimum score for the large force. At least the medium score.")
                .defineInRange("large_score", 55.0, 0.0, 1_000_000.0);
        DAY_WEIGHT = builder.defineInRange("day_weight", 0.75, 0.0, 1_000_000.0);
        ARMOR_WEIGHT = builder.defineInRange("armor_weight", 0.8, 0.0, 1_000_000.0);
        MARKER_WEIGHT = builder.comment("Points per sampled development marker within 48 blocks.")
                .defineInRange("marker_weight", 2.0, 0.0, 1_000_000.0);
        builder.pop();
        SPEC = builder.build();
    }

    private BattleConfig() {}

    public static boolean allowsVanillaRaids() {
        return SPEC.isLoaded() && VANILLA_RAIDS.get();
    }

    public static boolean allowsVanillaPatrols() {
        return SPEC.isLoaded() && VANILLA_PATROLS.get();
    }

    static int force(double score) {
        int small = SMALL_FORCE.get();
        int medium = Math.max(small, MEDIUM_FORCE.get());
        if (score >= Math.max(MEDIUM_SCORE.get(), LARGE_SCORE.get())) {
            return Math.max(medium, LARGE_FORCE.get());
        }
        return score >= MEDIUM_SCORE.get() ? medium : small;
    }
}
