package dev.beatjapgun.melee;

import dev.beatjapgun.industry.MaterialTier;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.ModConfigSpec.DoubleValue;
import net.neoforged.neoforge.common.ModConfigSpec.IntValue;

public final class MeleeConfig {
    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();
    static final Stats DADAO = stats("dadao", 19.5, 1.2, 3);
    static final Stats TYPE95 = stats("type95_saber", 16.5, 1.6, 3);
    static final Stats RED_TASSEL = stats("red_tassel_spear", 17, 1.05, 4.5);
    static final Stats BAMBOO = stats("bamboo_spear", 15, 1.54, 4.5);
    public static final Stats BAYONET = stats("bayonet", 16.5, 1.5, 3);
    static final Stats TYPE98 = stats("type98_officer_sword", 18, 1.6, 3);
    static final Stats HUANGPU = stats("huangpu_sword", 15, 1.8, 2.5);
    static final Stats XUEFENG = stats("xuefeng_saber", 17.5, 1.3, 3.5);
    static final Stats SHOVEL = stats("sapper_shovel", 15.5, 1.3, 3);
    static final Stats POLE = stats("carrying_pole", 15, 1.2, 3.5);
    static final Stats HOOK = stats("qiongya_hook", 16, 1.5, 2.75);
    static final Stats CROWBAR = stats("railway_crowbar", 18, .9, 3);
    static final Stats BATON = stats("police_baton", 15, 1.7, 2.5);

    private static final DoubleValue GOLD = bonus("gold", .5), DIAMOND = bonus("diamond", 1.5),
            NETHERITE = bonus("netherite", 2), STAR = bonus("star", 3);
    static final IntValue GOLD_ENCHANTABILITY = BUILDER.defineInRange("upgrade.gold_enchantability", 22, 1, 255);
    static final IntValue REPAIR_TICKS = BUILDER.defineInRange("type98_officer_sword.star_repair_ticks", 160, 1, 72000);
    static final DoubleValue OFFICER_CHANCE = BUILDER.defineInRange("type98_officer_sword.drop_chance", .12, 0, 1);
    static final DoubleValue POLICE_CHANCE = BUILDER.defineInRange("police_baton.drop_chance", .25, 0, 1);
    static final DoubleValue SPEAR_MIN = BUILDER.defineInRange("spear.min_reach", 2.0, 0, 4.5);
    static final DoubleValue KNOCKBACK = BUILDER.defineInRange("pole_and_baton.knockback", 1.0, 0, 5);
    static final DoubleValue HOOK_SPEED = BUILDER.defineInRange("qiongya_hook.mining_speed", 15.0, 1, 100);
    static final DoubleValue CROWBAR_SPEED = BUILDER.defineInRange("railway_crowbar.mining_speed", 12.0, 1, 100);
    private static final DoubleValue GOLD_SPEED = BUILDER.defineInRange("bayonet.gold_speed_multiplier", 1.1, 1, 2);
    private static final IntValue STAR_KNOCKBACK = BUILDER.defineInRange("bayonet.star_knockback", 1, 0, 5);
    private static final DoubleValue SHIELD_SECONDS = BUILDER.defineInRange("bayonet.star_disable_seconds", 5.0, 0, 60);
    private static final ModConfigSpec SPEC = BUILDER.build();

    private MeleeConfig() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-melee-server.toml");
    }

    private static Stats stats(String id, double damage, double speed, double reach) {
        BUILDER.push(id);
        var stats = new Stats(id, BUILDER.comment("Full hit including the player's base attack damage.")
                .defineInRange("damage", damage, 1, 2048),
                BUILDER.defineInRange("attack_speed", speed, .1, 20),
                BUILDER.defineInRange("reach", reach, .5, 62));
        BUILDER.pop();
        return stats;
    }

    private static DoubleValue bonus(String id, double amount) {
        return BUILDER.defineInRange("upgrade." + id + "_damage", amount, 0, 2048);
    }

    static double value(DoubleValue setting) {
        return SPEC.isLoaded() ? setting.get() : setting.getDefault();
    }

    public record Stats(String id, DoubleValue base, DoubleValue attacks, DoubleValue distance) {
        public double damage(MaterialTier tier) {
            return value(base) + switch (tier) {
                case FACTORY -> 0;
                case GOLD -> value(GOLD);
                case DIAMOND -> value(DIAMOND);
                case NETHERITE -> value(NETHERITE);
                case STAR -> value(STAR);
                case COMPRESSED_GOLD -> throw new IllegalArgumentException("Gun-only tier");
            };
        }

        public double speed() { return value(attacks); }
        public double reach() { return value(distance); }
    }

    public static double goldSpeed() { return value(GOLD_SPEED); }
    public static int starKnockback() { return SPEC.isLoaded() ? STAR_KNOCKBACK.get() : STAR_KNOCKBACK.getDefault(); }
    public static float shieldSeconds() { return (float) value(SHIELD_SECONDS); }
}
