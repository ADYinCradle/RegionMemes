package dev.regionmemes.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import dev.beatjap.soldier.SoldierUnit;
import dev.beatjap.soldier.SquadSpawner;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.drying.DryingRackBlock;
import dev.regionalmemes.drying.DryingRackBlock.Load;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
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
        FakePassCheck.listenForConfig();
        RecruitmentCheck.listenForConfig();
        JapaneseCaptureCheck.listenForConfig();
        var tests = DeferredRegister.create(Registries.TEST_FUNCTION, "regionmemes_checks");
        tests.register("rack_cycle", () -> ReleaseChecks::cycle);
        tests.register("ingredients_and_drops", () -> ReleaseChecks::ingredients);
        tests.register("creative_and_recipe", () -> ReleaseChecks::creativeAndRecipe);
        tests.register("infantry_combat", () -> ReleaseChecks::infantryCombat);
        tests.register("soldier_unit_persistence", () -> ReleaseChecks::soldierUnitPersistence);
        tests.register("field_telephone", () -> TelephoneCheck::run);
        tests.register("ammo_crate", () -> AmmoCrateCheck::run);
        tests.register("site_plans", () -> SitePlanCheck::run);
        tests.register("recruitment", () -> RecruitmentCheck::run);
        tests.register("skill_points", () -> SkillCheck::run);
        tests.register("arsenal_recruitment", () -> RecruitmentCheck::runArsenal);
        tests.register("japanese_squad", () -> ReleaseChecks::japaneseSquad);
        tests.register("japanese_battle", () -> JapaneseBattleCheck::run);
        tests.register("japanese_capture_normal", () -> JapaneseCaptureCheck::normal);
        tests.register("japanese_capture_officer", () -> JapaneseCaptureCheck::officer);
        tests.register("japanese_capture_without_guns", () -> JapaneseCaptureCheck::withoutGuns);
        tests.register("industrial_sabotage", () -> IndustrialSabotageCheck::run);
        tests.register("shandong_head_table", () -> ReleaseChecks::shandongHeadTable);
        tests.register("fake_pass", () -> FakePassCheck::run);
        tests.register("humor_core", () -> HumorCoreCheck::run);
        tests.register("humor_feud", () -> HumorFeudCheck::run);
        tests.register("humor_world", () -> HumorWorldCheck::run);
        tests.register("ransom_chest", () -> RansomChestCheck::run);
        tests.register("humor_trade", () -> HumorTradeCheck::run);
        tests.register("humor_talk", () -> HumorTalkCheck::run);
        tests.register(bus);
    }

    private static void infantryCombat(GameTestHelper test) {
        for (int x = 0; x <= 4; x++) {
            for (int z = 0; z <= 2; z++) {
                test.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        var start = new Vec3(0.5, 1, 1.5);
        var infantry = test.spawn(Beatjap.JAPANESE_SOLDIER.get(), start);
        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(3, 1, 1));
        float villagerHealth = villager.getHealth();

        test.startSequence()
                .thenExecuteFor(60, () -> test.assertTrue(infantry.getTarget() != villager && villager.getHealth() == villagerHealth,
                        "Infantry targeted or injured a villager"))
                .thenExecute(() -> {
                    infantry.getNavigation().stop();
                    infantry.snapTo(test.absoluteVec(start));
                    infantry.setDeltaMovement(Vec3.ZERO);
                    fightNationalist(test, infantry);
                });
    }

    private static void fightNationalist(GameTestHelper test, FactionSoldier infantry) {
        var nationalist = test.spawnWithNoFreeWill(Beatjap.NATIONALIST_SOLDIER.get(), new BlockPos(2, 1, 1));
        var attacker = test.spawnWithNoFreeWill(EntityTypes.PIG, new BlockPos(4, 1, 1));
        float nationalistHealth = nationalist.getHealth();

        test.startSequence()
                .thenWaitUntil(() -> {
                    test.assertTrue(infantry.getTarget() == nationalist, "Infantry did not target a hostile soldier");
                    test.assertTrue(nationalist.getHealth() < nationalistHealth, "Infantry did not land its melee attack");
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

    private static void soldierUnitPersistence(GameTestHelper test) {
        var level = test.getLevel();
        var registries = level.registryAccess();
        var type = Beatjap.JAPANESE_SOLDIER.get();
        record Migration(EntityType<FactionSoldier> type, SoldierFaction faction, SoldierTier tier, String oldId, String newId) {}
        for (var migration : List.of(
                new Migration(type, SoldierFaction.RI, SoldierTier.SQUAD, "beatjap:ri_sergeant", "beatjap:ri_squad"),
                new Migration(Beatjap.NATIONALIST_SOLDIER.get(), SoldierFaction.GUO, SoldierTier.COMPANY,
                        "beatjap:central_captain", "beatjap:guo_company"))) {
            var soldier = migration.type().create(level, EntitySpawnReason.COMMAND);
            var legacy = new CompoundTag();
            legacy.putString("unit", migration.oldId());
            soldier.load(TagValueInput.create(ProblemReporter.DISCARDING, registries, legacy));
            var standard = SoldierUnit.find(registries, migration.faction(), migration.tier()).orElseThrow();
            test.assertTrue(soldier.getUnit() == standard.value() && soldier.getTier() == migration.tier()
                    && standard.key().identifier().toString().equals(migration.newId()), "Wrong migration for " + migration.oldId());
            var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, registries);
            soldier.saveWithoutId(output);
            test.assertTrue(migration.newId().equals(output.buildResult().getStringOr("unit", "")),
                    "Migration was not saved for " + migration.oldId());
        }

        var server = level.getServer();
        var source = server.createCommandSourceStack().withLevel(level)
                .withPosition(test.absoluteVec(new Vec3(0.5, 0.5, 0.5))).withSuppressedOutput();
        server.getCommands().performPrefixedCommand(source, "summon beatjap:japanese_soldier ~ ~ ~ {unit:\"beatjap:ri_general\"}");
        var soldier = test.findOneEntity(type);
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, registries);
        soldier.saveWithoutId(output);
        soldier.discard();
        var saved = output.buildResult();
        test.assertTrue("beatjap:ri_division".equals(saved.getStringOr("unit", "")), "Summon did not migrate the zero-weight unit");

        var restored = type.create(level, EntitySpawnReason.COMMAND);
        restored.load(TagValueInput.create(ProblemReporter.DISCARDING, registries, saved));
        test.assertTrue(restored.getTier() == SoldierTier.DIVISION
                && Component.translatable("entity.beatjap.ri_division").equals(restored.getName()), "The saved unit did not survive loading");

        for (String invalidUnit : List.of("beatjap:central_soldier", "beatjap:guo_private", "beatjap:missing_unit", "")) {
            if (invalidUnit.isEmpty()) {
                saved.remove("unit");
            } else {
                saved.putString("unit", invalidUnit);
            }
            restored.load(TagValueInput.create(ProblemReporter.DISCARDING, registries, saved));
            var unit = restored.getUnit();
            test.assertTrue(unit != null && unit.faction() == SoldierFaction.RI && unit.weight() > 0,
                    "Invalid unit did not roll an eligible Japanese unit: " + invalidUnit);
        }
        test.succeed();
    }

    private static void japaneseSquad(GameTestHelper test) {
        for (int x = 0; x <= 4; x++) {
            for (int z = 0; z <= 4; z++) {
                test.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
            }
        }
        var level = test.getLevel();
        var members = SquadSpawner.spawn(level, test.absolutePos(new BlockPos(2, 1, 2)), 4, SoldierFaction.RI);
        test.assertTrue(members.size() == 4, "The spawner did not place a full squad");
        var leader = members.getFirst();
        var sergeantName = Component.translatable("entity.beatjap.ri_squad");
        test.assertTrue(sergeantName.equals(leader.getName())
                && members.stream().filter(member -> sergeantName.equals(member.getName())).count() == 1,
                "The squad did not have exactly one sergeant as leader");
        test.assertTrue(members.stream().allMatch(member -> member.isSquadMember() && member.getSquadLeader() == leader),
                "The squad markers or shared leader are missing");

        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        leader.saveWithoutId(output);
        var restored = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.COMMAND);
        restored.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), output.buildResult()));
        test.assertTrue(restored.isSquadMember(), "The squad marker did not survive loading");

        // Keep the squad present while the test server has no players.
        members.forEach(member -> member.setCustomName(Component.literal("Squad test")));
        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(4, 1, 2));
        villager.getAttribute(Attributes.MAX_HEALTH).setBaseValue(200.0);
        villager.setHealth(200.0F);
        var ordinary = test.spawn(Beatjap.JAPANESE_SOLDIER.get(), new Vec3(0.5, 1, 2.5));
        test.assertTrue(!ordinary.isSquadMember(), "An ordinary soldier joined the squad");
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(members.stream().allMatch(member -> member.getTarget() == villager),
                        "The squad did not target the villager"))
                .thenExecuteFor(40, () -> test.assertTrue(ordinary.getTarget() != villager,
                        "An ordinary soldier targeted the villager"))
                .thenExecute(() -> {
                    leader.discard();
                    var successor = members.get(1);
                    test.assertTrue(members.subList(1, members.size()).stream()
                            .allMatch(member -> member.getSquadLeader() == successor), "The squad did not replace its leader");
                })
                .thenSucceed();
    }

    private static void use(GameTestHelper test, Player player, BlockPos pos) {
        ServerLevel level = test.getLevel();
        BlockPos absolute = test.absolutePos(pos);
        var hit = new BlockHitResult(Vec3.atCenterOf(absolute), Direction.UP, absolute, false);
        level.getBlockState(absolute).useItemOn(player.getMainHandItem(), level, player, InteractionHand.MAIN_HAND, hit);
    }

    private static void reload(GameTestHelper test, BlockPos relative) {
        var level = test.getLevel();
        var pos = test.absolutePos(relative);
        var original = level.getBlockEntity(pos);
        var saved = original.saveWithFullMetadata(level.registryAccess());
        var restored = BlockEntity.loadStatic(pos, level.getBlockState(pos), saved, level.registryAccess());
        test.assertTrue(restored != null, "Saved rack failed to load");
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
        checkTab(test, parameters, "shandong", List.of("cicada_nymph", "shandong_head_table", "shrimp_platter"));
        checkTab(test, parameters, "northeast", List.of("table_dumpling", "stinky_fish", "drying_rack"));
        checkTab(test, parameters, "hunan", List.of("cured_meat", "drying_rack"));
        checkTab(test, parameters, "guangdong", List.of("rat", "laohuo_soup"));
        checkTab(test, parameters, "henan", List.of("manhole_shield", "goods_crate", "scam_note", "scrap_iron"));
        checkTab(test, parameters, "sichuan", List.of("chengdu_double_bedroll"));
        checkTab(test, parameters, "fujian", List.of("putian_boots"));
        checkTab(test, parameters, "yunnan", List.of("jianshouqing_stir_fry"));
        checkTab(test, parameters, "shaanxi", List.of("qin_brick", "pottery_jar"));
        checkTab(test, parameters, "hainan", List.of("mango", "mango_leaves", "mango_fruit_leaves"));
        checkTab(test, parameters, "shanxi", List.of("cracked_stone_brick_wall_block", "cracked_plank_wall_block"));
        checkTab(test, parameters, "xinhua", List.of("fake_id_graffiti"));
        var boots = new ItemStack(BuiltInRegistries.ITEM.getOptional(
                Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "putian_boots")).orElseThrow());
        test.assertTrue(new ItemStack(Items.LEATHER_BOOTS).get(DataComponents.ATTRIBUTE_MODIFIERS)
                        .equals(boots.get(DataComponents.ATTRIBUTE_MODIFIERS)), "Putian boots should have leather boot attributes");
        test.assertTrue(boots.getMaxDamage() == new ItemStack(Items.DIAMOND_BOOTS).getMaxDamage() / 10,
                "Putian boots should have one tenth of diamond boot durability");
        var stirFry = new ItemStack(BuiltInRegistries.ITEM.getOptional(
                Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "jianshouqing_stir_fry")).orElseThrow());
        var eater = test.makeMockPlayer(GameType.SURVIVAL);
        stirFry.finishUsingItem(level, eater);
        var hallucinations = BuiltInRegistries.MOB_EFFECT.get(
                Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "jianshouqing_hallucinations")).orElseThrow();
        var effect = eater.getEffect(hallucinations);
        test.assertTrue(effect != null && effect.getDuration() == 60 * 20 && !effect.isVisible(),
                "Stir-fry should give one minute of hallucinations without visible particles");
        var shield = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "manhole_shield"))
                .orElseThrow();
        test.assertTrue(new ItemStack(shield).has(DataComponents.BLOCKS_ATTACKS), "Manhole cover shield should block attacks");
        var rat = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "rat")).orElseThrow();
        var ratStack = new ItemStack(rat);
        test.assertTrue(rat.getClass() == Item.class && !ratStack.has(DataComponents.FOOD) && !ratStack.has(DataComponents.CONSUMABLE),
                "Guangdong rat should be a plain, non-consumable item");
        var stick = new ItemStack(Items.STICK);
        var grid = CraftingInput.of(3, 3, List.of(stick, new ItemStack(Items.STRING), stick, stick, ItemStack.EMPTY, stick,
                new ItemStack(Blocks.OAK_PLANKS), ItemStack.EMPTY, new ItemStack(Blocks.BIRCH_PLANKS)));
        var recipe = level.recipeAccess().getRecipeFor(RecipeType.CRAFTING, grid, level).orElseThrow();
        test.assertTrue(recipe.value().assemble(grid).is(RegionalMemes.DRYING_RACK_ITEM.get()), "Rack recipe");
        for (Item food : List.of(RegionalMemes.CURED_MEAT.get(), RegionalMemes.STINKY_FISH.get())) {
            var stack = new ItemStack(food);
            test.assertTrue(stack.has(DataComponents.FOOD) && stack.has(DataComponents.CONSUMABLE), "Inedible " + food);
        }
        test.succeed();
    }

    private static void shandongHeadTable(GameTestHelper test) {
        var level = test.getLevel();
        var block = BuiltInRegistries.BLOCK.getOptional(
                Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "shandong_head_table")).orElseThrow();
        var part = block.getStateDefinition().getProperty("part");
        var facing = BlockStateProperties.HORIZONTAL_FACING;
        var tablePos = new BlockPos(2, 1, 1);
        var table = test.absolutePos(tablePos);
        var chair = table.west();
        test.setBlock(tablePos.below(), Blocks.STONE);
        level.setBlockAndUpdate(table, Blocks.AIR.defaultBlockState());
        level.setBlockAndUpdate(chair, Blocks.AIR.defaultBlockState());

        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.SURVIVAL);
            player.setPos(test.absoluteVec(new Vec3(.5, 3, .5)));
            player.setYRot(90);
            var held = new ItemStack(block, 2);
            player.setItemInHand(InteractionHand.MAIN_HAND, held);
            var hit = new BlockHitResult(Vec3.atBottomCenterOf(table), Direction.UP, table.below(), false);
            var placement = new UseOnContext(player, InteractionHand.MAIN_HAND, hit);
            var placed = held.useOn(placement);
            test.assertTrue(placed.consumesAction() && held.getCount() == 1,
                    "Table placement returned " + placed + " with " + held.getCount() + " items left");

            var tableState = level.getBlockState(table);
            var chairState = level.getBlockState(chair);
            test.assertTrue(tableState.is(block) && tableState.getValue(part).equals(part.getValue("table").orElseThrow())
                    && chairState.is(block) && chairState.getValue(part).equals(part.getValue("chair").orElseThrow())
                    && tableState.getValue(facing) == Direction.EAST && chairState.getValue(facing) == Direction.EAST,
                    "Placement did not create a matching table and chair");

            test.assertTrue(player.gameMode.destroyBlock(chair), "Could not break the chair");
            test.assertTrue(level.getBlockState(table).isAir() && level.getBlockState(chair).isAir(),
                    "Breaking the chair left part of the table");
            test.assertItemEntityCountIs(block.asItem(), tablePos, 2, 1);
            test.despawnItem(tablePos, 2);

            level.setBlockAndUpdate(chair, Blocks.STONE.defaultBlockState());
            test.assertTrue(!held.useOn(placement).consumesAction() && held.getCount() == 1
                    && level.getBlockState(table).isAir() && level.getBlockState(chair).is(Blocks.STONE),
                    "Placement with a blocked chair changed the world or used the item");

            level.removeBlock(chair, false);
            player.setGameMode(GameType.CREATIVE);
            test.assertTrue(held.useOn(placement).consumesAction(), "Creative player could not place the table");
            player.gameMode.destroyBlock(chair);
            test.assertTrue(level.getBlockState(table).isAir() && level.getBlockState(chair).isAir(),
                    "Creative break left part of the table");
            test.assertItemEntityCountIs(block.asItem(), tablePos, 2, 0);

            test.assertTrue(held.useOn(placement).consumesAction(), "Could not replace the table for the piston");
        } finally {
            level.getServer().getPlayerList().remove(player);
        }

        var pistonPos = tablePos.west(2);
        test.setBlock(pistonPos, Blocks.PISTON.defaultBlockState().setValue(BlockStateProperties.FACING, Direction.EAST));
        test.setBlock(pistonPos.below(), Blocks.REDSTONE_BLOCK);
        test.runAfterDelay(4, () -> {
            test.assertTrue(level.getBlockState(table).isAir() && !level.getBlockState(chair).is(block),
                    "Piston left part of the table");
            test.assertItemEntityCountIs(block.asItem(), tablePos, 2, 1);
            test.succeed();
        });
    }

    private static void checkTab(GameTestHelper test, CreativeModeTab.ItemDisplayParameters parameters, String region, List<String> ids) {
        var tab = BuiltInRegistries.CREATIVE_MODE_TAB.getOptional(Identifier.fromNamespaceAndPath("regional_memes", region)).orElseThrow();
        tab.buildContents(parameters);
        var actual = tab.getDisplayItems().stream().map(s -> BuiltInRegistries.ITEM.getKey(s.getItem()).toString()).toList();
        var expected = ids.stream().map(id -> "regional_memes:" + id).toList();
        test.assertTrue(actual.equals(expected), "Contents of " + region + ": " + actual);
    }
}
