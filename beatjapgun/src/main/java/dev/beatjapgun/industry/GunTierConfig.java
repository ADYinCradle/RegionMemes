package dev.beatjapgun.industry;

import dev.beatjapgun.armory.WeaponBody;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class GunTierConfig {
    private static final ModConfigSpec SPEC;
    public static final ModConfigSpec.DoubleValue BODY_DAMAGE_CAP;
    private static final DamageBonus GOLD, COMPRESSED_GOLD, DIAMOND, NETHERITE, STAR;

    static {
        var builder = new ModConfigSpec.Builder();
        BODY_DAMAGE_CAP = builder.comment("Maximum torso damage before the portrait bonus and hit modifiers.")
                .defineInRange("body_damage_cap", 19.0, 0.0, Float.MAX_VALUE);
        GOLD = defineBonus(builder, MaterialTier.GOLD, .5, .25);
        COMPRESSED_GOLD = defineBonus(builder, MaterialTier.COMPRESSED_GOLD, 1.5, .75);
        DIAMOND = defineBonus(builder, MaterialTier.DIAMOND, 1.0, .5);
        NETHERITE = defineBonus(builder, MaterialTier.NETHERITE, 2.0, 1.0);
        STAR = defineBonus(builder, MaterialTier.STAR, 3.0, 1.5);
        SPEC = builder.build();
    }

    private GunTierConfig() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SPEC, "beatjapgun-tiers-server.toml");
    }

    private record DamageBonus(ModConfigSpec.DoubleValue rifle, ModConfigSpec.DoubleValue pistol) {
        double forType(WeaponBody.GunType type) {
            return value(switch (type) {
                case BOLT_ACTION_RIFLE, LIGHT_MACHINE_GUN -> rifle;
                case PISTOL, SUBMACHINE_GUN -> pistol;
            });
        }
    }

    private static DamageBonus defineBonus(ModConfigSpec.Builder builder, MaterialTier tier, double rifle, double pistol) {
        builder.push(tier.getSerializedName());
        var bonus = new DamageBonus(
                builder.comment("Added torso damage for bolt-action rifles and light machine guns.")
                        .defineInRange("rifle_damage_bonus", rifle, 0.0, Float.MAX_VALUE),
                builder.comment("Added torso damage for pistols and submachine guns.")
                        .defineInRange("pistol_damage_bonus", pistol, 0.0, Float.MAX_VALUE));
        builder.pop();
        return bonus;
    }

    private static double value(ModConfigSpec.DoubleValue setting) {
        return SPEC.isLoaded() ? setting.get() : setting.getDefault();
    }

    static double bodyDamageCap() { return value(BODY_DAMAGE_CAP); }

    static double damageBonus(MaterialTier tier, WeaponBody.GunType type) {
        return switch (tier) {
            case FACTORY -> 0;
            case GOLD -> GOLD.forType(type);
            case COMPRESSED_GOLD -> COMPRESSED_GOLD.forType(type);
            case DIAMOND -> DIAMOND.forType(type);
            case NETHERITE -> NETHERITE.forType(type);
            case STAR -> STAR.forType(type);
        };
    }
}
