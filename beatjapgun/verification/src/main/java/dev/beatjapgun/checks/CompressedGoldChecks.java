package dev.beatjapgun.checks;

import dev.beatjapgun.armory.RedesignItems;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.EnchantmentMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EnchantingTableBlock;

final class CompressedGoldChecks {
    static void compression(GameTestHelper test) {
        var level = test.getLevel();
        var table = new BlockPos(3, 2, 3);
        test.setBlock(table, Blocks.ENCHANTING_TABLE);
        for (var offset : EnchantingTableBlock.BOOKSHELF_OFFSETS.stream().limit(15).toList()) {
            test.setBlock(table.offset(offset), Blocks.BOOKSHELF);
        }
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = new EnchantmentMenu(1, player.getInventory(), ContainerLevelAccess.create(level, test.absolutePos(table)));
        var gold = new ItemStack(Items.GOLD_BLOCK, 2);
        test.assertFalse(gold.isEnchantable(), "Gold blocks have no default enchantability");
        for (int row = 0; row < menu.costs.length; row++) {
            player.giveExperienceLevels(30 - player.experienceLevel);
            menu.setCarried(gold.copy());
            menu.clicked(0, 0, ContainerInput.PICKUP, player);
            test.assertTrue(menu.costs[row] > 0 && menu.enchantClue[row] >= 0 && menu.getCarried().getCount() == 1
                            && ItemStack.matches(menu.getSlot(0).getItem(), gold.copyWithCount(1)),
                    "The enchanting table offers row " + row + " for one unmodified gold block");
            test.assertFalse(menu.clickMenuButton(player, row), "A survival player needs lapis to compress gold");
            menu.getSlot(1).set(new ItemStack(Items.LAPIS_LAZULI, 4));
            test.assertTrue(menu.clickMenuButton(player, row), "The player can choose offer " + row);
            var result = menu.getSlot(0).getItem();
            test.assertTrue(result.is(RedesignItems.COMPRESSED_ENCHANTED_GOLD.get()) && result.getCount() == 1
                            && result.getEnchantments().isEmpty() && !result.has(DataComponents.STORED_ENCHANTMENTS)
                            && menu.getGoldCount() == 3 - row && player.experienceLevel == 29 - row,
                    "Offer " + row + " compresses gold without retaining enchantments and charges normal lapis and levels");
            menu.getSlot(0).set(ItemStack.EMPTY);
            menu.getSlot(1).set(ItemStack.EMPTY);
        }

        var anvilPos = new BlockPos(0, 2, 0);
        test.setBlock(anvilPos, Blocks.ANVIL);
        var book = new ItemStack(Items.ENCHANTED_BOOK);
        book.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.UNBREAKING), 1);
        for (var mode : new GameType[]{GameType.SURVIVAL, GameType.CREATIVE}) {
            var smith = test.makeMockPlayer(mode);
            var anvil = new AnvilMenu(2, smith.getInventory(), ContainerLevelAccess.create(level, test.absolutePos(anvilPos)));
            anvil.getSlot(AnvilMenu.INPUT_SLOT).set(gold.copyWithCount(1));
            anvil.getSlot(AnvilMenu.ADDITIONAL_SLOT).set(book.copy());
            test.assertTrue(anvil.getSlot(AnvilMenu.RESULT_SLOT).getItem().isEmpty() && anvil.getCost() == 0,
                    "The anvil rejects enchanting a gold block in " + mode);
        }
        test.succeed();
    }
}
