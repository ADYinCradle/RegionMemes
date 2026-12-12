package dev.beatjapgun.checks;

import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;

final class GunEnchantChecks {
    @SuppressWarnings("removal")
    static void shots(GameTestHelper test) {
        var level = test.getLevel();
        var enchants = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        player.setPos(test.absoluteVec(new Vec3(2.5, 1, 2.5)));
        var line = List.of(target(test, 3), target(test, 6), target(test, 9), target(test, 12));
        var through = scoped(WeaponBody.LIAO13_RIFLE);
        through.enchant(enchants.getOrThrow(GunEnchantment.OVERPENETRATION.key), 2);
        fire(test, player, through);
        var first = line.getFirst();
        test.assertTrue(first.getHealth() == 46.5F && line.get(1).getHealth() == 50.875F
                && line.get(2).getHealth() == 50.875F && line.get(3).getHealth() == 64,
                "Through II hits three distinct targets, with both later hits at 75%");

        var chest = new ItemStack(Items.NETHERITE_CHESTPLATE);
        chest.set(ArmorPlates.PLATES.get(), List.of(new ArmorPlates.Plate(PlateTier.IRON, 16),
                new ArmorPlates.Plate(PlateTier.NETHERITE, 40)));
        first.setItemSlot(EquipmentSlot.CHEST, chest);
        var rifle = scoped(WeaponBody.ZHONGZHENG_RIFLE);
        GunTierEffects.apply(rifle, MaterialTier.STAR, level.registryAccess());
        var looting = enchants.getOrThrow(Enchantments.LOOTING);
        rifle.enchant(looting, 3);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.STEADY_AIM.key), 3);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.ARMOR_PIERCING.key), 3);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.AMMO_SAVER.key), 3);
        fire(test, player, rifle);
        var plates = ArmorPlates.of(chest);
        test.assertTrue(plates.getFirst().remaining() == 16 && close(plates.getLast().remaining(), 20.884),
                "Piercing III charges the top plate once for 54% of 35.4");
        test.assertTrue(GunLoadout.of(rifle).rounds() == 1 && rifle.getDamageValue() == 1,
                "A saved last round still wears the gun");
        var source = first.getLastDamageSource();
        var context = Enchantment.damageContext(level, 1, first, source);
        test.assertTrue(source.getWeaponItem() == rifle && EventHooks.getEntityLootEnchantmentLevel(looting, 0, context) == 3
                && close(EnchantmentHelper.processEquipmentDropChance(level, first, source, .1F, EquipmentSlot.CHEST), .13),
                "Offhand looting supplies the vanilla loot context and equipment bonus once");
        line.forEach(LivingEntity::discard);

        var distant = target(test, 35);
        var lining = new ItemStack(Items.IRON_CHESTPLATE);
        lining.remove(DataComponents.ATTRIBUTE_MODIFIERS);
        lining.enchant(enchants.getOrThrow(GunEnchantment.FLAK_LINING.key), 2);
        distant.setItemSlot(EquipmentSlot.CHEST, lining);
        var far = scoped(WeaponBody.TYPE_99_RIFLE);
        far.enchant(enchants.getOrThrow(GunEnchantment.LONG_SHOT.key), 2);
        fire(test, player, far);
        test.assertTrue(close(64 - distant.getHealth(), 19 * 1.16 * .8) && close(distant.getDeltaMovement().horizontalDistance(), .2),
                "Long shot extends the full-damage range, then lining reduces damage and halves knockback");
        float health = distant.getHealth();
        distant.setDeltaMovement(Vec3.ZERO);
        distant.hurtServer(level, level.damageSources().playerAttack(player), 5);
        test.assertTrue(close(health - distant.getHealth(), 5) && close(distant.getDeltaMovement().horizontalDistance(), .4),
                "Melee at the same distance is unaffected");
        distant.discard();
        level.getServer().getPlayerList().remove(player);
        test.succeed();
    }

    private static boolean close(double actual, double expected) { return Math.abs(actual - expected) < .0001; }

    private static LivingEntity target(GameTestHelper test, int distance) {
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(2.5, 2, 2.5 + distance));
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(64);
        target.setHealth(64);
        return target;
    }

    private static ItemStack scoped(WeaponBody body) {
        var gun = new ItemStack(Armory.gun(body));
        GunLoadout.EMPTY.changeModule(gun, body, 0, WorkshopModule.SCOPE).setRounds(gun, 1);
        return gun;
    }

    private static void fire(GameTestHelper test, Player player, ItemStack gun) {
        player.setItemInHand(InteractionHand.OFF_HAND, gun);
        player.startUsingItem(InteractionHand.OFF_HAND);
        player.getRandom().setSeed(1); // After spread, the saver roll is .2077.
        test.assertTrue(HistoricGun.shoot(player, 0, 0, false), "Offhand aimed shot");
        player.stopUsingItem();
    }
}
