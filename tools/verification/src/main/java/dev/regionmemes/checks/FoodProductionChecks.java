package dev.regionmemes.checks;

import com.mojang.authlib.GameProfile;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.FoodSourceEntity;
import dev.regionalmemes.cooking.FoodSources;
import dev.regionalmemes.cooking.Kitchen;
import dev.regionalmemes.cooking.KitchenUtensilEntity;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestSequence;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.LayeredCauldronBlock;
import net.minecraft.world.level.block.entity.ComparatorBlockEntity;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.neoforge.common.util.FakePlayer;

final class FoodProductionChecks {
    private static final BlockPos WASH = new BlockPos(2, 2, 3), BOWL = WASH.east(), BOARD = BOWL.east(), POT = BOARD.east();
    private static final BlockPos RACK = POT.east(), VAT = RACK.east(), PRESS = VAT.east(), WOK = PRESS.east();
    private static final BlockPos WATER = WASH.south();

    private static Item item(String name) {
        return BuiltInRegistries.ITEM.getValue(Identifier.parse(name.contains(":") ? name : "regional_memes:" + name));
    }
    private static ItemStack stack(String name, int count) { return new ItemStack(item(name), count); }

    /** Only raw supplies enter the pantry. Every intermediate is taken from an actual kitchen output slot. */
    private static final class Line {
        final GameTestHelper test;
        final GameTestSequence sequence;
        final FakePlayer cook;
        final Map<Item, ItemStack> pantry = new HashMap<>();
        CookingMenu menu;

        Line(GameTestHelper test) {
            this.test = test;
            sequence = test.startSequence();
            cook = new FakePlayer(test.getLevel(), new GameProfile(UUID.randomUUID(), "food-chain"));
        }
        void add(ItemStack value) {
            if (value.isEmpty()) return;
            var stock = pantry.get(value.getItem());
            if (stock == null || stock.isEmpty()) pantry.put(value.getItem(), value.copy());
            else {
                test.assertTrue(ItemStack.isSameItemSameComponents(stock, value), "Mixed unlike batches " + value);
                stock.grow(value.getCount());
            }
        }
        ItemStack take(String name, int count) {
            var stock = pantry.get(item(name));
            test.assertTrue(stock != null && stock.getCount() >= count, "Missing harvested input " + name);
            return stock.split(count);
        }
        void batch(BlockPos pos, String main, int count, String extra, String product, int yield) {
            sequence.thenExecute(() -> {
                var at = test.absolutePos(pos);
                cook.setPos(Vec3.atCenterOf(at.above()));
                var provider = test.getLevel().getBlockState(at).getMenuProvider(test.getLevel(), at);
                menu = (CookingMenu) provider.createMenu(1, cook.getInventory(), cook);
                if (pos.equals(WASH) && !test.getBlockState(WATER).is(Blocks.WATER_CAULDRON)) {
                    test.setBlock(WATER, Blocks.WATER_CAULDRON.defaultBlockState().setValue(LayeredCauldronBlock.LEVEL, 3));
                }
                var primary = take(main, count);
                test.assertTrue(menu.getSlot(0).mayPlace(primary), "Rejected main ingredient " + main);
                menu.getSlot(0).set(primary);
                if (extra != null) {
                    var side = take(extra, 1);
                    test.assertTrue(menu.getSlot(1).mayPlace(side), "Rejected seasoning " + extra);
                    menu.getSlot(1).set(side);
                }
                test.assertTrue(menu.clickMenuButton(cook, CookingMenu.START), "Could not start " + product);
            }).thenWaitUntil(() -> test.assertTrue(!menu.getSlot(2).getItem().isEmpty(), "Waiting for " + product))
              .thenExecute(() -> {
                var out = menu.getSlot(2).remove(64);
                test.assertTrue(out.is(item(product)) && out.getCount() == yield, "Unexpected output " + out + " for " + product);
                test.assertTrue(menu.getSlot(0).getItem().isEmpty() && menu.getSlot(1).getItem().isEmpty(), "Wrong input count for " + product);
                add(out);
                add(menu.getSlot(3).remove(64));
            });
        }
    }

