package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunLoadout;
import dev.beatjapgun.armory.HistoricGun;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.capture.DamagedBlank;
import dev.beatjapgun.industry.MaterialTier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;

final class JapaneseCaptureChecks {
    static void lootTables(GameTestHelper test) {
        var level = test.getLevel();
        var random = RandomSource.create(1729);
        var fortress = ResourceKey.create(Registries.LOOT_TABLE, Identifier.withDefaultNamespace("chests/nether_bridge"));
        var fortressTable = level.getServer().reloadableRegistries().getLootTable(fortress);
        var chest = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, Vec3.ZERO).create(LootContextParamSets.CHEST);
        int chestGuns = 0, chestBlanks = 0;
        boolean vanillaLoot = false;
        for (int roll = 0; roll < 256; roll++) {
            int blanks = 0;
            for (var stack : fortressTable.getRandomItems(chest, random)) {
                if (isJapaneseGun(stack)) {
                    assertDurability(test, stack, .4, .9);
                    chestGuns++;
                } else if (stack.getItem() instanceof DamagedBlank) {
                    blanks += stack.getCount();
                } else if (BuiltInRegistries.ITEM.getKey(stack.getItem()).getNamespace().equals("minecraft")) {
                    vanillaLoot = true;
                }
            }
            test.assertTrue(blanks <= 1, "At most one damaged blank per cache");
            chestBlanks += blanks;
        }
        test.assertTrue(chestGuns >= 25 && chestGuns <= 80 && vanillaLoot, "Fortress loot adds the Japanese cache to existing loot");
        test.assertTrue(chestBlanks >= 10 && chestBlanks <= 45, "Expected about 10% damaged blanks, got " + chestBlanks + "/256");
        test.succeed();
    }

    static void repair(GameTestHelper test) {
        var pos = new BlockPos(0, 1, 0);
        test.setBlock(pos, Blocks.ANVIL);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.giveExperienceLevels(2);
        var menu = new AnvilMenu(1, player.getInventory(), ContainerLevelAccess.create(test.getLevel(), test.absolutePos(pos)));
        var left = menu.getSlot(AnvilMenu.INPUT_SLOT);
        var right = menu.getSlot(AnvilMenu.ADDITIONAL_SLOT);
        var result = menu.getSlot(AnvilMenu.RESULT_SLOT);

        left.set(new ItemStack(Armory.blank(WeaponBody.ZHONGZHENG_RIFLE)));
        right.set(new ItemStack(Armory.STEEL_INGOT.get()));
        test.assertFalse(result.hasItem(), "A workshop blank cannot replace a captured blank");
        left.set(new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("type_38_damaged_blank"))));
        right.set(new ItemStack(Items.IRON_INGOT));
        test.assertTrue(!result.hasItem() && menu.getCost() == 0, "Iron cannot replace steel");

        right.set(new ItemStack(Armory.STEEL_INGOT.get(), 2));
        test.assertTrue(result.hasItem() && menu.getCost() == 1 && player.experienceLevel == 2
                        && left.hasItem() && right.getItem().getCount() == 2,
                "The repair preview costs one level and leaves both inputs intact");
        menu.clicked(AnvilMenu.RESULT_SLOT, 0, ContainerInput.PICKUP, player);
        var gun = menu.getCarried();
        test.assertTrue(gun.is(Armory.gun(WeaponBody.TYPE_38)) && gun.getDamageValue() * 4 == gun.getMaxDamage() * 3
                        && MaterialTier.of(gun) == MaterialTier.FACTORY && GunLoadout.of(gun).equals(GunLoadout.EMPTY),
                "Taking the result gives the matching empty factory gun at 25% durability");
        test.assertTrue(!left.hasItem() && right.getItem().getCount() == 1 && player.experienceLevel == 1 && !result.hasItem(),
                "Taking the result consumes the blank, one steel ingot and one level");
        test.succeed();
    }

    private static boolean isJapaneseGun(ItemStack stack) {
        return stack.getItem() instanceof HistoricGun gun && gun.body.faction.equals("japan");
    }

    private static void assertDurability(GameTestHelper test, ItemStack stack, double min, double max) {
        double remaining = 1 - (double) stack.getDamageValue() / stack.getMaxDamage();
        test.assertTrue(remaining >= min && remaining <= max + 1.0 / stack.getMaxDamage(),
                "Captured gun is damaged within its loot table range");
    }
}
