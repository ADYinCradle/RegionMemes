package dev.beatjapgun.enchant;

import dev.beatjapgun.armory.GunCombat;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentEffectComponents;
import net.minecraft.world.item.enchantment.EnchantmentTarget;
import net.minecraft.world.item.enchantment.Enchantments;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.enchanting.EnchantedEntityLootEvent;
import net.neoforged.neoforge.event.entity.living.GetEquipmentDropChanceEvent;

public final class GunLoot {
    private GunLoot() {}

    public static void register() {
        NeoForge.EVENT_BUS.addListener(GunLoot::loot);
        NeoForge.EVENT_BUS.addListener(GunLoot::equipment);
    }

    private static void loot(EnchantedEntityLootEvent event) {
        if (event.getDamageSource() instanceof GunCombat.Gunshot shot && event.getEnchantment().is(Enchantments.LOOTING))
            event.setEnchantmentLevel(shot.getWeaponItem().getEnchantmentLevel(event.getEnchantment()));
    }

    private static void equipment(GetEquipmentDropChanceEvent event) {
        if (!(event.getKillingBlow() instanceof GunCombat.Gunshot shot) || event.isPreserved()) return;
        var main = shot.getEntity().getWeaponItem();
        if (main == shot.getWeaponItem()) return;
        // Vanilla already applied the main hand's equipment bonus. Replace just that contribution.
        var looting = event.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.LOOTING);
        int held = main.getEnchantmentLevel(looting);
        int fired = shot.getWeaponItem().getEnchantmentLevel(looting);
        if (held != fired) event.setChance(event.getChance() - bonus(event, looting.value(), held)
                + bonus(event, looting.value(), fired));
    }

    private static float bonus(GetEquipmentDropChanceEvent event, Enchantment looting, int level) {
        if (level == 0) return 0;
        var context = Enchantment.damageContext(event.getLevel(), level, event.getEntity(), event.getKillingBlow());
        float value = 0;
        for (var effect : looting.getEffects(EnchantmentEffectComponents.EQUIPMENT_DROPS)) {
            if (effect.enchanted() == EnchantmentTarget.ATTACKER && effect.affected() == EnchantmentTarget.VICTIM
                    && effect.matches(context))
                value = effect.effect().process(level, event.getEntity().getRandom(), value);
        }
        return value;
    }
}