    static void menu(GameTestHelper test) {
        Block[] blocks = {Kitchen.BASKET.get(), Kitchen.BOWL.get(), Kitchen.BOARD.get(), Kitchen.POT.get(),
                RegionalMemes.DRYING_RACK.get(), RegionalMemes.BREWING_BARREL.get(), Kitchen.PRESS.get(), Kitchen.WOK.get()};
        for (int i = 0; i < blocks.length; i++) test.setBlock(WASH.east(i), blocks[i]);
        test.setBlock(POT.below(), Blocks.CAMPFIRE);
        test.setBlock(WOK.below(), Blocks.CAMPFIRE);
        var line = new Line(test);
        for (var material : List.of(stack("soybean", 8), stack("salt", 3), stack("minecraft:wheat", 5), stack("minecraft:water_bucket", 10),
                stack("minecraft:glass_bottle", 3), stack("minecraft:pumpkin_seeds", 4), stack("rat", 1), stack("cicada_nymph", 1),
                stack("minecraft:cod", 1), stack("minecraft:porkchop", 1), stack("minecraft:glow_berries", 1))) line.add(material);
        var filling = new ItemStack(Items.CARROT);
        filling.set(DataComponents.CUSTOM_NAME, Component.literal("harvest carrot"));
        line.add(filling);
        for (int i = 0; i < 2; i++) {
            line.batch(WASH, "soybean", 4, null, "soaked_soybeans", 4);
            line.batch(POT, "soaked_soybeans", 4, "minecraft:water_bucket", "cooked_soybeans", 4);
            line.batch(BOWL, "salt", 1, "minecraft:water_bucket", "brine_bucket", 1);
        }
        line.batch(BOARD, "cooked_soybeans", 4, null, "bean_brick", 1);
        line.batch(RACK, "bean_brick", 1, null, "mature_bean_brick", 1);
        line.batch(VAT, "mature_bean_brick", 1, "brine_bucket", "soybean_paste", 2);
        for (int i = 0; i < 4; i++) line.batch(BOWL, "minecraft:wheat", 1, null, "wheat_flour", 1);
        line.batch(BOARD, "cooked_soybeans", 2, "wheat_flour", "soy_wheat_cake", 1);
        line.batch(RACK, "soy_wheat_cake", 1, null, "soy_koji", 1);
        line.batch(VAT, "soy_koji", 1, "brine_bucket", "soy_mash", 1);
        line.batch(PRESS, "soy_mash", 1, "minecraft:glass_bottle", "soy_sauce", 1);
        line.batch(POT, "minecraft:wheat", 1, "minecraft:water_bucket", "grain_mash", 1);
        line.batch(VAT, "grain_mash", 1, null, "grain_wine", 1);
        line.batch(VAT, "grain_wine", 1, null, "vinegar_mash", 1);
        line.batch(PRESS, "vinegar_mash", 1, "minecraft:glass_bottle", "vinegar", 1);
        line.batch(WASH, "rat", 1, null, "washed_rat", 1);
        line.batch(BOWL, "soy_sauce", 1, "minecraft:glow_berries", "dipping_sauce", 1);
        line.batch(BOARD, "washed_rat", 1, "dipping_sauce", "san_zhi", 1);
        line.batch(RACK, "minecraft:cod", 1, null, "dried_cod", 1);
        line.batch(WASH, "dried_cod", 1, null, "soaked_cod", 1);
        line.batch(POT, "soaked_cod", 1, "soybean_paste", "stinky_fish", 1);
        line.batch(VAT, "minecraft:porkchop", 1, "salt", "salted_pork", 1);
        line.sequence.thenExecute(() -> test.setBlock(RACK.below(), Blocks.CAMPFIRE));
        line.batch(RACK, "salted_pork", 1, "soybean_paste", "smoked_pork", 1);
        line.batch(POT, "smoked_pork", 1, "minecraft:water_bucket", "cured_meat", 1);
        line.batch(BOARD, "wheat_flour", 3, "minecraft:water_bucket", "dough", 1);
        line.batch(BOARD, "dough", 1, null, "dumpling_wrapper", 3);
        line.batch(BOARD, "dumpling_wrapper", 1, "minecraft:carrot", "raw_dumpling", 1);
        line.batch(POT, "raw_dumpling", 1, "minecraft:water_bucket", "table_dumpling", 1);
        line.batch(WASH, "cicada_nymph", 1, null, "washed_cicada", 1);
        line.batch(PRESS, "minecraft:pumpkin_seeds", 4, "minecraft:glass_bottle", "seed_oil", 1);
        line.batch(WOK, "washed_cicada", 1, "seed_oil", "fried_cicada", 1);
        line.sequence.thenExecute(() -> {
            var dumpling = line.pantry.get(RegionalMemes.TABLE_DUMPLING_ITEM.get());
            test.assertTrue(ItemStack.matches(dumpling.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyOne(), filling), "Filling lost");
            test.assertTrue(line.pantry.get(item("cured_meat")).has(DataComponents.POTION_CONTENTS) && line.pantry.get(item("san_zhi")).has(DataComponents.POTION_CONTENTS), "Flavors lost");
            test.assertTrue(line.pantry.get(Items.BUCKET).getCount() == 8 && line.pantry.get(Items.GLASS_BOTTLE).getCount() == 2, "Vessel conservation");
        }).thenSucceed();
    }

