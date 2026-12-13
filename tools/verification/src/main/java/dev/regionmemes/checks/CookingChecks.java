package dev.regionmemes.checks;

import dev.regionalmemes.RegionalMemes;
import com.mojang.authlib.GameProfile;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.Kitchen;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.Item;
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
    private static final BlockPos BOWL = new BlockPos(0, 1, 0);
    private static final BlockPos BRIDGE = BOWL.east();
    private static final BlockPos BOARD = BRIDGE.south();
    private static final BlockPos SECOND_BOWL = BOARD.above();
    private static final Item RAT = BuiltInRegistries.ITEM.getValue(Identifier.parse("regional_memes:rat"));

    static void cook(GameTestHelper test) {
        var level = test.getLevel();
        var cook = player(level);
        var other = player(level);
        var isolated = BOWL.east(3);
        test.setBlock(BOWL, Kitchen.BOWL.get());
        test.setBlock(BRIDGE, Kitchen.COUNTER.get());
        test.setBlock(BOARD, Kitchen.BOARD.get());
        test.setBlock(SECOND_BOWL, Kitchen.BOWL.get());
        test.setBlock(isolated, Kitchen.BOWL.get());
        cook.setPos(Vec3.atCenterOf(test.absolutePos(BOWL).above()));
        other.setPos(cook.position());
        var bowl = open(test, BOWL, cook);
        var shared = open(test, BOWL, other);
        var board = open(test, BOARD, cook);
        test.assertTrue(bowl.tabs().size() == 3 && open(test, isolated, cook).tabs().size() == 1, "Bent counter path or duplicate utensils");
        test.setBlock(BRIDGE, Blocks.AIR);
        test.assertTrue(open(test, BOWL, cook).tabs().size() == 1 && open(test, BOARD, cook).tabs().size() == 2,
                "Disconnected or diagonal kitchen still connected");
        cook.containerMenu = bowl;
        int boardTab = bowl.tabs().indexOf(board.currentTab());
        test.assertTrue(boardTab >= 0 && !bowl.clickMenuButton(cook, CookingMenu.tabButton(boardTab)),
                "A stale tab opened a disconnected utensil");
        cook.containerMenu = cook.inventoryMenu;
        test.setBlock(BRIDGE, Kitchen.COUNTER.get());
        test.assertTrue(bowl.getSlot(0).mayPlace(new ItemStack(Items.HONEY_BOTTLE))
                && board.getSlot(1).mayPlace(new ItemStack(Items.HONEY_BOTTLE))
                && !bowl.getSlot(1).mayPlace(new ItemStack(Items.STONE))
                && !bowl.getSlot(CookingMenu.RESULT_SLOT).mayPlace(new ItemStack(Items.STONE)), "Wrong slot filters");
        bowl.getSlot(CookingMenu.UTENSIL_SLOTS).set(new ItemStack(Items.HONEY_BOTTLE, 2));
        bowl.quickMoveStack(cook, CookingMenu.UTENSIL_SLOTS);
        bowl.getSlot(1).set(new ItemStack(Items.STONE));
        test.assertTrue(!start(bowl, cook), "A nonmatching addition fell back to the plain recipe");
        bowl.getSlot(1).set(new ItemStack(Items.GLOW_BERRIES));
        bowl.getSlot(CookingMenu.RETURN_SLOT).set(new ItemStack(Items.GLASS_BOTTLE, 64));
        test.assertTrue(!start(bowl, cook), "Overfilled the returned containers");
        bowl.getSlot(CookingMenu.RETURN_SLOT).set(ItemStack.EMPTY);
        test.assertTrue(start(bowl, cook) && !start(shared, other) && !shared.getSlot(0).mayPickup(other)
                && shared.quickMoveStack(other, 0).isEmpty(), "Two viewers consumed one batch");
        bowl.removed(cook);
        test.assertTrue(shared.getSlot(0).getItem().getCount() == 2, "Closing the GUI took stored ingredients");

        var fixture = open(test, SECOND_BOWL, cook);
        fixture.getSlot(0).set(new ItemStack(Items.HONEY_BOTTLE));
        fixture.getSlot(1).set(new ItemStack(Items.SUGAR));
        fixture.getSlot(CookingMenu.RESULT_SLOT).set(RegionalMemes.DIPPING_SAUCE.toStack(63));
        test.assertTrue(!start(fixture, cook), "Started a double-yield recipe with room for one");
        fixture.getSlot(CookingMenu.RESULT_SLOT).set(ItemStack.EMPTY);
        test.assertTrue(start(fixture, cook), "Data-pack recipe rejected");
        var dismantled = open(test, isolated, cook);
        dismantled.getSlot(0).set(new ItemStack(Items.HONEY_BOTTLE));
        dismantled.getSlot(1).set(new ItemStack(Items.GLOW_BERRIES));
        test.assertTrue(start(dismantled, cook), "Isolated utensil cannot work");
        level.destroyBlock(test.absolutePos(isolated), true);
        test.assertTrue(!dismantled.stillValid(cook), "Removed utensil remains usable");
        test.assertItemEntityCountIs(Items.HONEY_BOTTLE, isolated, 1, 1);
        test.assertItemEntityCountIs(Items.GLOW_BERRIES, isolated, 1, 1);
        test.assertItemEntityNotPresent(RegionalMemes.DIPPING_SAUCE.get(), isolated, 1);
        checkGift(test, cook);

        test.runAfterDelay(15, () -> {
            ReleaseChecks.reload(test, BOWL);
            test.assertTrue(!shared.stillValid(other) && open(test, BOWL, cook).working(), "Progress lost on save/load");
            test.assertTrue(fixture.getSlot(CookingMenu.RESULT_SLOT).getItem().getCount() == 2, "Double-yield recipe");
        });
        test.runAfterDelay(63, () -> {
            var restored = open(test, BOWL, cook);
            var sauce = restored.getSlot(CookingMenu.RESULT_SLOT);
            test.assertTrue(sauce.getItem().is(RegionalMemes.DIPPING_SAUCE.get()) && sauce.getItem().has(DataComponents.POTION_CONTENTS)
                    && restored.getSlot(CookingMenu.RETURN_SLOT).getItem().is(Items.GLASS_BOTTLE), "Lost seasoning or honey bottle");
            test.assertTrue(!start(restored, cook), "Plain and flavored sauces stacked together");
            board.getSlot(0).set(new ItemStack(ReleaseChecks.item("washed_rat"), 2));
            board.getSlot(1).set(new ItemStack(Items.HONEY_BOTTLE));
            test.assertTrue(!start(board, cook), "Skipped sauce preparation");
            board.getSlot(1).set(sauce.remove(1));
            test.assertTrue(start(board, cook) && start(restored, cook), "Independent utensils could not run together");
        });
        test.runAfterDelay(126, () -> {
            var restored = open(test, BOWL, cook);
            var sauce = restored.getSlot(CookingMenu.RESULT_SLOT).remove(1);
            test.assertTrue(sauce.is(RegionalMemes.DIPPING_SAUCE.get()) && !sauce.has(DataComponents.POTION_CONTENTS)
                    && restored.getSlot(CookingMenu.RETURN_SLOT).getItem().getCount() == 2, "Plain sauce or bottle yield wrong");
            var dish = board.getSlot(CookingMenu.RESULT_SLOT).remove(1);
            test.assertTrue(dish.is(RegionalMemes.SAN_ZHI.get()), "Wrong plated dish");
            checkFirstTaste(test, cook, dish);
            board.getSlot(1).set(sauce);
            test.assertTrue(start(board, cook), "Could not plate the plain dish");
        });
        test.runAfterDelay(170, () -> {
            var dish = board.getSlot(CookingMenu.RESULT_SLOT).getItem();
            test.assertTrue(dish.is(RegionalMemes.SAN_ZHI.get()) && !dish.has(DataComponents.POTION_CONTENTS), "Plain plating");
            board.quickMoveStack(cook, CookingMenu.RESULT_SLOT);
            test.assertTrue(board.getSlot(CookingMenu.RESULT_SLOT).getItem().isEmpty()
                    && cook.getInventory().countItem(RegionalMemes.SAN_ZHI.get()) == 1, "Output quick move lost the dish");
            test.succeed();
        });
    }

    private static CookingMenu open(GameTestHelper test, BlockPos relative, FakePlayer player) {
        var pos = test.absolutePos(relative);
        var provider = test.getLevel().getBlockState(pos).getMenuProvider(test.getLevel(), pos);
        return (CookingMenu) provider.createMenu(1, player.getInventory(), player);
    }

    private static boolean start(CookingMenu menu, FakePlayer player) {
        return menu.clickMenuButton(player, CookingMenu.START);
    }

    private static void checkGift(GameTestHelper test, FakePlayer player) {
        var level = test.getLevel();
        var params = new LootParams.Builder(level).withParameter(LootContextParams.THIS_ENTITY, player)
                .withParameter(LootContextParams.ORIGIN, player.position()).create(LootContextParamSets.GIFT);
        var gifts = level.getServer().reloadableRegistries().getLootTable(BuiltInLootTables.CAT_MORNING_GIFT);
        boolean foundRat = false;
        for (long seed = 1; seed <= 64 && !foundRat; seed++) {
            foundRat = gifts.getRandomItems(params, seed).stream().anyMatch(stack -> stack.is(RAT));
        }
        test.assertTrue(foundRat, "Cat morning gifts never supplied the cooking ingredient");
    }

    private static void checkFirstTaste(GameTestHelper test, FakePlayer player, ItemStack flavored) {
        var level = test.getLevel();
        float baseHealth = player.getMaxHealth();
        RegionalMemes.SAN_ZHI.toStack().finishUsingItem(level, player);
        test.assertTrue(player.getMaxHealth() == baseHealth + 2 && !player.hasEffect(MobEffects.NIGHT_VISION), "Plain first taste");
        for (int i = 0; i < 2; i++) {
            player.removeEffect(MobEffects.REGENERATION);
            flavored.copy().finishUsingItem(level, player);
            var effect = player.getEffect(MobEffects.NIGHT_VISION);
            test.assertTrue(player.getMaxHealth() == baseHealth + 2 && effect != null && effect.getDuration() == 600,
                    "Seasoning failed to apply on each use or duplicated the permanent bonus");
            test.assertTrue(player.hasEffect(MobEffects.REGENERATION)
                    && player.getEffect(MobEffects.REGENERATION).getDuration() == 240,
                    "Flavored San Zhi lost its regular serving bonus");
            player.removeEffect(MobEffects.NIGHT_VISION);
        }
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
        flavored.copy().finishUsingItem(level, respawned);
        test.assertTrue(respawned.getMaxHealth() == baseHealth + 2, "Re-eating after death stacked the bonus");
    }

    private static FakePlayer player(ServerLevel level) {
        return new FakePlayer(level, new GameProfile(UUID.randomUUID(), "cook-check"));
    }
}
