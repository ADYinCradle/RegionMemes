package dev.beatjap.capture;

import java.util.List;
import net.minecraft.resources.Identifier;
import net.neoforged.neoforge.common.ModConfigSpec;

final class CaptureConfig {
    static final ModConfigSpec SPEC;
    static final ModConfigSpec.BooleanValue ENABLED, PLAYER_KILLS_ONLY;
    static final ModConfigSpec.DoubleValue NORMAL_CHANCE, OFFICER_CHANCE, MIN_DURABILITY, MAX_DURABILITY,
            LOOTING_BONUS, AMMO_CHANCE, SQUAD_ENCHANT_CHANCE, OFFICER_ENCHANT_CHANCE;
    static final ModConfigSpec.ConfigValue<List<? extends String>> NORMAL_GUNS, OFFICER_GUNS, OFFICER_TIERS;
    static final ModConfigSpec.ConfigValue<String> AMMO_ITEM;
    static final ModConfigSpec.IntValue MIN_AMMO, MAX_AMMO;

    static {
        var builder = new ModConfigSpec.Builder();
        ENABLED = builder.define("enabled", true);
        PLAYER_KILLS_ONLY = builder.comment("Require a player attacker or recent player damage.")
                .define("player_kills_only", true);
        NORMAL_CHANCE = builder.defineInRange("normal_chance", 0.08, 0.0, 1.0);
        NORMAL_GUNS = builder.defineListAllowEmpty("normal_guns", List.of("beatjapgun:type_38", "beatjapgun:type_99_rifle"),
                CaptureConfig::isItemId);
        OFFICER_CHANCE = builder.defineInRange("officer_chance", 0.12, 0.0, 1.0);
        OFFICER_GUNS = builder.defineListAllowEmpty("officer_guns", List.of("beatjapgun:type_11_lmg",
                "beatjapgun:type_96_lmg", "beatjapgun:nambu_type14", "beatjapgun:type_100"), CaptureConfig::isItemId);
        OFFICER_TIERS = builder.comment("Soldier tiers: private, squad, company, division.")
                .defineListAllowEmpty("officer_tiers", List.of("company", "division"), value -> value instanceof String);
        MIN_DURABILITY = builder.comment("Minimum remaining durability as a fraction of the maximum.")
                .defineInRange("min_durability", 0.20, 0.0, 1.0);
        MAX_DURABILITY = builder.defineInRange("max_durability", 0.40, 0.0, 1.0);
        LOOTING_BONUS = builder.comment("Additional gun drop chance per level of Looting.")
                .defineInRange("looting_bonus", 0.02, 0.0, 1.0);
        AMMO_CHANCE = builder.comment("Ammo rolls independently of the gun drop.")
                .defineInRange("ammo_chance", 0.30, 0.0, 1.0);
        AMMO_ITEM = builder.define("ammo_item", "beatjapgun:rifle_ammo", CaptureConfig::isItemId);
        MIN_AMMO = builder.defineInRange("min_ammo", 2, 1, 64);
        MAX_AMMO = builder.defineInRange("max_ammo", 6, 1, 64);
        SQUAD_ENCHANT_CHANCE = builder.comment("Chance to enchant a captured squad leader gun outside officer_tiers.")
                .defineInRange("squad_enchant_chance", 0.15, 0.0, 1.0);
        OFFICER_ENCHANT_CHANCE = builder.comment("Chance to enchant a captured officer gun without existing enchantments.")
                .defineInRange("officer_enchant_chance", 0.30, 0.0, 1.0);
        SPEC = builder.build();
    }

    private CaptureConfig() {}

    private static boolean isItemId(Object value) {
        return value instanceof String id && Identifier.tryParse(id) != null;
    }
}