    static void sources(GameTestHelper test) {
        test.setBiome(Biomes.OCEAN);
        test.setTime(6000);
        var hutch = new BlockPos(2, 2, 2);
        var roots = new BlockPos(3, 2, 7);
        var trap = new BlockPos(8, 2, 7);
        var pan = new BlockPos(8, 2, 4);
        var dryTreeBed = new BlockPos(8, 2, 11);
        var inlandTrap = new BlockPos(11, 2, 11);
        var roofedPan = new BlockPos(2, 2, 10);
        var crop = new BlockPos(5, 2, 3);
        test.setBlock(hutch, FoodSources.RAT_HUTCH.get());
        test.setBlock(roots.below(), Blocks.DIRT);
        test.setBlock(roots, FoodSources.CICADA_BED.get());
        test.setBlock(roots.east(), Blocks.OAK_LOG);
        test.setBlock(roots.east().above(), Blocks.OAK_LOG);
        test.setBlock(roots.east().above(2), Blocks.OAK_LEAVES.defaultBlockState().setValue(BlockStateProperties.DISTANCE, 1));
        for (var p : BlockPos.betweenClosed(trap.offset(-1, -1, -1), trap.offset(1, 0, 1))) test.setBlock(p, Blocks.WATER);
        test.setBlock(trap, FoodSources.FISH_TRAP.get().defaultBlockState().setValue(BlockStateProperties.WATERLOGGED, true));
        test.setBlock(pan, FoodSources.SALT_PAN.get());
        test.setBlock(pan.east(), Blocks.WATER);
        test.setBlock(roofedPan, FoodSources.SALT_PAN.get());
        test.setBlock(roofedPan.west(), Blocks.WATER);
        test.setBlock(roofedPan.above(), Blocks.STONE);
        test.setBlock(inlandTrap, FoodSources.FISH_TRAP.get().defaultBlockState().setValue(BlockStateProperties.WATERLOGGED, true));
        test.setBlock(dryTreeBed.below(), Blocks.DIRT);
        test.setBlock(dryTreeBed.east(), Blocks.OAK_LOG);
        test.setBlock(dryTreeBed, FoodSources.CICADA_BED.get());
        test.setBlock(crop.below(), Blocks.FARMLAND);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, RegionalMemes.SOYBEAN.toStack());
        var soil = test.absolutePos(crop.below());
        test.useBlock(crop.below(), player, new BlockHitResult(Vec3.atCenterOf(soil).add(0, 0.49, 0), Direction.UP, soil, false));
        test.assertTrue(test.getBlockState(crop).is(FoodSources.SOY_CROP.get()), "Soybean did not plant on farmland");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BONE_MEAL, 8));
        for (int i = 0; i < 8 && test.getBlockState(crop).getValue(CropBlock.AGE) < 7; i++) test.useBlock(crop, player);
        test.assertTrue(test.getBlockState(crop).getValue(CropBlock.AGE) == 7, "Bone meal did not ripen the soybeans");
        test.getLevel().destroyBlock(test.absolutePos(crop), true);
        test.assertItemEntityPresent(RegionalMemes.SOYBEAN.get(), crop, 2);
        var mouse = test.getBlockEntity(hutch, FoodSourceEntity.class);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack("rat", 2));
        test.useBlock(hutch, player);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS));
        test.useBlock(hutch, player);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack("cicada_egg_twig", 1));
        test.useBlock(roots, player);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack("cicada_egg_twig", 1));
        test.useBlock(dryTreeBed, player);
        test.assertTrue(mouse.getItem(0).getCount() == 2 && mouse.getItem(1).is(Items.WHEAT_SEEDS), "Breeding supplies were not inserted by hand");
        test.runAfterDelay(400, () -> {
            ReleaseChecks.reload(test, roots);
            ReleaseChecks.reload(test, hutch);
        });
        test.runAfterDelay(2500, () -> {
            var mice = test.getBlockEntity(hutch, FoodSourceEntity.class);
            var insects = test.getBlockEntity(roots, FoodSourceEntity.class);
            test.assertTrue(mice.getItem(0).getCount() == 2 && mice.getItem(1).isEmpty() && mice.getItem(2).getCount() == 1, "Hutch did not preserve parents, feed or progress");
            test.assertTrue(insects.getItem(2).is(item("cicada_nymph")) && insects.getItem(3).is(item("cicada_egg_twig")), "Cicada harvest and propagation");
            test.assertTrue(test.getBlockEntity(trap, FoodSourceEntity.class).getItem(2).is(Items.COD), "Open sea trap did not catch cod");
            test.assertTrue(test.getBlockEntity(pan, FoodSourceEntity.class).getItem(2).is(item("salt")), "Sunny coastal salt pan did not crystallize");
            for (var invalid : List.of(dryTreeBed, inlandTrap, roofedPan)) {
                test.assertTrue(test.getBlockEntity(invalid, FoodSourceEntity.class).getItem(2).isEmpty(), "Missing habitat at " + invalid);
            }
            test.succeed();
        });
    }

    static void redstone(GameTestHelper test) {
        var bowl = new BlockPos(5, 3, 5);
        var side = bowl.east();
        var cmp = bowl.south();
        var bottom = bowl.below();
        var wok = new BlockPos(9, 3, 8);
        var landing = wok.east();
        test.setBlock(wok.below(), Blocks.CAMPFIRE);
        test.setBlock(wok, Kitchen.WOK.get());
        test.setBlock(landing, Kitchen.COUNTER.get());
        test.setBlock(landing.below(), Blocks.HOPPER);
        var hot = test.getBlockEntity(wok, KitchenUtensilEntity.class);
        hot.setItem(0, stack("washed_cicada", 1));
        hot.setItem(1, RegionalMemes.SEED_OIL.toStack());
        test.setBlock(wok.west(), Blocks.REDSTONE_BLOCK);
        test.setBlock(bowl, Kitchen.BOWL.get());
        test.setBlock(bowl.above(), Blocks.HOPPER);
        test.setBlock(side, Blocks.HOPPER.defaultBlockState().setValue(BlockStateProperties.FACING_HOPPER, Direction.WEST));
        test.setBlock(bottom, Blocks.HOPPER);
        test.setBlock(bottom.west(), Blocks.REDSTONE_BLOCK);
        test.setBlock(cmp.below(), Blocks.STONE);
        test.setBlock(cmp, Blocks.COMPARATOR.defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.NORTH));
        test.getBlockEntity(bowl.above(), HopperBlockEntity.class).setItem(0, new ItemStack(Items.HONEY_BOTTLE, 2));
        test.getBlockEntity(side, HopperBlockEntity.class).setItem(0, new ItemStack(Items.GLOW_BERRIES, 2));
        var station = test.getBlockEntity(bowl, KitchenUtensilEntity.class);
        test.runAfterDelay(40, () -> {
            test.assertTrue(station.getItem(0).getCount() == 2 && station.getItem(1).getCount() == 2 && station.getItem(2).isEmpty(), "Hopper sides or unexpected autostart");
            test.setBlock(bowl.west(), Blocks.REDSTONE_BLOCK);
        });
        test.runAfterDelay(125, () -> {
            test.assertTrue(station.getItem(2).getCount() == 1 && station.getItem(3).is(Items.GLASS_BOTTLE)
                    && test.getBlockEntity(cmp, ComparatorBlockEntity.class).getOutputSignal() == 15, "Pulse, bottle or comparator");
            ReleaseChecks.reload(test, bowl);
        });
        test.runAfterDelay(190, () -> {
            test.assertTrue(test.getBlockEntity(bowl, KitchenUtensilEntity.class).getItem(0).getCount() == 1, "Steady power repeated after reload");
            test.setBlock(bowl.west(), Blocks.AIR);
            test.setBlock(bottom.west(), Blocks.AIR);
        });
        test.runAfterDelay(230, () -> {
            var hopper = test.getBlockEntity(bottom, HopperBlockEntity.class);
            test.assertTrue(hopper.countItem(RegionalMemes.DIPPING_SAUCE.get()) == 1 && hopper.countItem(Items.GLASS_BOTTLE) == 1
                    && test.getBlockEntity(cmp, ComparatorBlockEntity.class).getOutputSignal() == 0, "Downward extraction or comparator reset");
            test.setBlock(bowl.west(), Blocks.REDSTONE_BLOCK);
        });
        test.runAfterDelay(333, () -> {
            var hopper = test.getBlockEntity(bottom, HopperBlockEntity.class);
            test.assertTrue(hopper.countItem(RegionalMemes.DIPPING_SAUCE.get()) == 2 && hopper.countItem(Items.GLASS_BOTTLE) == 2, "Second edge did not complete a batch");
            var plated = test.getBlockEntity(landing.below(), HopperBlockEntity.class);
            test.assertTrue(plated.countItem(RegionalMemes.FRIED_CICADA.get()) == 1 && plated.countItem(Items.GLASS_BOTTLE) == 1
                    && hot.getItem(2).isEmpty(), "Counter failed to collect from wok above its heat source");
            test.succeed();
        });
    }
}
