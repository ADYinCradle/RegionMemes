package dev.beatjapgun.industry;

import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.WeaponBody;
import java.util.EnumMap;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.ModConfigSpec;

public final class GunTierConfig {
    private static final ModConfigSpec SPEC;
    public static final ModConfigSpec.DoubleValue BODY_DAMAGE_CAP;
    private static final EnumMap<WeaponBody, ModConfigSpec.DoubleValue> BASE_DAMAGE = new EnumMap<>(WeaponBody.class);
    private static final DamageBonus FACTORY, GOLD, COMPRESSED_GOLD, DIAMOND, NETHERITE, STAR;
    private static final EnumMap<PlateTier, PlateStats> PLATES = new EnumMap<>(PlateTier.class);
    private static final ModConfigSpec.DoubleValue ARMOR_SCALE, ARMOR_CAP, PIERCE_ARMOR, PIERCE_PLATE,
            ARROW_SHARE, EXPLOSION_SHARE, MELEE_SHARE, OFFICER_CHANCE, PLATE_DROP, BROKEN_DROP;

    static {
        var builder = new ModConfigSpec.Builder();
        BODY_DAMAGE_CAP = builder.comment("Maximum torso damage before the portrait bonus and hit modifiers.")
                .defineInRange("body_damage_cap", 37.0, 0.0, Float.MAX_VALUE);
        builder.push("base_damage");
        for (var body : WeaponBody.values())
            BASE_DAMAGE.put(body, builder.defineInRange(body.id(), (double) body.damage, 0.0, Float.MAX_VALUE));
        builder.pop();
        FACTORY = defineBonus(builder, MaterialTier.FACTORY, 0, 0);
        GOLD = defineBonus(builder, MaterialTier.GOLD, 2, .75);
        COMPRESSED_GOLD = defineBonus(builder, MaterialTier.COMPRESSED_GOLD, 6, 2.5);
        DIAMOND = defineBonus(builder, MaterialTier.DIAMOND, 4, 1.5);
        NETHERITE = defineBonus(builder, MaterialTier.NETHERITE, 8, 3);
        STAR = defineBonus(builder, MaterialTier.STAR, 12, 4);
        builder.push("armor");
        ARMOR_SCALE = builder.defineInRange("shot_armor_multiplier", 1.12, 0.0, Float.MAX_VALUE);
        ARMOR_CAP = fraction(builder, "shot_reduction_cap", .8);
        PIERCE_ARMOR = fraction(builder, "armor_ignored_per_level", .01);
        PIERCE_PLATE = fraction(builder, "plate_share_loss_per_level", .10);
        ARROW_SHARE = fraction(builder, "arrow_share", .5);
        EXPLOSION_SHARE = fraction(builder, "explosion_share", .4);
        MELEE_SHARE = fraction(builder, "melee_share", .2);
        OFFICER_CHANCE = fraction(builder, "officer_plate_chance", .5);
        PLATE_DROP = fraction(builder, "plate_drop_chance", .35);
        BROKEN_DROP = fraction(builder, "broken_plate_drop_chance", .5);
        for (var tier : PlateTier.values()) {
            builder.push(tier.id);
            PLATES.put(tier, new PlateStats(builder.defineInRange("capacity", tier.defaultCapacity, (double) Float.MIN_VALUE, Float.MAX_VALUE),
                    fraction(builder, "shot_share", tier.defaultShotShare)));
            builder.pop();
        }
        builder.pop();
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

    private record PlateStats(ModConfigSpec.DoubleValue capacity, ModConfigSpec.DoubleValue shotShare) {}

    private static ModConfigSpec.DoubleValue fraction(ModConfigSpec.Builder builder, String key, double initial) {
        return builder.defineInRange(key, initial, 0.0, 1.0);
    }

    public static float capacity(PlateTier tier) { return (float) value(PLATES.get(tier).capacity); }
    public static float shotShare(PlateTier tier, int piercing) {
        return (float) Math.max(0, value(PLATES.get(tier).shotShare) - piercing * value(PIERCE_PLATE));
    }
    public static float effectiveArmor(int armor, int piercing) {
        return (float) (armor * Math.max(0, 1 - piercing * value(PIERCE_ARMOR)));
    }
    public static float shotReduction(float damage, float vanillaReduction) {
        return (float) Math.min(damage * value(ARMOR_CAP), vanillaReduction * value(ARMOR_SCALE));
    }
    public static float arrowShare() { return (float) value(ARROW_SHARE); }
    public static float explosionShare() { return (float) value(EXPLOSION_SHARE); }
    public static float meleeShare() { return (float) value(MELEE_SHARE); }
    public static double officerChance() { return value(OFFICER_CHANCE); }
    public static double dropChance(boolean broken) { return value(broken ? BROKEN_DROP : PLATE_DROP); }

    static double baseDamage(WeaponBody body) { return value(BASE_DAMAGE.get(body)); }
    static double bodyDamageCap() { return value(BODY_DAMAGE_CAP); }

    static double damageBonus(MaterialTier tier, WeaponBody.GunType type) {
        return switch (tier) {
            case FACTORY -> FACTORY.forType(type);
            case GOLD -> GOLD.forType(type);
            case COMPRESSED_GOLD -> COMPRESSED_GOLD.forType(type);
            case DIAMOND -> DIAMOND.forType(type);
            case NETHERITE -> NETHERITE.forType(type);
            case STAR -> STAR.forType(type);
        };
    }
}
