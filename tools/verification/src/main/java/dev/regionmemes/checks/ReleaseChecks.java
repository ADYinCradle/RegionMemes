package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.BrewingBarrelBlock.Stage;
import dev.regionalmemes.cooking.BrewingBarrelBlock;
import dev.regionalmemes.drying.DryingRackBlock.Load;
import dev.regionalmemes.drying.DryingRackBlock;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod("regionmemes_checks")
public final class ReleaseChecks {
    private static final BlockPos RACK = new BlockPos(0, 1, 0);

    public ReleaseChecks(IEventBus bus) {
        var tests = DeferredRegister.create(Registries.TEST_FUNCTION, "regionmemes_checks");
        tests.register("rack_cycle", () -> ReleaseChecks::cycle);
        tests.register("ingredients_and_drops", () -> ReleaseChecks::ingredients);
        tests.register("creative_and_recipe", () -> ReleaseChecks::creativeAndRecipe);
        tests.register("guangdong_cooking", () -> CookingChecks::cook);
        tests.register("regional_kitchen", () -> RegionalKitchenChecks::run);
        tests.register("regional_tasting", () -> RegionalTastingChecks::run);
        tests.register("six_menu_chains", () -> FoodProductionChecks::menu);
        tests.register("food_sources", () -> FoodProductionChecks::sources);
        tests.register("kitchen_redstone", () -> FoodProductionChecks::redstone);
        tests.register("barrel_brewing", () -> ReleaseChecks::barrelBrewing);
        tests.register("infantry_combat", () -> ReleaseChecks::infantryCombat);
        tests.register(bus);
    }

    private static void infantryCombat(GameTestHelper test) {
        for (int x = 0; x <= 4; x++) {
            test.setBlock(new BlockPos(x, 0, 0), Blocks.STONE);
        }
        var infantry = test.spawn(Beatjap.JAPANESE_SOLDIER.get(), new BlockPos(0, 1, 0));
        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(3, 1, 0));
        var attacker = test.spawnWithNoFreeWill(EntityTypes.PIG, new BlockPos(4, 1, 0));
        float startingHealth = villager.getHealth();

