package dev.beatjapgun.industry;

import com.mojang.serialization.Codec;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.armory.WeaponBody;
import net.minecraft.core.HolderGetter;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.DamageResistant;
import net.minecraft.world.item.enchantment.Enchantable;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class GunTierEffects {
    private static final int REPAIR_DELAY = 300, REPAIR_INTERVAL = 160;
    private static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredHolder<DataComponentType<?>, DataComponentType<Long>> NEXT_REPAIR =
            COMPONENTS.registerComponentType("gun_repair_at", builder -> builder.persistent(Codec.LONG));
    private static final TagKey<DamageType> STAR_IMMUNE =
            TagKey.create(Registries.DAMAGE_TYPE, Armory.id("star_gun_immune"));

    private GunTierEffects() {}

    public static void register(IEventBus bus) { COMPONENTS.register(bus); }

    public static double rangeMultiplier(MaterialTier tier) { return 1; }

    public static double handlingMultiplier(MaterialTier tier) {
        return switch (tier) {
            case GOLD -> .9;
            case COMPRESSED_GOLD -> .85;
            default -> 1;
        };
    }

    public static double bodyDamage(WeaponBody body, MaterialTier tier, double conditionBonus) {
        double damage = GunTierConfig.baseDamage(body) + GunTierConfig.damageBonus(tier, body.type);
        return Math.min(GunTierConfig.bodyDamageCap(), damage * (1 + conditionBonus));
    }

    public static int maxDamage(WeaponBody body, MaterialTier tier) {
        return switch (tier) {
            case FACTORY -> body.durability;
            case GOLD -> (int) Math.round(.6 * body.durability);
            case DIAMOND -> 2 * body.durability;
            case NETHERITE -> 3 * body.durability;
            case STAR -> 4 * body.durability;
            case COMPRESSED_GOLD -> (int) Math.round(1.2 * body.durability);
        };
    }

    public static int enchantability(MaterialTier tier) {
        return switch (tier) {
            case FACTORY -> 14;
            case GOLD -> 22;
            case DIAMOND -> 10;
            case NETHERITE, STAR -> 15;
            case COMPRESSED_GOLD -> 30;
        };
    }

    public static void rescaleWear(ItemStack stack, int oldMax, int newMax) {
        int wear = oldMax > 0 ? (int) Math.round((double) stack.getDamageValue() * newMax / oldMax) : 0;
        stack.set(DataComponents.MAX_DAMAGE, newMax);
        stack.setDamageValue(Math.min(wear, newMax - 1));
    }

    public static void apply(ItemStack stack, MaterialTier tier, HolderLookup.Provider registries) {
        apply(stack, tier, registries.lookupOrThrow(Registries.DAMAGE_TYPE));
    }

    static void apply(ItemStack stack, MaterialTier tier, HolderGetter<DamageType> damageTypes) {
        if (!(stack.getItem() instanceof HistoricGun gun)) throw new IllegalArgumentException("Expected a gun stack");
        if (tier == MaterialTier.FACTORY) stack.remove(Armory.MATERIAL_TIER.get());
        else stack.set(Armory.MATERIAL_TIER.get(), tier);
        int newMax = maxDamage(gun.body, tier);
        if (stack.getMaxDamage() != newMax) rescaleWear(stack, stack.getMaxDamage(), newMax);
        stack.set(DataComponents.ENCHANTABLE, new Enchantable(enchantability(tier)));
        var resistance = switch (tier) {
            case NETHERITE -> DamageTypeTags.IS_FIRE;
            case STAR -> STAR_IMMUNE;
            default -> null;
        };
        if (resistance == null) stack.remove(DataComponents.DAMAGE_RESISTANT);
        else stack.set(DataComponents.DAMAGE_RESISTANT,
                new DamageResistant(damageTypes.getOrThrow(resistance)));
        if (tier != MaterialTier.STAR) stack.remove(NEXT_REPAIR.get());
        GunLoadout.syncModelData(stack);
    }

    public static void inventoryTick(ItemStack stack, WeaponBody body, ServerLevel level) {
        var tier = MaterialTier.of(stack);
        if (stack.getMaxDamage() != maxDamage(body, tier)) apply(stack, tier, level.registryAccess());
        else GunLoadout.syncModelData(stack);

        if (tier != MaterialTier.STAR || !stack.isDamaged()) return;
        long now = level.getGameTime();
        var deadline = stack.get(NEXT_REPAIR.get());
        if (deadline == null) stack.set(NEXT_REPAIR.get(), now + REPAIR_INTERVAL);
        else if (now >= deadline) {
            stack.setDamageValue(stack.getDamageValue() - 1);
            stack.set(NEXT_REPAIR.get(), now + REPAIR_INTERVAL);
        }
    }

    public static void recordShot(ItemStack stack, long now) {
        if (MaterialTier.of(stack) == MaterialTier.STAR) stack.set(NEXT_REPAIR.get(), now + REPAIR_DELAY);
    }
}
