package dev.beatjapgun.enchant;

import dev.beatjapgun.armory.Armory;
import java.util.Locale;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;

public enum GunEnchantment {
    ARMOR_PIERCING, OVERPENETRATION, QUICK_HANDS, EXTENDED_FEED, AMMO_SAVER,
    STEADY_AIM, LONG_SHOT, SUPPRESSED, FLAK_LINING;

    public final ResourceKey<Enchantment> key = ResourceKey.create(Registries.ENCHANTMENT,
            Armory.id(name().toLowerCase(Locale.ROOT)));

    public int level(ItemStack stack) {
        for (var holder : stack.getTagEnchantments().keySet()) {
            if (holder.is(key) && holder.value().isSupportedItem(stack))
                return Math.min(stack.getEnchantmentLevel(holder), holder.value().getMaxLevel());
        }
        return 0;
    }
}
