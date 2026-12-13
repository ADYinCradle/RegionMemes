package dev.regionmemes.checks;

import com.mojang.authlib.GameProfile;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.BrewingBarrelBlock;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.CookingRecipe.Technique;
import dev.regionalmemes.cooking.Kitchen;
import dev.regionalmemes.drying.DryingRackBlock;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

final class RegionalKitchenChecks {
    private static final BlockPos BOWL = new BlockPos(0, 2, 0);
    private static final BlockPos BOARD = BOWL.east(), RACK = BOWL.south(), BARREL = RACK.east(), WOK = BARREL.east();
    private static final BlockPos TABLE = BOWL.above(2);
    private static final BlockPos OLD_RACK = BOWL.east(4), OLD_BARREL = OLD_RACK.south();

    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var cook = new FakePlayer(level, new GameProfile(UUID.randomUUID(), "kitchen-check"));
        cook.setPos(Vec3.atCenterOf(test.absolutePos(BOARD).above()));
        test.setBlock(BOWL, Kitchen.BOWL.get());
        test.setBlock(BOARD, Kitchen.BOARD.get());
        test.setBlock(RACK, RegionalMemes.DRYING_RACK.get());
        test.setBlock(BARREL, RegionalMemes.BREWING_BARREL.get());
        test.setBlock(WOK, Kitchen.WOK.get());
        var pressPos = RACK.south();
        var potPos = WOK.south();
        test.setBlock(pressPos, Kitchen.PRESS.get());
        test.setBlock(potPos.below(), Blocks.CAMPFIRE);
        test.setBlock(potPos, Kitchen.POT.get());
        var press = open(test, pressPos, cook);
        var pot = open(test, potPos, cook);
        var bowl = open(test, BOWL, cook);
        var board = open(test, BOARD, cook);
        var barrel = open(test, BARREL, cook);
        test.assertTrue(bowl.tabs().stream().map(CookingMenu.Tab::method).distinct().count() == 7, "All seven utensils must share a kitchen");
        var namedHoney = new ItemStack(Items.HONEY_BOTTLE);
        namedHoney.set(DataComponents.CUSTOM_NAME, Component.literal("test filling"));
        set(board, new ItemStack(Items.WHEAT, 3), namedHoney.copy());
        test.assertTrue(!start(board, cook), "Raw wheat bypassed milling");
        set(board, new ItemStack(ReleaseChecks.item("dumpling_wrapper"), 2), ItemStack.EMPTY);
        board.broadcastChanges();
        test.assertTrue(board.action() == Technique.WRAP, "Board did not identify a wrapper");
        board.getSlot(1).set(namedHoney.copy());
        test.assertTrue(start(board, cook), "Could not wrap edible filling");
        set(press, new ItemStack(Items.PUMPKIN_SEEDS, 5), new ItemStack(Items.GLASS_BOTTLE));
        test.assertTrue(start(press, cook), "Could not press seed oil");
        set(barrel, RegionalMemes.SOYBEAN.toStack(4), new ItemStack(Items.WATER_BUCKET));
        test.assertTrue(!start(barrel, cook), "Skipped soybean preparation");
        set(barrel, new ItemStack(ReleaseChecks.item("mature_bean_brick"), 2), new ItemStack(ReleaseChecks.item("brine_bucket")));
        test.assertTrue(start(barrel, cook), "Could not ferment soybean paste");
        checkLegacy(test);