        test.startSequence()
                .thenWaitUntil(() -> {
                    test.assertTrue(infantry.getTarget() == villager, "Infantry did not target a villager");
                    test.assertTrue(villager.getHealth() == startingHealth - 3.0F, "Infantry did not land its melee attack");
                })
                .thenExecute(() -> {
                    var level = test.getLevel();
                    test.assertTrue(infantry.hurtServer(level, level.damageSources().mobAttack(attacker), 1.0F),
                            "Infantry did not take damage from the attacker");
                })
                .thenWaitUntil(() -> test.assertTrue(infantry.getTarget() == attacker,
                        "Infantry did not prioritize retaliation over its previous target"))
                .thenSucceed();
    }

    private static void use(GameTestHelper test, Player player, BlockPos pos) {
        ServerLevel level = test.getLevel();
        BlockPos absolute = test.absolutePos(pos);
        var hit = new BlockHitResult(Vec3.atCenterOf(absolute), Direction.UP, absolute, false);
        level.getBlockState(absolute).useItemOn(player.getMainHandItem(), level, player, InteractionHand.MAIN_HAND, hit);
    }

    static void reload(GameTestHelper test, BlockPos relative) {
        var level = test.getLevel();
        var pos = test.absolutePos(relative);
        var original = level.getBlockEntity(pos);
        var saved = original.saveWithFullMetadata(level.registryAccess());
        var restored = BlockEntity.loadStatic(pos, level.getBlockState(pos), saved, level.registryAccess());
        test.assertTrue(restored != null, "Saved block entity failed to load");
        level.removeBlockEntity(pos);
        level.setBlockEntity(restored);
    }

    static Item item(String id) {
        return BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath("regional_memes", id));
    }

    private static void barrelBrewing(GameTestHelper test) {
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var first = new BlockPos(1, 1, 1);
        var vinegar = first.east(2);
        var spare = first.south(2);
        checkSoybeanDrop(test);
        for (var pos : List.of(first, vinegar, spare)) test.setBlock(pos, RegionalMemes.BREWING_BARREL.get());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS));
        use(test, player, first);
        test.assertTrue(player.getMainHandItem().getCount() == 1 && test.getBlockState(first).getValue(BrewingBarrelBlock.STAGE) == Stage.EMPTY, "Accepted seeds");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item("grain_mash"), 2));
        use(test, player, first);
        use(test, player, first);
        test.assertTrue(player.getMainHandItem().getCount() == 1, "Consumed twice");
        use(test, player, spare);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item("grain_wine")));
        test.setBlock(vinegar.above(), Blocks.STONE);
        use(test, player, vinegar);
        test.assertTrue(!player.getMainHandItem().isEmpty(), "Acetified in sealed vessel");
        test.setBlock(vinegar.above(), Blocks.AIR);
        use(test, player, vinegar);
        reload(test, first);
        test.runAfterDelay(298, () -> {
            use(test, player, first);
            test.assertTrue(test.getBlockState(first).getValue(BrewingBarrelBlock.STAGE) == Stage.BREWING && player.getInventory().countItem(item("grain_wine")) == 0, "Collected early");
        });
        test.runAfterDelay(305, () -> {
            reload(test, vinegar);
            use(test, player, vinegar);
            use(test, player, vinegar);
            use(test, player, first);
            test.assertTrue(player.getInventory().countItem(item("vinegar_mash")) == 1 && player.getInventory().countItem(item("grain_wine")) == 1, "Wrong fermentation yields");
            test.getLevel().destroyBlock(test.absolutePos(spare), true);
            test.assertItemEntityCountIs(item("grain_wine"), spare, 1, 1);
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item("grain_mash")));
            use(test, player, first);
            test.getLevel().destroyBlock(test.absolutePos(first), true);
            test.assertItemEntityCountIs(item("grain_mash"), first, 1, 1);
            test.succeed();
        });
    }

    private static void checkSoybeanDrop(GameTestHelper test) {
        var level = test.getLevel();
        var grass = Blocks.SHORT_GRASS;
        var table = level.getServer().reloadableRegistries().getLootTable(grass.getLootTable().orElseThrow());
        var params = new LootParams.Builder(level)
                .withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(test.absolutePos(BlockPos.ZERO)))
                .withParameter(LootContextParams.BLOCK_STATE, grass.defaultBlockState())
                .withParameter(LootContextParams.TOOL, ItemStack.EMPTY)
                .create(LootContextParamSets.BLOCK);
        var random = RandomSource.create(14);
        for (int roll = 0; roll < 128; roll++) {
            if (table.getRandomItems(params, random).stream().anyMatch(stack -> stack.is(RegionalMemes.SOYBEAN.get()))) {
                return;
            }
        }
        test.fail("No survival source of soybeans in short grass loot");
    }

    private static void cycle(GameTestHelper test) {
        Player player = test.makeMockPlayer(GameType.SURVIVAL);
        var smoke = RACK.east(2);
        var rebuilt = RACK.south(2);
        for (var pos : List.of(RACK, smoke, rebuilt)) test.setBlock(pos, RegionalMemes.DRYING_RACK.get());
        test.setBlock(smoke.below(), Blocks.CAMPFIRE);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 2));
        use(test, player, RACK);
        use(test, player, RACK);
        test.assertTrue(player.getMainHandItem().getCount() == 1, "Busy rack consumed another fish");
        use(test, player, rebuilt);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item("salted_pork")));
        use(test, player, smoke);
        test.assertTrue(player.getMainHandItem().isEmpty(), "Rack did not take salted pork above smoke");
        reload(test, RACK);
        test.runAfterDelay(30, () -> {
            test.getLevel().destroyBlock(test.absolutePos(rebuilt), true);
            test.setBlock(rebuilt, RegionalMemes.DRYING_RACK.get());
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD));
            use(test, player, rebuilt);
        });
        test.runAfterDelay(197, () -> {
            test.assertTrue(test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.FISH, "Finished early");
            use(test, player, RACK);
            test.assertTrue(player.getInventory().countItem(item("dried_cod")) == 0, "Collected early");
        });
        test.runAfterDelay(203, () -> {
            test.assertTrue(test.getBlockState(rebuilt).getValue(DryingRackBlock.LOAD) == Load.FISH, "Old timer finished a new batch");
            use(test, player, RACK);
            use(test, player, RACK);
            test.assertTrue(player.getInventory().countItem(item("dried_cod")) == 1, "Wrong fish yield");
            test.assertTrue(test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.EMPTY, "Rack did not reset");
        });
        test.runAfterDelay(244, () -> {
            reload(test, smoke);
            use(test, player, smoke);
            test.assertTrue(player.getInventory().countItem(item("smoked_pork")) == 1, "Wrong smoked pork yield");
            test.getLevel().destroyBlock(test.absolutePos(rebuilt), true);
            test.assertItemEntityCountIs(item("dried_cod"), rebuilt, 2, 1);
            test.succeed();
        });
    }

    private static void ingredients(GameTestHelper test) {
        Player player = test.makeMockPlayer(GameType.SURVIVAL);
        test.setBlock(RACK, RegionalMemes.DRYING_RACK.get());
        for (Item item : List.of(Items.CARROT, Items.STICK, Items.ROTTEN_FLESH, Items.COOKED_COD, Items.PORKCHOP, RegionalMemes.CURED_MEAT.get(), RegionalMemes.STINKY_FISH.get())) {
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item));
            use(test, player, RACK);
            test.assertTrue(player.getMainHandItem().getCount() == 1 &&
                    test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.EMPTY, "Accepted " + item);
        }
        for (Item item : List.of(Items.COD, item("bean_brick"), item("soy_wheat_cake"))) {
            var held = new ItemStack(item);
            held.set(DataComponents.CUSTOM_NAME, Component.literal("test ingredient"));
            player.setItemInHand(InteractionHand.MAIN_HAND, held);
            use(test, player, RACK);
            Load expected = item == Items.COD ? Load.FISH : Load.CAKE;
            test.assertTrue(held.isEmpty() && test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == expected,
                    "Wrong processing for " + item);
            test.getLevel().destroyBlock(test.absolutePos(RACK), true);
            test.assertItemEntityCountIs(item, RACK, 2, 1);
            var drops = test.getLevel().getEntities(EntityTypes.ITEM, new AABB(test.absolutePos(RACK)).inflate(2),
                    drop -> drop.getItem().is(item));
            test.assertTrue(Component.literal("test ingredient").equals(drops.getFirst().getItem().get(DataComponents.CUSTOM_NAME)),
                    "Dismantling lost the input's components");
            test.assertItemEntityCountIs(RegionalMemes.DRYING_RACK_ITEM.get(), RACK, 2, 1);
            test.despawnItem(RACK, 2);
            test.setBlock(RACK, RegionalMemes.DRYING_RACK.get());
        }
        test.succeed();
    }

    private static void creativeAndRecipe(GameTestHelper test) {
        var level = test.getLevel();
        var parameters = new CreativeModeTab.ItemDisplayParameters(level.enabledFeatures(), false, level.registryAccess());
        checkTab(test, parameters, "shandong", List.of("cicada_nymph"));
        checkTab(test, parameters, "northeast", List.of("table_dumpling", "stinky_fish", "drying_rack"));
        checkTab(test, parameters, "hunan", List.of("cured_meat", "drying_rack"));
        checkTab(test, parameters, "guangdong", List.of("rat"));
        var rat = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "rat")).orElseThrow();
        var ratStack = new ItemStack(rat);
        test.assertTrue(rat.getClass() == Item.class && !ratStack.has(DataComponents.FOOD) && !ratStack.has(DataComponents.CONSUMABLE),
                "Guangdong rat should be a plain, non-consumable item");
        var stick = new ItemStack(Items.STICK);
        var grid = CraftingInput.of(3, 3, List.of(stick, new ItemStack(Items.STRING), stick, stick, ItemStack.EMPTY, stick,
                new ItemStack(Blocks.OAK_PLANKS), ItemStack.EMPTY, new ItemStack(Blocks.BIRCH_PLANKS)));
        var recipe = level.recipeAccess().getRecipeFor(RecipeType.CRAFTING, grid, level).orElseThrow();
        test.assertTrue(recipe.value().assemble(grid).is(RegionalMemes.DRYING_RACK_ITEM.get()), "Rack recipe");
        checkTab(test, parameters, "kitchenware", List.of("cooking_table", "cutting_board", "seasoning_bowl", "drying_rack", "wok", "brewing_barrel", "draining_basket", "stockpot", "hand_press"));
        var ingredients = BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(CreativeModeTabs.INGREDIENTS);
        ingredients.buildContents(parameters);
        DishTabChecks.verify(test, parameters, ingredients);
        for (var item : List.of(RegionalMemes.SOYBEAN, RegionalMemes.SOY_SAUCE, RegionalMemes.VINEGAR)) {
            test.assertTrue(ingredients.getDisplayItems().stream().anyMatch(stack -> stack.is(item.get())),
                    "Missing from vanilla Ingredients: " + item.getId());
        }
        var barrelGrid = CraftingInput.of(2, 1, List.of(new ItemStack(Blocks.BIRCH_SLAB), new ItemStack(Blocks.BARREL)));
        var barrelRecipe = level.recipeAccess().getRecipeFor(RecipeType.CRAFTING, barrelGrid, level).orElseThrow();
        test.assertTrue(barrelRecipe.value().assemble(barrelGrid).is(RegionalMemes.BREWING_BARREL_ITEM.get()), "Brewing barrel recipe");
        for (Item food : List.of(RegionalMemes.CURED_MEAT.get(), RegionalMemes.STINKY_FISH.get())) {
            var stack = new ItemStack(food);
            test.assertTrue(stack.has(DataComponents.FOOD) && stack.has(DataComponents.CONSUMABLE), "Inedible " + food);
        }
        test.succeed();
    }

    private static void checkTab(GameTestHelper test, CreativeModeTab.ItemDisplayParameters parameters, String region, List<String> ids) {
        var tab = BuiltInRegistries.CREATIVE_MODE_TAB.getOptional(Identifier.fromNamespaceAndPath("regional_memes", region)).orElseThrow();
        tab.buildContents(parameters);
        var actual = tab.getDisplayItems().stream().map(s -> BuiltInRegistries.ITEM.getKey(s.getItem()).toString()).toList();
        // Regional tabs can gain items independently. Kitchen entries follow the region's own items.
        var contents = new ArrayList<>(ids);
        switch (region) {
            case "shandong" -> contents.add("fried_cicada");
            case "guangdong" -> contents.addAll(List.of("dipping_sauce", "san_zhi", "soybean", "soy_sauce", "vinegar"));
            case "northeast", "hunan" -> {
                // Racks now belong to the separate kitchenware tab.
                contents.remove("drying_rack");
                if (region.equals("northeast")) contents.add("soybean_paste");
            }
        }
        String dish = DishTabChecks.SPECIALTIES.get(region);
        if (dish != null) contents.add(dish);
        var expected = contents.stream().map(id -> "regional_memes:" + id).toList();
        test.assertTrue(actual.equals(expected), "Contents of " + region + ": " + actual);
    }
}
