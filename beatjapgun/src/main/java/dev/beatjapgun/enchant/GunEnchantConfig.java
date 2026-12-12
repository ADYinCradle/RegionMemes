package dev.beatjapgun.enchant;

import static dev.beatjapgun.enchant.GunEnchantment.*;

import net.minecraft.world.item.ItemStack;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class GunEnchantConfig {
    private static final ModConfigSpec SPEC;
    private static final ModConfigSpec.DoubleValue THROUGH_DAMAGE, RELOAD, FEED, SAVE, STEADY_HANDLING,
            STEADY_DAMAGE, RANGE, DISTANCE, FAR_DAMAGE, VOLUME, FLAK_DISTANCE, FLAK_REDUCTION, FLAK_KNOCKBACK;

    static {
        var builder = new ModConfigSpec.Builder();
        THROUGH_DAMAGE = builder.defineInRange("secondary_target_multiplier", .75, 0.0, 1.0);
        RELOAD = builder.defineInRange("quick_hands_reduction_per_level", .12, 0.0, 1.0);
        FEED = builder.defineInRange("extended_feed_per_level", .25, 0.0, 1.0);
        SAVE = builder.defineInRange("ammo_saver_chance_per_level", .08, 0.0, 1.0);
        STEADY_HANDLING = builder.defineInRange("steady_aim_reduction_per_level", .12, 0.0, 1.0);
        STEADY_DAMAGE = builder.defineInRange("steady_aim_damage_per_level", .06, 0.0, 1.0);
        RANGE = builder.defineInRange("long_shot_range_per_level", .15, 0.0, 1.0);
        DISTANCE = builder.defineInRange("long_shot_distance", 30.0, 0.0, Double.MAX_VALUE);
        FAR_DAMAGE = builder.defineInRange("long_shot_damage_per_level", .08, 0.0, 1.0);
        VOLUME = builder.defineInRange("suppressed_volume", .875, 0.0, 2.0);
        FLAK_DISTANCE = builder.defineInRange("flak_distance", 20.0, 0.0, Double.MAX_VALUE);
        FLAK_REDUCTION = builder.defineInRange("flak_reduction_per_level", .10, 0.0, 1.0);
        FLAK_KNOCKBACK = builder.defineInRange("flak_knockback_multiplier", .5, 0.0, 1.0);
        SPEC = builder.build();
    }

    private GunEnchantConfig() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-enchantments-server.toml");
    }

    private static double value(ModConfigSpec.DoubleValue setting) {
        return SPEC.isLoaded() ? setting.get() : setting.getDefault();
    }

    public static double secondaryDamage() { return value(THROUGH_DAMAGE); }
    public static double reloadMultiplier(ItemStack gun) { return 1 - QUICK_HANDS.level(gun) * value(RELOAD); }
    public static int extraRounds(ItemStack gun, int base) {
        int level = EXTENDED_FEED.level(gun);
        return Math.max(level, (int) Math.ceil(base * level * value(FEED)));
    }
    public static double saveChance(ItemStack gun) { return Math.min(1, AMMO_SAVER.level(gun) * value(SAVE)); }
    public static double steadyMultiplier(ItemStack gun) { return Math.max(0, 1 - STEADY_AIM.level(gun) * value(STEADY_HANDLING)); }
    public static double steadyDamage(ItemStack gun) { return STEADY_AIM.level(gun) * value(STEADY_DAMAGE); }
    public static double rangeMultiplier(ItemStack gun) { return 1 + LONG_SHOT.level(gun) * value(RANGE); }
    public static double longShotDistance() { return value(DISTANCE); }
    public static double longShotDamage(ItemStack gun) { return LONG_SHOT.level(gun) * value(FAR_DAMAGE); }
    public static double suppressedVolume() { return value(VOLUME); }
    static double flakDistance() { return value(FLAK_DISTANCE); }
    static double flakMultiplier(int level) { return Math.max(0, 1 - level * value(FLAK_REDUCTION)); }
    static double flakKnockback() { return value(FLAK_KNOCKBACK); }
}
