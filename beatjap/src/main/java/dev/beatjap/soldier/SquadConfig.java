package dev.beatjap.soldier;

import net.neoforged.neoforge.common.ModConfigSpec;

final class SquadConfig {
    static final int MIN_MEMBERS = 3;
    static final int MAX_MEMBERS = 16;
    static final ModConfigSpec SPEC;
    static final ModConfigSpec.BooleanValue ENABLED;
    static final ModConfigSpec.IntValue CHECK_INTERVAL;
    static final ModConfigSpec.DoubleValue SPAWN_CHANCE;
    static final ModConfigSpec.IntValue FIRST_DAY;
    static final ModConfigSpec.IntValue MIN_DISTANCE;
    static final ModConfigSpec.IntValue MAX_DISTANCE;
    static final ModConfigSpec.IntValue MIN_SIZE;
    static final ModConfigSpec.IntValue MAX_SIZE;
    static final ModConfigSpec.IntValue PLAYER_CAP;
    static final ModConfigSpec.IntValue SERVER_CAP;
    static final ModConfigSpec.IntValue DESPAWN_DISTANCE;
    static final ModConfigSpec.DoubleValue FAKE_PASS_DETECTION_CHANCE;
    static final ModConfigSpec.IntValue FAKE_PASS_COOLDOWN_TICKS;
    static final ModConfigSpec.BooleanValue FAKE_PASS_CONFISCATE;

    static {
        var builder = new ModConfigSpec.Builder();
        ENABLED = builder.comment("Enable Japanese patrol spawning.").define("enabled", true);
        CHECK_INTERVAL = builder.comment("Ticks between rolls per player. 2400 ticks = 2 minutes at 20 TPS.")
                .defineInRange("check_interval_ticks", 2400, 20, Integer.MAX_VALUE);
        SPAWN_CHANCE = builder.comment("Default mean: 2 minutes / 0.08 = 25 minutes per player between successful rolls.",
                        "Terrain, chunk availability and population caps can make actual encounters less frequent.")
                .defineInRange("spawn_chance", 0.08, 0.0, 1.0);
        FIRST_DAY = builder.comment("First eligible Overworld day. A new world starts on day 1.")
                .defineInRange("first_day", 4, 1, Integer.MAX_VALUE);
        MIN_DISTANCE = builder.defineInRange("min_spawn_distance", 64, 16, 512);
        MAX_DISTANCE = builder.defineInRange("max_spawn_distance", 112, 16, 512);
        MIN_SIZE = builder.defineInRange("min_squad_size", 3, MIN_MEMBERS, MAX_MEMBERS);
        MAX_SIZE = builder.defineInRange("max_squad_size", 5, MIN_MEMBERS, MAX_MEMBERS);
        PLAYER_CAP = builder.comment("Maximum loaded squads within the despawn radius of each player at spawn time.")
                .defineInRange("max_squads_per_player", 1, 0, 64);
        SERVER_CAP = builder.comment("Maximum loaded squads across all dimensions at spawn time.")
                .defineInRange("max_squads_server", 8, 0, 256);
        DESPAWN_DISTANCE = builder.comment("Block distance from all active players at which unnamed members despawn.")
                .defineInRange("despawn_distance", 128, 16, 1024);
        FAKE_PASS_DETECTION_CHANCE = builder.comment("Chance that a Japanese patrol sees through a fake pass per encounter.")
                .defineInRange("fake_pass_detection_chance", 0.30, 0.0, 1.0);
        FAKE_PASS_COOLDOWN_TICKS = builder.comment("Minimum ticks between checks by the same patrol for one player. 6000 ticks = 5 minutes.")
                .defineInRange("fake_pass_cooldown_ticks", 6000, 1, Integer.MAX_VALUE);
        FAKE_PASS_CONFISCATE = builder.comment("Remove one carried fake pass when a patrol sees through it.")
                .define("fake_pass_confiscate", false);
        SPEC = builder.build();
    }

    private SquadConfig() {}
}
