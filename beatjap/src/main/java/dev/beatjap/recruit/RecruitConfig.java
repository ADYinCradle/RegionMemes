package dev.beatjap.recruit;

import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.common.ModConfigSpec;
import org.jspecify.annotations.Nullable;

final class RecruitConfig {
    static final ModConfigSpec SPEC;
    static final ModConfigSpec.ConfigValue<List<? extends String>> SELECTABLE_FACTIONS;
    static final ModConfigSpec.IntValue RECRUIT_COST;
    static final ModConfigSpec.IntValue PROMOTION_COST;
    static final ModConfigSpec.BooleanValue REQUIRE_ADULT;
    static final ModConfigSpec.BooleanValue REQUIRE_UNEMPLOYED;
    static final ModConfigSpec.ConfigValue<List<? extends String>> BLOCKED_PROFESSIONS;
    static final ModConfigSpec.BooleanValue REQUIRE_BELL;
    static final ModConfigSpec.IntValue BELL_RADIUS;
    static final ModConfigSpec.BooleanValue ENFORCE_LIMIT;
    static final ModConfigSpec.IntValue TELEPORT_DISTANCE;
    static final Map<SoldierTier, ModConfigSpec.IntValue> KILL_WEIGHTS = new EnumMap<>(SoldierTier.class);
    private static final Map<SoldierTier, Rank> RANKS = new EnumMap<>(SoldierTier.class);

    static {
        var builder = new ModConfigSpec.Builder();
        SELECTABLE_FACTIONS = builder.comment("Factions offered on first recruitment. Operators may assign any faction.")
                .defineListAllowEmpty("selectable_factions", List.of("guo", "gong"),
                        value -> value instanceof String name && SoldierFaction.CODEC.byName(name) != null);
        RECRUIT_COST = builder.defineInRange("recruit_cost_emeralds", 3, 0, Integer.MAX_VALUE);
        PROMOTION_COST = builder.defineInRange("promotion_cost_emeralds", 3, 0, Integer.MAX_VALUE);
        REQUIRE_ADULT = builder.define("require_adult", true);
        REQUIRE_UNEMPLOYED = builder.define("require_unemployed", true);
        BLOCKED_PROFESSIONS = builder.comment("Additional excluded villager professions, by registry ID.")
                .defineListAllowEmpty("blocked_professions", List.<String>of(),
                        value -> value instanceof String id && Identifier.tryParse(id) != null);
        REQUIRE_BELL = builder.define("require_bell", true);
        BELL_RADIUS = builder.defineInRange("bell_radius", 48, 1, 128);
        ENFORCE_LIMIT = builder.define("enforce_troop_limit", true);
        TELEPORT_DISTANCE = builder.defineInRange("follow_teleport_distance", 24, 8, 128);

        builder.push("kill_weights");
        defineWeight(builder, SoldierTier.PRIVATE, 1);
        defineWeight(builder, SoldierTier.SQUAD, 2);
        defineWeight(builder, SoldierTier.COMPANY, 5);
        defineWeight(builder, SoldierTier.DIVISION, 10);
        builder.pop();

        builder.push("ranks");
        defineRank(builder, SoldierTier.PRIVATE, 0, SoldierTier.PRIVATE, 2);
        defineRank(builder, SoldierTier.SQUAD, 30, SoldierTier.PRIVATE, 5);
        defineRank(builder, SoldierTier.COMPANY, 150, SoldierTier.SQUAD, 10);
        defineRank(builder, SoldierTier.DIVISION, 600, SoldierTier.COMPANY, 20);
        builder.pop();
        SPEC = builder.build();
    }

    private RecruitConfig() {}

    private static void defineWeight(ModConfigSpec.Builder builder, SoldierTier tier, int weight) {
        KILL_WEIGHTS.put(tier, builder.defineInRange(tier.getSerializedName(), weight, 0, Integer.MAX_VALUE));
    }

    private static void defineRank(ModConfigSpec.Builder builder, SoldierTier tier, int threshold, SoldierTier maxTier, int limit) {
        String name = tier.getSerializedName();
        builder.push(name);
        var minimum = builder.defineInRange("threshold", threshold, 0, Integer.MAX_VALUE);
        var highestUnit = builder.define("max_unit_tier", maxTier.getSerializedName(),
                value -> value instanceof String id && SoldierTier.CODEC.byName(id) != null);
        var troopLimit = builder.defineInRange("troop_limit", limit, 0, Integer.MAX_VALUE);
        Map<SoldierFaction, ModConfigSpec.ConfigValue<String>> names = new EnumMap<>(SoldierFaction.class);
        builder.comment("Rank names may be translation keys or literal text.").push("names");
        for (var faction : SoldierFaction.values()) {
            String side = faction.getSerializedName();
            names.put(faction, builder.define(side, "recruit.beatjap.rank." + side + "." + name));
        }
        builder.pop(2);
        RANKS.put(tier, new Rank(tier, minimum, highestUnit, troopLimit, names));
    }

    static @Nullable Rank rank(int score) {
        var ranks = SoldierTier.values();
        for (int i = ranks.length - 1; i >= 0; i--) {
            Rank rank = RANKS.get(ranks[i]);
            if (score >= rank.threshold().get()) {
                return rank;
            }
        }
        return null;
    }

    record Rank(SoldierTier tier, ModConfigSpec.IntValue threshold, ModConfigSpec.ConfigValue<String> maxTier,
                ModConfigSpec.IntValue limit, Map<SoldierFaction, ModConfigSpec.ConfigValue<String>> names) {
        boolean allows(SoldierTier unit) {
            return unit.ordinal() <= SoldierTier.CODEC.byName(maxTier.get()).ordinal();
        }
    }
}
