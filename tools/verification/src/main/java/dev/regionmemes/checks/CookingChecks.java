package dev.regionmemes.checks;

import com.mojang.authlib.GameProfile;
import dev.regionalmemes.guangdong.CookingMenu;
import dev.regionalmemes.guangdong.CookingRecipe.Technique;
import dev.regionalmemes.guangdong.GuangdongCooking;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.level.storage.loot.BuiltInLootTables;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

final class CookingChecks {
    static void cook(GameTestHelper test) {
        var level = test.getLevel();
        var player = player(level);
        var rat = BuiltInRegistries.ITEM.getValue(Identifier.parse("regional_memes:rat"));
        var relative = new BlockPos(0, 1, 0);
        var pos = test.absolutePos(relative);
        test.setBlock(relative, GuangdongCooking.TABLE.get());
        player.setPos(Vec3.atCenterOf(pos.above()));
        var provider = level.getBlockState(pos).getMenuProvider(level, pos);
        var menu = (CookingMenu) provider.createMenu(1, player.getInventory(), player);
        var result = menu.getSlot(CookingMenu.RESULT_SLOT);
        test.assertTrue(!result.mayPlace(new ItemStack(rat)) && !menu.getSlot(0).mayPlace(new ItemStack(Items.STONE)),
                "Input/output slot filters");
        menu.getSlot(3).set(new ItemStack(rat, 2));
        menu.getSlot(4).set(new ItemStack(Items.HONEY_BOTTLE, 3));
        menu.quickMoveStack(player, 3);
        menu.quickMoveStack(player, 4);
        test.assertTrue(menu.canCook(Technique.DIP) && !menu.canCook(Technique.MIX), "Wrong available methods");
        test.assertTrue(!menu.clickMenuButton(player, Technique.MIX.ordinal()) && !menu.clickMenuButton(player, -1)
                && menu.getSlot(0).getItem().getCount() == 2, "Wrong method consumed ingredients");
        for (int i = 0; i < 2; i++) {
            test.assertTrue(menu.clickMenuButton(player, Technique.DIP.ordinal()), "Dip failed");
        }
        test.assertTrue(result.getItem().is(GuangdongCooking.SAN_ZHI.get()) && result.getItem().getCount() == 2
                && player.getInventory().countItem(Items.GLASS_BOTTLE) == 2, "Wrong dish yield or bottle return");
        test.assertTrue(!menu.clickMenuButton(player, Technique.DIP.ordinal()), "Cooked without ingredients");

        menu.getSlot(0).set(new ItemStack(Items.APPLE, 2));
        test.assertTrue(!menu.clickMenuButton(player, Technique.MIX.ordinal()), "Overwrote an uncollected dish");
        menu.quickMoveStack(player, CookingMenu.RESULT_SLOT);
        test.assertTrue(player.getInventory().countItem(GuangdongCooking.SAN_ZHI.get()) == 2, "Quick move lost the dish");
        result.set(new ItemStack(Items.COOKIE, 63));
        test.assertTrue(!menu.clickMenuButton(player, Technique.MIX.ordinal()) && menu.getSlot(1).getItem().getCount() == 1,
                "Consumed inputs without room for the full recipe");
        result.set(ItemStack.EMPTY);
        test.assertTrue(menu.canCook(Technique.MIX) && menu.clickMenuButton(player, Technique.MIX.ordinal())
                && result.getItem().is(Items.COOKIE) && result.getItem().getCount() == 2, "Second data-pack recipe");
        menu.getSlot(1).set(new ItemStack(Items.HONEY_BOTTLE));
        test.setBlock(relative, Blocks.AIR);
        test.assertTrue(!menu.stillValid(player) && !menu.clickMenuButton(player, Technique.MIX.ordinal()), "Used a removed table");
        menu.removed(player);
        test.assertTrue(player.getInventory().countItem(Items.APPLE) == 1 && player.getInventory().countItem(Items.COOKIE) == 2
                && player.getInventory().countItem(Items.HONEY_BOTTLE) == 1, "Close did not return inputs and dishes");

        var params = new LootParams.Builder(level).withParameter(LootContextParams.THIS_ENTITY, player)
                .withParameter(LootContextParams.ORIGIN, player.position()).create(LootContextParamSets.GIFT);
        var gifts = level.getServer().reloadableRegistries().getLootTable(BuiltInLootTables.CAT_MORNING_GIFT);
        boolean foundRat = false;
        for (long seed = 1; seed <= 64 && !foundRat; seed++) {
            foundRat = gifts.getRandomItems(params, seed).stream().anyMatch(stack -> stack.is(rat));
        }
        test.assertTrue(foundRat, "Cat morning gifts never supplied the cooking ingredient");
        checkFirstTaste(test, player);
        test.succeed();
    }

    private static void checkFirstTaste(GameTestHelper test, FakePlayer player) {
        var level = test.getLevel();
        float baseHealth = player.getMaxHealth();
        var dish = GuangdongCooking.SAN_ZHI.toStack(2);
        dish.finishUsingItem(level, player);
        test.assertTrue(player.getMaxHealth() == baseHealth + 2, "First taste bonus missing");
        dish.finishUsingItem(level, player);
        test.assertTrue(player.getMaxHealth() == baseHealth + 2, "First taste bonus stacked");
        var saved = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        player.saveWithoutId(saved);
        var reloaded = player(level);
        test.assertTrue(reloaded.getMaxHealth() == baseHealth, "Another player received the bonus");
        reloaded.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved.buildResult()));
        test.assertTrue(reloaded.getMaxHealth() == baseHealth + 2, "Lost bonus on save/load");
        var respawned = player(level);
        respawned.restoreFrom(reloaded, false);
        test.assertTrue(respawned.getAttributeValue(Attributes.MAX_HEALTH) == baseHealth + 2, "Lost bonus on death");
        test.assertTrue(respawned.getHealth() == respawned.getMaxHealth(), "Respawn left the extra heart empty");
        GuangdongCooking.SAN_ZHI.toStack().finishUsingItem(level, respawned);
        test.assertTrue(respawned.getMaxHealth() == baseHealth + 2, "Re-eating after death stacked the bonus");
    }

    private static FakePlayer player(ServerLevel level) {
        return new FakePlayer(level, new GameProfile(UUID.randomUUID(), "cook-check"));
    }
}
