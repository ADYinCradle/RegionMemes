package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.armory.WorkshopModule;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierConfig;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import java.util.List;
import java.util.function.Function;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.EnchantmentTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

final class GunTierChecks {
    private static final WeaponBody BODY = WeaponBody.C96;
    private static final InteractionHand HAND = InteractionHand.MAIN_HAND;

    @SuppressWarnings("removal")
    static void tiers(GameTestHelper test) {
        var level = test.getLevel();
        var gun = new ItemStack(Armory.gun(BODY));
        var loadout = new GunLoadout(1, List.of(new GunLoadout.Fitting(0, WorkshopModule.SCOPE, MaterialTier.GOLD),
                new GunLoadout.Fitting(1, WorkshopModule.SCOPE, MaterialTier.DIAMOND)));
        gun.set(Armory.LOADOUT.get(), loadout);
        var floats = List.of(.5F);
        var colors = List.of(0x112233);
        gun.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(floats, List.of(false, false, true),
                List.of("factory", "none", "none", "none", "none", "none", "gold", "diamond", "star", "extra"), colors));
        gun.setDamageValue(BODY.durability / 2);
        checkEnchantments(test, gun);

        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5, 2, .5)));
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(.5, 3, 2.5));
        target.setNoGravity(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40);
        int[] durability = {144, 86, 288, 432, 576, 173};
        int[] enchantability = {14, 22, 10, 15, 15, 30};
        float[] pistolBonuses = {0, .75F, 1.5F, 3, 4, 2.5F};
        for (var tier : MaterialTier.values()) {
            GunTierEffects.apply(gun, tier, level.registryAccess());
            int i = tier.ordinal();
            test.assertTrue(gun.getMaxDamage() == durability[i] && gun.getDamageValue() == (gun.getMaxDamage() + 1) / 2,
                    "Tier changes preserve the worn fraction: " + tier);
            test.assertTrue(gun.get(DataComponents.ENCHANTABLE).value() == enchantability[i], "Enchantability: " + tier);
            var shotGun = gun.copy();
            test.runAfterDelay(2 + i * (BODY.interval + 1), () -> {
                assertShotDamage(test, player, shotGun, target, 11 + pistolBonuses[i]);
                if (tier == MaterialTier.STAR) testRepair(test, player, shotGun);
            });
            if (tier == MaterialTier.STAR) testHazards(test, gun);
        }
        var rifle = WeaponBody.ZHONGZHENG_RIFLE;
        var rifleTiers = List.of(MaterialTier.FACTORY, MaterialTier.DIAMOND, MaterialTier.STAR);
        int[] rifleBonuses = {0, 4, 12};
        int rifleTick = 2 + MaterialTier.values().length * (BODY.interval + 1);
        var scoped = new ItemStack(Armory.gun(rifle));
        GunLoadout.EMPTY.changeModule(scoped, rifle, 0, WorkshopModule.SCOPE).setRounds(scoped, 1);
        for (int i = 0; i < rifleTiers.size(); i++) {
            var tier = rifleTiers.get(i);
            var rifleGun = scoped.copy();
            GunTierEffects.apply(rifleGun, tier, level.registryAccess());
            int bonus = rifleBonuses[i];
            test.runAfterDelay(rifleTick, () -> assertShotDamage(test, player, rifleGun, target, 18 + bonus));
            rifleTick += rifle.interval + 1;
        }
        GunTierEffects.apply(scoped, MaterialTier.STAR, level.registryAccess());
        scoped.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(GunEnchantment.STEADY_AIM.key), 3);
        test.runAfterDelay(rifleTick, () -> assertShotDamage(test, player, scoped.copy(), target, 35.4F));
        rifleTick += rifle.interval + 1;
        test.runAfterDelay(rifleTick, () -> {
            double previous = GunTierConfig.BODY_DAMAGE_CAP.get();
            try {
                GunTierConfig.BODY_DAMAGE_CAP.set(7.0);
                assertShotDamage(test, player, scoped, target, 7);
            } finally {
                GunTierConfig.BODY_DAMAGE_CAP.set(previous);
                target.discard();
            }
        });
        test.assertTrue(GunLoadout.EMPTY.reloadTicks(BODY, MaterialTier.COMPRESSED_GOLD) == Math.ceil(BODY.reloadTicks * .85)
                        && GunLoadout.EMPTY.aimTimeMultiplier(MaterialTier.COMPRESSED_GOLD) == .85
                        && GunLoadout.EMPTY.aimTimeMultiplier(MaterialTier.GOLD) == .9,
                "Compressed gold speeds up reload and aim by 15%, and gold speeds up aim by 10%");
        var model = gun.get(DataComponents.CUSTOM_MODEL_DATA);
        test.assertTrue(model.strings().equals(List.of("compressed_gold", "none", "none", "diamond", "none", "none", "none", "none", "none", "extra"))
                && model.flags().equals(List.of(true, false, true)) && model.floats().equals(floats) && model.colors().equals(colors),
                "Gun and fitting tiers update their model entries and keep other model data");
    }

    private static void checkEnchantments(GameTestHelper test, ItemStack pistol) {
        var registry = test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var mending = registry.getOrThrow(Enchantments.MENDING);
        test.assertTrue(registry.getOrThrow(Enchantments.UNBREAKING).value().isPrimaryItem(pistol)
                        && mending.value().isSupportedItem(pistol) && !mending.is(EnchantmentTags.IN_ENCHANTING_TABLE)
                        && registry.getOrThrow(Enchantments.VANISHING_CURSE).value().isSupportedItem(pistol)
                        && pistol.supportsEnchantment(registry.getOrThrow(Enchantments.LOOTING))
                        && !pistol.supportsEnchantment(registry.getOrThrow(Enchantments.KNOCKBACK))
                        && !pistol.supportsEnchantment(registry.getOrThrow(Enchantments.SWEEPING_EDGE)),
                "Guns accept durability books, vanishing and looting without other melee enchantments");

        Function<String, Holder<Enchantment>> get = id -> registry.getOrThrow(ResourceKey.create(Registries.ENCHANTMENT, Armory.id(id)));
        var rifle = new ItemStack(Armory.gun(WeaponBody.ZHONGZHENG_RIFLE));
        var lmg = new ItemStack(Armory.gun(WeaponBody.CZECH_ZB26));
        var piercing = get.apply("armor_piercing");
        var through = get.apply("overpenetration");
        var steady = get.apply("steady_aim");
        var distant = get.apply("long_shot");
        var quiet = get.apply("suppressed");
        var lining = get.apply("flak_lining");
        test.assertTrue(piercing.value().isPrimaryItem(pistol) && through.value().isPrimaryItem(lmg)
                        && !through.value().isSupportedItem(pistol) && steady.value().isPrimaryItem(lmg)
                        && distant.value().isPrimaryItem(rifle) && !distant.value().isSupportedItem(lmg)
                        && quiet.value().isSupportedItem(pistol) && !quiet.value().isSupportedItem(rifle),
                "All guns, bolt rifles, light machine guns and sidearms use distinct enchantment groups");
        test.assertTrue(!Enchantment.areCompatible(piercing, through) && !Enchantment.areCompatible(steady, distant)
                        && Enchantment.areCompatible(through, steady), "Only the two defined pairs conflict");
        test.assertTrue(lining.value().isPrimaryItem(new ItemStack(Items.IRON_CHESTPLATE))
                        && !lining.value().isSupportedItem(new ItemStack(Items.IRON_HELMET))
                        && Enchantment.areCompatible(lining, registry.getOrThrow(Enchantments.PROTECTION)),
                "Flak lining accepts chest armor alongside protection");
        var quick = get.apply("quick_hands");
        var feed = get.apply("extended_feed");
        var saver = get.apply("ammo_saver");
        test.assertTrue(quick.is(EnchantmentTags.IN_ENCHANTING_TABLE) && quick.is(EnchantmentTags.TRADEABLE)
                        && !quick.is(EnchantmentTags.ON_RANDOM_LOOT) && feed.is(EnchantmentTags.ON_RANDOM_LOOT)
                        && !feed.is(EnchantmentTags.TRADEABLE) && saver.is(EnchantmentTags.TREASURE)
                        && quiet.is(EnchantmentTags.TREASURE) && !quiet.is(EnchantmentTags.IN_ENCHANTING_TABLE)
                        && quiet.is(EnchantmentTags.TRADEABLE) && quiet.is(EnchantmentTags.ON_RANDOM_LOOT),
                "Table, trade, random loot and treasure pools remain independent");
    }

    private static void assertShotDamage(GameTestHelper test, ServerPlayer player, ItemStack gun, LivingEntity target, float damage) {
        target.setPos(test.absoluteVec(new Vec3(.5, 3, 2.5)));
        target.setDeltaMovement(Vec3.ZERO);
        target.setHealth(target.getMaxHealth());
        float health = target.getHealth();
        player.lookAt(EntityAnchorArgument.Anchor.EYES, target.getBoundingBox().getCenter());
        player.setItemInHand(HAND, gun);
        player.startUsingItem(HAND);
        test.assertTrue(HistoricGun.shoot(player, player.getXRot(), player.getYRot(), false)
                && target.getHealth() == health - damage,
                "Expected " + damage + " torso damage for " + gun.getItem() + " at " + MaterialTier.of(gun));
        player.stopUsingItem();
        player.setItemInHand(HAND, ItemStack.EMPTY);
    }

    private static void testRepair(GameTestHelper test, ServerPlayer player, ItemStack gun) {
        var moved = gun.copy();
        int wear = moved.getDamageValue();
        test.runAfterDelay(299, () -> tickWear(test, player, moved, wear));
        test.runAfterDelay(300, () -> tickWear(test, player, moved, wear - 1));
        test.runAfterDelay(459, () -> tickWear(test, player, moved, wear - 1));
        test.runAfterDelay(460, () -> {
            tickWear(test, player, moved, wear - 2);
            test.getLevel().getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }

    private static void tickWear(GameTestHelper test, Player owner, ItemStack gun, int wear) {
        gun.getItem().inventoryTick(gun, test.getLevel(), owner, null);
        test.assertTrue(gun.getDamageValue() == wear, "Star repairs once after 300 ticks and then once per 160 ticks");
    }

    private static void testHazards(GameTestHelper test, ItemStack star) {
        var level = test.getLevel();
        var lava = new BlockPos(0, 6, 0);
        for (var wall : List.of(lava.below(), lava.north(), lava.south(), lava.east(), lava.west()))
            test.setBlock(wall, Blocks.STONE);
        test.setBlock(lava, Blocks.LAVA);
        var lavaStar = drop(test, new Vec3(.5, 6.1, .5), star.copy());
        var lavaFactory = drop(test, new Vec3(.5, 6.1, .5), new ItemStack(Armory.gun(BODY)));

        var blast = new Vec3(.5, 11, .5);
        var blastStar = drop(test, blast.add(0, .25, 0), star.copy());
        var blastFactory = drop(test, blast.add(0, .25, 0), new ItemStack(Armory.gun(BODY)));
        var center = test.absoluteVec(blast);
        level.explode(null, center.x, center.y, center.z, 2, Level.ExplosionInteraction.TNT);
        test.assertTrue(blastStar.isAlive() && !blastFactory.isAlive(), "Star drop survives the explosion that destroys the factory drop");
        blastStar.discard();
        test.runAfterDelay(10, () -> {
            test.assertTrue(lavaStar.isAlive() && !lavaFactory.isAlive(), "Star drop survives the lava that destroys the factory drop");
            lavaStar.discard();
            test.setBlock(lava, Blocks.AIR);
        });
    }

    private static ItemEntity drop(GameTestHelper test, Vec3 position, ItemStack stack) {
        var level = test.getLevel();
        var pos = test.absoluteVec(position);
        var drop = new ItemEntity(level, pos.x, pos.y, pos.z, stack, 0, 0, 0);
        drop.setNeverPickUp();
        level.addFreshEntity(drop);
        return drop;
    }
}
