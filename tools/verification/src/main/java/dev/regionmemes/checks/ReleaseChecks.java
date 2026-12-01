package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.BrewingBarrelBlock.Stage;
import dev.regionalmemes.cooking.BrewingBarrelBlock;
import dev.regionalmemes.drying.DryingRackBlock.Load;
import dev.regionalmemes.drying.DryingRackBlock;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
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
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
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

    private static void cycle(GameTestHelper test) {
        Player player = test.makeMockPlayer(GameType.SURVIVAL);
        BlockPos second = RACK.above(2);
        BlockPos rebuilt = RACK.above(4);
        test.setBlock(RACK, RegionalMemes.DRYING_RACK.get());
        test.setBlock(second, RegionalMemes.DRYING_RACK.get());
        test.setBlock(rebuilt, RegionalMemes.DRYING_RACK.get());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD));
        use(test, player, rebuilt);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COOKED_SALMON, 2));
        use(test, player, RACK);
        use(test, player, RACK);
        test.assertTrue(player.getMainHandItem().getCount() == 1, "A busy rack consumed another fish");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.PORKCHOP));
        use(test, player, second);
        test.assertTrue(player.getMainHandItem().isEmpty(), "Rack did not take the pork");
        reload(test, RACK);
        test.runAfterDelay(30, () -> {
            test.getLevel().destroyBlock(test.absolutePos(rebuilt), true);
            test.setBlock(rebuilt, RegionalMemes.DRYING_RACK.get());
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COOKED_CHICKEN));
            use(test, player, rebuilt);
        });
        test.runAfterDelay(DryingRackBlock.DRYING_TICKS - 3, () -> {
            test.assertTrue(test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.FISH, "Finished early");
            use(test, player, RACK);
            test.assertTrue(player.getInventory().countItem(RegionalMemes.STINKY_FISH.get()) == 0, "Collected early");
        });
        test.runAfterDelay(DryingRackBlock.DRYING_TICKS + 2, () -> {
            test.assertTrue(test.getBlockState(rebuilt).getValue(DryingRackBlock.LOAD) == Load.MEAT, "Old timer finished a new batch");
            test.assertTrue(test.getBlockState(second).getValue(DryingRackBlock.LOAD) == Load.CURED_MEAT, "Meat did not finish");
            reload(test, second);
            use(test, player, RACK);
            use(test, player, RACK);
            test.assertTrue(player.getInventory().countItem(RegionalMemes.STINKY_FISH.get()) == 1, "Wrong fish yield");
            test.assertTrue(test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.EMPTY, "Rack did not reset");
            use(test, player, second);
            test.assertTrue(player.getInventory().countItem(RegionalMemes.CURED_MEAT.get()) == 1, "Wrong cured meat yield");
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.RABBIT));
            use(test, player, RACK);
            test.assertTrue(test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.MEAT, "Rack cannot be reused");
        });
        test.runAfterDelay(DryingRackBlock.DRYING_TICKS + 32, () -> {
            test.assertTrue(test.getBlockState(rebuilt).getValue(DryingRackBlock.LOAD) == Load.CURED_MEAT, "New batch failed");
            test.getLevel().destroyBlock(test.absolutePos(rebuilt), true);
            test.assertItemEntityCountIs(RegionalMemes.CURED_MEAT.get(), rebuilt, 2, 1);
            test.assertItemEntityNotPresent(Items.COOKED_CHICKEN, rebuilt, 2);
            test.succeed();
        });
    }

    private static void ingredients(GameTestHelper test) {
        Player player = test.makeMockPlayer(GameType.SURVIVAL);
        test.setBlock(RACK, RegionalMemes.DRYING_RACK.get());
        for (Item item : List.of(Items.CARROT, Items.STICK, RegionalMemes.CURED_MEAT.get(), RegionalMemes.STINKY_FISH.get())) {
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item));
            use(test, player, RACK);
            test.assertTrue(player.getMainHandItem().getCount() == 1 &&
                    test.getBlockState(RACK).getValue(DryingRackBlock.LOAD) == Load.EMPTY, "Accepted " + item);
        }
        for (Item item : List.of(Items.COD, Items.SALMON, Items.COOKED_COD, Items.COOKED_SALMON, Items.PUFFERFISH,
                Items.TROPICAL_FISH, Items.BEEF, Items.COOKED_BEEF, Items.PORKCHOP, Items.COOKED_PORKCHOP,
                Items.MUTTON, Items.COOKED_MUTTON, Items.RABBIT, Items.COOKED_RABBIT, Items.CHICKEN,
                Items.COOKED_CHICKEN, Items.ROTTEN_FLESH)) {
            var held = new ItemStack(item);
            held.set(DataComponents.CUSTOM_NAME, Component.literal("test ingredient"));
            player.setItemInHand(InteractionHand.MAIN_HAND, held);
            use(test, player, RACK);
            Load expected = item.builtInRegistryHolder().is(net.minecraft.tags.ItemTags.FISHES) ? Load.FISH : Load.MEAT;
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
        checkTab(test, parameters, "shandong", List.of("cicada_nymph", "fried_cicada"));
        checkTab(test, parameters, "northeast", List.of("table_dumpling", "stinky_fish", "soybean_paste"));
        checkTab(test, parameters, "hunan", List.of("cured_meat"));
        checkTab(test, parameters, "guangdong", List.of("rat", "dipping_sauce", "san_zhi", "soybean", "soy_sauce", "vinegar"));
        checkTab(test, parameters, "kitchenware", List.of("cooking_table", "cutting_board", "seasoning_bowl", "drying_rack", "wok", "brewing_barrel"));
        var ingredients = BuiltInRegistries.CREATIVE_MODE_TAB.getValueOrThrow(CreativeModeTabs.INGREDIENTS);
        ingredients.buildContents(parameters);
        for (var item : List.of(RegionalMemes.SOYBEAN, RegionalMemes.SOY_SAUCE, RegionalMemes.VINEGAR)) {
            test.assertTrue(ingredients.getDisplayItems().stream().anyMatch(stack -> stack.is(item.get())),
                    "Missing from vanilla Ingredients: " + item.getId());
        }
        var rat = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "rat")).orElseThrow();
        var ratStack = new ItemStack(rat);
        test.assertTrue(rat.getClass() == Item.class && !ratStack.has(DataComponents.FOOD) && !ratStack.has(DataComponents.CONSUMABLE),
                "Guangdong rat should be a plain, non-consumable item");
        var stick = new ItemStack(Items.STICK);
        var grid = CraftingInput.of(3, 3, List.of(stick, new ItemStack(Items.STRING), stick, stick, ItemStack.EMPTY, stick,
                new ItemStack(Blocks.OAK_PLANKS), ItemStack.EMPTY, new ItemStack(Blocks.BIRCH_PLANKS)));
        var recipe = level.recipeAccess().getRecipeFor(RecipeType.CRAFTING, grid, level).orElseThrow();
        test.assertTrue(recipe.value().assemble(grid).is(RegionalMemes.DRYING_RACK_ITEM.get()), "Rack recipe");
        var barrelGrid = CraftingInput.of(2, 1, List.of(new ItemStack(Blocks.BIRCH_SLAB), new ItemStack(Blocks.BARREL)));
        var barrelRecipe = level.recipeAccess().getRecipeFor(RecipeType.CRAFTING, barrelGrid, level).orElseThrow();
        test.assertTrue(barrelRecipe.value().assemble(barrelGrid).is(RegionalMemes.BREWING_BARREL_ITEM.get()), "Brewing barrel recipe");
        for (Item food : List.of(RegionalMemes.CURED_MEAT.get(), RegionalMemes.STINKY_FISH.get())) {
            var stack = new ItemStack(food);
            test.assertTrue(stack.has(DataComponents.FOOD) && stack.has(DataComponents.CONSUMABLE), "Inedible " + food);
        }
        test.succeed();
    }

    private static void barrelBrewing(GameTestHelper test) {
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var soy = new BlockPos(0, 1, 0);
        var wheat = soy.above(2);
        var spare = soy.above(4);
        checkSoybeanDrop(test);
        for (var pos : List.of(soy, wheat, spare)) {
            test.setBlock(pos, RegionalMemes.BREWING_BARREL.get());
        }
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT_SEEDS));
        use(test, player, wheat);
        test.assertTrue(player.getMainHandItem().getCount() == 1
                && test.getBlockState(wheat).getValue(BrewingBarrelBlock.STAGE) == Stage.EMPTY, "Barrel accepted seeds");

        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(RegionalMemes.SOYBEAN.get(), 2));
        use(test, player, soy);
        use(test, player, soy);
        test.assertTrue(player.getMainHandItem().getCount() == 1, "Barrel must consume one soybean per batch");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT));
        use(test, player, wheat);
        test.assertTrue(player.getMainHandItem().isEmpty(), "Barrel did not take the wheat");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT));
        use(test, player, spare);
        reload(test, soy);

        test.runAfterDelay(BrewingBarrelBlock.BREWING_TICKS - 2, () -> {
            use(test, player, soy);
            test.assertTrue(test.getBlockState(soy).getValue(BrewingBarrelBlock.STAGE) == Stage.BREWING
                    && player.getInventory().countItem(RegionalMemes.SOY_SAUCE.get()) == 0, "Collected soy sauce early");
        });
        test.runAfterDelay(BrewingBarrelBlock.BREWING_TICKS + 2, () -> {
            test.assertTrue(test.getBlockState(wheat).getValue(BrewingBarrelBlock.STAGE) == Stage.READY, "Wheat did not finish");
            reload(test, wheat);
            use(test, player, wheat);
            use(test, player, wheat);
            use(test, player, soy);
            use(test, player, soy);
            test.assertTrue(player.getInventory().countItem(RegionalMemes.SOY_SAUCE.get()) == 1
                    && player.getInventory().countItem(RegionalMemes.VINEGAR.get()) == 1, "Wrong condiment yields");
            test.getLevel().destroyBlock(test.absolutePos(spare), true);
            test.assertItemEntityCountIs(RegionalMemes.VINEGAR.get(), spare, 1, 1);
            test.assertItemEntityNotPresent(Items.WHEAT, spare, 1);

            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT));
            use(test, player, soy);
            test.getLevel().destroyBlock(test.absolutePos(soy), true);
            test.assertItemEntityCountIs(Items.WHEAT, soy, 1, 1);
            test.assertItemEntityCountIs(RegionalMemes.BREWING_BARREL_ITEM.get(), soy, 1, 1);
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

    private static void checkTab(GameTestHelper test, CreativeModeTab.ItemDisplayParameters parameters, String region, List<String> ids) {
        var tab = BuiltInRegistries.CREATIVE_MODE_TAB.getOptional(Identifier.fromNamespaceAndPath("regional_memes", region)).orElseThrow();
        tab.buildContents(parameters);
        var actual = tab.getDisplayItems().stream().map(s -> BuiltInRegistries.ITEM.getKey(s.getItem()).toString()).toList();
        var expected = ids.stream().map(id -> "regional_memes:" + id).toList();
        test.assertTrue(actual.equals(expected), "Contents of " + region + ": " + actual);
    }
}