        test.runAfterDelay(30, () -> {
            var legacyFish = open(test, OLD_RACK, cook);
            var legacySauce = open(test, OLD_BARREL, cook);
            test.assertTrue(item(legacyFish, 2).is(RegionalMemes.STINKY_FISH.get()) && item(legacyFish, 0).isEmpty(), "Old rack batch did not resume");
            test.assertTrue(item(legacySauce, 2).is(RegionalMemes.SOY_SAUCE.get()) && item(legacySauce, 0).isEmpty(), "Old barrel batch did not resume");
            ReleaseChecks.reload(test, BARREL);
        });
        test.runAfterDelay(64, () -> {
            var dish = board.getSlot(2).remove(1);
            var filling = dish.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyOne();
            test.assertTrue(dish.is(ReleaseChecks.item("raw_dumpling")) && ItemStack.matches(filling, namedHoney)
                    && item(board, 0).getCount() == 1 && item(board, 3).isEmpty(), "Filling components/count or container duplicated");
            set(pot, dish, new ItemStack(Items.WATER_BUCKET));
            test.assertTrue(start(pot, cook), "Raw dumpling did not boil");
        });
        test.runAfterDelay(149, () -> {
            var dish = pot.getSlot(2).remove(1);
            test.assertTrue(dish.is(RegionalMemes.TABLE_DUMPLING_ITEM.get()) &&
                    ItemStack.matches(dish.get(DataComponents.CONTAINER).copyOne(), namedHoney), "Boiling lost filling");
            test.assertTrue(!dish.has(DataComponents.FOOD) && dish.has(DataComponents.LORE)
                    && dish.get(DataComponents.LORE).lines().size() >= 3, "Dumpling needs serving info and must stay placeable");
            pot.getSlot(3).remove(1);
            test.setBlock(TABLE.below(), Blocks.STONE);
            var top = test.absolutePos(TABLE.below());
            cook.setItemInHand(InteractionHand.MAIN_HAND, dish);
            var hit = new BlockHitResult(Vec3.atCenterOf(top).add(0, 0.5, 0), Direction.UP, top, false);
            RegionalMemes.TABLE_DUMPLING_ITEM.get().place(new BlockPlaceContext(new UseOnContext(cook, InteractionHand.MAIN_HAND, hit)));
            test.assertTrue(test.getBlockState(TABLE).is(RegionalMemes.TABLE_DUMPLING_BLOCK.get()), "Kitchen dumpling not placeable");
            ReleaseChecks.reload(test, TABLE);
            var luck = cook.getAttributeValue(Attributes.LUCK);
            cook.getFoodData().setFoodLevel(6);
            level.getBlockState(test.absolutePos(TABLE)).useWithoutItem(level, cook, hit.withPosition(test.absolutePos(TABLE)));
            test.assertTrue(test.getBlockState(TABLE).isAir() && cook.getFoodData().getFoodLevel() > 6
                    && cook.getInventory().countItem(Items.GLASS_BOTTLE) == 1, "Placed dish lost its filling or bottle");
            var plateKey = Identifier.parse("regional_memes:dish/regional_memes/table_dumpling");
            test.assertTrue(cook.getAttribute(Attributes.LUCK).hasModifier(plateKey)
                    && cook.getAttributeValue(Attributes.LUCK) == luck + 1 && cook.hasEffect(MobEffects.ABSORPTION)
                    && cook.getEffect(MobEffects.ABSORPTION).getDuration() == 1800, "Missing placed dumpling bonuses");

            // The same dish can be eaten directly or as filling. Neither it nor the plate may stack.
            cook.removeEffect(MobEffects.ABSORPTION);
            var jump = cook.getAttributeValue(Attributes.JUMP_STRENGTH);
            RegionalMemes.FRIED_CICADA.toStack().finishUsingItem(level, cook);
            var afterCicada = cook.getAttributeValue(Attributes.JUMP_STRENGTH);
            test.assertTrue(afterCicada > jump, "Direct first taste failed");
            cook.removeEffect(MobEffects.SPEED);
            cook.getFoodData().setFoodLevel(20);
            var second = RegionalMemes.TABLE_DUMPLING_ITEM.toStack();
            second.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(RegionalMemes.FRIED_CICADA.toStack())));
            cook.setItemInHand(InteractionHand.MAIN_HAND, second);
            RegionalMemes.TABLE_DUMPLING_ITEM.get().place(new BlockPlaceContext(new UseOnContext(cook, InteractionHand.MAIN_HAND, hit)));
            level.getBlockState(test.absolutePos(TABLE)).useWithoutItem(level, cook, hit.withPosition(test.absolutePos(TABLE)));
            test.assertTrue(test.getBlockState(TABLE).isAir() && cook.hasEffect(MobEffects.ABSORPTION)
                    && cook.hasEffect(MobEffects.SPEED) && cook.getAttributeValue(Attributes.LUCK) == luck + 1
                    && cook.getAttributeValue(Attributes.JUMP_STRENGTH) == afterCicada,
                    "Changing filling stacked a bonus or failed to reapply the dish and filling effects");
        });
        test.runAfterDelay(86, () -> {
            var oil = press.getSlot(2).remove(1);
            test.assertTrue(oil.is(RegionalMemes.SEED_OIL.get()) && item(press, 0).getCount() == 1 && item(press, 3).isEmpty(), "Oil yield");
            var wok = open(test, WOK, cook);
            var cicada = BuiltInRegistries.ITEM.getValue(Identifier.parse("regional_memes:washed_cicada"));
            set(wok, new ItemStack(cicada), oil);
            test.assertTrue(!start(wok, cook), "Cold wok started");
            test.setBlock(WOK.below(), Blocks.CAMPFIRE);
            test.assertTrue(start(wok, cook), "Hot wok failed to start");
        });
        test.runAfterDelay(106, () -> test.setBlock(WOK.below(), Blocks.CAMPFIRE.defaultBlockState().setValue(BlockStateProperties.LIT, false)));
        test.runAfterDelay(180, () -> {
            ReleaseChecks.reload(test, WOK);
            var wok = open(test, WOK, cook);
            wok.broadcastChanges();
            test.assertTrue(wok.working() && wok.needsHeat() && wok.progress(80) > 0 && wok.progress(80) < 40
                    && item(wok, 2).isEmpty(), "Frying did not pause or persist without heat");
            test.setBlock(WOK.below(), Blocks.CAMPFIRE);
        });
        test.runAfterDelay(259, () -> {
            var wok = open(test, WOK, cook);
            var fried = item(wok, 2);
            test.assertTrue(fried.is(RegionalMemes.FRIED_CICADA.get()) && fried.has(DataComponents.CONSUMABLE)
                    && item(wok, 3).is(Items.GLASS_BOTTLE), "Frying yield or oil bottle");
        });
        test.runAfterDelay(605, () -> {
            var restored = open(test, BARREL, cook);
            var paste = restored.getSlot(2).remove(2);
            test.assertTrue(paste.is(RegionalMemes.SOYBEAN_PASTE.get()) && paste.getCount() == 2
                    && item(restored, 3).is(Items.BUCKET) && item(restored, 0).getCount() == 1, "Fermentation yield or bucket");
            var rack = open(test, RACK, cook);
            test.setBlock(RACK.below(), Blocks.CAMPFIRE);
            set(rack, new ItemStack(ReleaseChecks.item("salted_pork")), paste.split(1));
            test.assertTrue(start(rack, cook), "Could not season the Hunan dish with Northeast soybean paste");
            set(bowl, paste, ItemStack.EMPTY);
            test.assertTrue(start(bowl, cook), "Soybean paste cannot be used for dipping sauce");
        });
        test.runAfterDelay(850, () -> {
            set(pot, open(test, RACK, cook).getSlot(2).remove(1), new ItemStack(Items.WATER_BUCKET));
            test.assertTrue(start(pot, cook), "Smoked meat did not cook");
        });
        test.runAfterDelay(958, () -> {
            var meat = item(pot, 2);
            test.assertTrue(meat.is(RegionalMemes.CURED_MEAT.get()) && item(bowl, 2).is(RegionalMemes.DIPPING_SAUCE.get()), "Cross-region recipes");
            var armor = cook.getAttributeValue(Attributes.ARMOR);
            meat.copy().finishUsingItem(level, cook);
            test.assertTrue(cook.hasEffect(MobEffects.HASTE) && cook.getEffect(MobEffects.HASTE).getDuration() == 600, "Seasoning has no eating effect");
            test.assertTrue(cook.getAttributeValue(Attributes.ARMOR) == armor + 1 && cook.hasEffect(MobEffects.RESISTANCE),
                    "Seasoned pork lost its base effects");
            cook.removeEffect(MobEffects.RESISTANCE);
            RegionalMemes.CURED_MEAT.toStack().finishUsingItem(level, cook);
            test.assertTrue(cook.getAttributeValue(Attributes.ARMOR) == armor + 1 && cook.hasEffect(MobEffects.RESISTANCE),
                    "Plain and seasoned pork must share the same first-taste key");
            test.succeed();
        });
    }

    private static void checkLegacy(GameTestHelper test) {
        var level = test.getLevel();
        test.setBlock(OLD_RACK, RegionalMemes.DRYING_RACK.get().defaultBlockState().setValue(DryingRackBlock.LOAD, DryingRackBlock.Load.FISH));
        test.setBlock(OLD_BARREL, RegionalMemes.BREWING_BARREL.get().defaultBlockState().setValue(BrewingBarrelBlock.STAGE, BrewingBarrelBlock.Stage.BREWING));
        for (var relative : List.of(OLD_RACK, OLD_BARREL)) {
            var pos = test.absolutePos(relative);
            var data = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            if (relative.equals(OLD_RACK)) data.store("contents", ItemStack.CODEC, new ItemStack(Items.COD));
            else {
                data.store("ingredient", ItemStack.CODEC, RegionalMemes.SOYBEAN.toStack());
                data.store("result", ItemStack.CODEC, RegionalMemes.SOY_SAUCE.toStack());
            }
            data.putLong("ready_at", level.getGameTime() + 15);
            var nbt = level.getBlockEntity(pos).saveWithFullMetadata(level.registryAccess());
            nbt.merge(data.buildResult());
            var restored = BlockEntity.loadStatic(pos, level.getBlockState(pos), nbt, level.registryAccess());
            level.removeBlockEntity(pos);
            level.setBlockEntity(restored);
        }
    }

    private static ItemStack item(CookingMenu menu, int slot) { return menu.getSlot(slot).getItem(); }
    private static void set(CookingMenu menu, ItemStack primary, ItemStack secondary) {
        menu.getSlot(0).set(primary);
        menu.getSlot(1).set(secondary);
    }
    private static boolean start(CookingMenu menu, FakePlayer player) { return menu.clickMenuButton(player, CookingMenu.START); }
    private static CookingMenu open(GameTestHelper test, BlockPos relative, FakePlayer cook) {
        var pos = test.absolutePos(relative);
        return (CookingMenu) test.getLevel().getBlockState(pos).getMenuProvider(test.getLevel(), pos).createMenu(1, cook.getInventory(), cook);
    }
}
