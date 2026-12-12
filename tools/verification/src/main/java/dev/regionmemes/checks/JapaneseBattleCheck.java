package dev.regionmemes.checks;

import com.mojang.serialization.Codec;
import dev.beatjap.Beatjap;
import dev.beatjap.battle.Battle;
import dev.beatjap.battle.BattleDemolition;
import dev.beatjap.battle.BattlePost;
import dev.beatjap.battle.BattlePost.Kind;
import dev.beatjap.battle.JapaneseBattles;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestInfo;
import net.minecraft.gametest.framework.GameTestListener;
import net.minecraft.gametest.framework.GameTestRunner;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.attribute.EnvironmentAttributes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.attachment.AttachmentHolder;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.level.BlockEvent;

final class JapaneseBattleCheck {
    private JapaneseBattleCheck() {}

    static void run(GameTestHelper test) {
        // GameTest preloads the east sector before tick 0. Allow 18 blocks of drift at 76 blocks plus 3 for formation.
        var target = test.absolutePos(new BlockPos(0, 1, 21));
        for (var pos : BlockPos.betweenClosed(new BlockPos(48, 0, 0), new BlockPos(80, 0, 42))) {
            test.setBlock(pos, Blocks.STONE);
        }
        try {
            checkAttacks(test, target);
            checkVanillaRaid(test, target);
            checkDeployment(test, target);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void checkAttacks(GameTestHelper test, BlockPos target) throws ReflectiveOperationException {
        var level = test.getLevel();
        var first = startRandom(test, target, 8);
        Component place;
        try {
            place = checkSuffix(test, first.name(), "skirmish");
            test.assertTrue(first.posts().size() == 1 && List.of(Kind.TYPE92_HMG, Kind.TYPE89_DISCHARGER)
                    .contains(first.posts().getFirst().kind()), "The skirmish must choose one post for the whole attack");
            var members = level.getEntitiesOfClass(FactionSoldier.class, new AABB(target).inflate(80),
                    soldier -> first.id().equals(soldier.getBattleId()));
            test.assertTrue(members.size() == 4, "The eight-soldier attack did not deploy four in its first wave");
            var villager = EntityTypes.VILLAGER.create(level, EntitySpawnReason.COMMAND);
            test.assertTrue(members.stream().allMatch(soldier -> {
                double distance = soldier.position().subtract(Vec3.atCenterOf(target)).horizontalDistanceSqr();
                return distance >= 48 * 48 && distance <= 80 * 80
                        && soldier.getUnit().faction() == SoldierFaction.RI && soldier.isSquadMember()
                        && soldier.canAttack(villager);
            }), "First wave soldiers lack their squad or villager attack behavior, or spawned outside the ring");
            var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            members.getFirst().saveWithoutId(output);
            var saved = output.buildResult();
            members.getFirst().remove(Entity.RemovalReason.UNLOADED_TO_CHUNK);
            var restored = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            restored.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(first.id().equals(restored.getBattleId()) && restored.isSquadMember() && level.addFreshEntity(restored),
                    "The living attack member lost its saved markers or was rejected after unloading");
            test.assertTrue(JapaneseBattles.stop(level, first) && restored.isRemoved()
                            && members.stream().allMatch(FactionSoldier::isRemoved), "Stopping the attack did not remove its first wave");
            var late = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.LOAD);
            late.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            test.assertTrue(!level.addFreshEntity(late), "A withdrawn member was allowed to rejoin after unloading");
        } finally {
            JapaneseBattles.stop(level, first);
        }

        var second = startRandom(test, target, 20);
        try {
            var name = Component.translatable("battle.beatjap.name.battle", place);
            test.assertTrue(second.name().equals(Component.translatableWithFallback("battle.beatjap.repeat",
                    "第%3$s次%1$s", name, 2, "二")), "The same site did not produce the second named battle");
            checkQuotas(test, second, 1, 1, 1, 0);
            test.assertTrue(second.posts().stream().map(post -> (post.ordinal() - 1) / 7).distinct().count() == 3,
                    "The 7/7/6 waves must each receive a post");
            var departed = second.posts().getFirst().member().orElseThrow();
            var anchor = second.anchorFor(departed);
            test.assertTrue((anchor != null) == ModList.get().isLoaded("beatjapgun"),
                    "First-wave deployment did not follow the optional provider");
            level.getEntity(departed).discard();
            test.assertTrue(JapaneseBattles.postFor(level, second.id(), departed) == null
                            && (anchor == null || level.isEmptyBlock(anchor))
                            && !JapaneseBattles.tryTransferKit(level, second.id(), departed, kit -> true),
                    "A discarded member retained its station or could still deliver its kit");
        } finally {
            JapaneseBattles.stop(level, second);
        }

        var third = startRandom(test, target, 21);
        try {
            var repeated = (TranslatableContents) third.name().getContents();
            checkSuffix(test, (Component) repeated.getArgs()[0], "grand_battle");
            checkQuotas(test, third, 2, 1, 2, 2);
        } finally {
            JapaneseBattles.stop(level, third);
        }

        var command = JapaneseBattles.start(level, target, 9);
        test.assertTrue(command != null && JapaneseBattles.stop(level, command) && command.posts().isEmpty(),
                "A command attack received a random roster or failed to stop");
        var denied = new ArrayList<BlockPos>();
        Consumer<BlockEvent.EntityPlaceEvent> deny = event -> {
            if (event.getEntity() instanceof FactionSoldier) {
                test.assertFalse(event.getPlacedBlock().isAir(), "Mob placement reported air instead of the placed block");
                denied.add(event.getPos());
                event.setCanceled(true);
            }
        };
        Battle retry;
        NeoForge.EVENT_BUS.addListener(BlockEvent.EntityPlaceEvent.class, deny);
        try {
            retry = startRandom(test, target, 9);
        } finally {
            NeoForge.EVENT_BUS.unregister(deny);
        }
        try {
            test.assertTrue(denied.size() == retry.posts().stream().filter(BattlePost::hasKit).count()
                            && denied.stream().allMatch(level::isEmptyBlock),
                    "Placement fired without a kit, repeated immediately or left a rejected block");
            checkRetryAndReload(test, retry);
        } finally {
            JapaneseBattles.stop(level, retry);
        }
    }

    private static void checkDeployment(GameTestHelper test, BlockPos target) throws ReflectiveOperationException {
        var level = test.getLevel();
        var rules = level.getGameRules();
        boolean griefing = rules.get(GameRules.MOB_GRIEFING);
        rules.set(GameRules.MOB_GRIEFING, false, null);
        Battle large;
        try {
            large = startRandom(test, target, 41);
        } finally {
            rules.set(GameRules.MOB_GRIEFING, griefing, null);
        }
        test.testInfo.addListener(new GameTestListener() {
            @Override public void testStructureLoaded(GameTestInfo info) {}
            @Override public void testPassed(GameTestInfo info, GameTestRunner runner) {}
            @Override public void testFailed(GameTestInfo info, GameTestRunner runner) { JapaneseBattles.stop(level, large); }
            @Override public void testAddedForRerun(GameTestInfo info, GameTestInfo rerun, GameTestRunner runner) {}
        });
        checkQuotas(test, large, 4, 3, 4, 4);
        var first = large.posts().getFirst();
        var member = first.member().orElseThrow();
        if (!ModList.get().isLoaded("beatjapgun")) {
            test.assertTrue(large.anchorFor(member) == null && !first.hasKit(), "Missing provider created a station or kit");
            JapaneseBattles.stop(level, large);
            test.succeed();
            return;
        }
        checkKit(test, first, "rifle_ammo", 90);
        // Allow both waves to use the same sector.
        var directions = Battle.class.getDeclaredField("directions");
        directions.setAccessible(true);
        directions.setInt(large, 0);
        var wave = JapaneseBattles.class.getDeclaredMethod("spawnWave", ServerLevel.class, Battle.class);
        wave.setAccessible(true);
        test.assertTrue((boolean) wave.invoke(null, level, large), "Could not stage the next wave on loaded ground");
        var place = Class.forName("dev.beatjap.battle.BattleDeployment").getDeclaredMethod("place", ServerLevel.class, Battle.class);
        place.setAccessible(true);
        // Random waves can spawn in chunks loaded only by a previous test. Stage both on the arena floor.
        var guard = (FactionSoldier) level.getEntity(member);
        guard.snapTo(test.absolutePos(new BlockPos(52, 1, 2)), Direction.NORTH.toYRot(), 0);
        var others = level.getEntitiesOfClass(FactionSoldier.class, new AABB(target).inflate(80),
                mob -> mob != guard && large.id().equals(mob.getBattleId()));
        for (int i = 0; i < others.size(); i++) {
            var mob = others.get(i);
            mob.snapTo(test.absoluteVec(new Vec3(52.5 + 8 * (i % 4), 1, 12.5 + 8 * (i / 4))));
            mob.setNoAi(true);
        }
        place.invoke(null, level, large);
        var anchor = large.anchorFor(member);
        var ally = large.posts().get(1).member().orElseThrow();
        var other = large.anchorFor(ally);
        var gun = large.anchorFor(large.posts().get(2).member().orElseThrow());
        test.assertTrue(anchor != null && other != null && gun != null && !large.postFor(member).hasKit()
                        && !BattleDemolition.isMachine(level, gun)
                        && level.getBlockState(gun.east()).is(BuiltInRegistries.BLOCK.getValue(Identifier.parse("beatjapgun:emplacement_part"))),
                "Retry failed to transfer real kits into separate complete stations");
        var station = level.getBlockEntity(anchor);
        var saved = station.saveWithFullMetadata(level.registryAccess());
        checkStock(test, saved, 0, 90);
        level.removeBlockEntity(anchor);
        level.setBlockEntity(BlockEntity.loadStatic(anchor, level.getBlockState(anchor), saved, level.registryAccess()));
        var codec = battleCodec();
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var restored = codec.parse(ops, codec.encodeStart(ops, large).getOrThrow()).getOrThrow();
        test.assertTrue(anchor.equals(restored.anchorFor(member)) && !restored.postFor(member).hasKit()
                        && !JapaneseBattles.tryTransferKit(level, large.id(), member, kit -> true),
                "Reload lost the anchor or offered a second kit");

        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(anchor.west(2)));
        var state = level.getBlockState(anchor);
        test.assertFalse(state.onDestroyedByPlayer(level, anchor, player, ItemStack.EMPTY, true, state.getFluidState()),
                "A player dismantled a living member's station");
        var post = anchor.relative(state.getValue(HorizontalDirectionalBlock.FACING).getOpposite());
        var blocker = test.spawnWithNoFreeWill(EntityTypes.COW, test.relativePos(post));
        test.runAfterDelay(4, () -> {
            test.assertFalse(guard.onCrew(), "A blocked post took control of its member");
            checkStock(test, level.getBlockEntity(anchor).saveWithoutMetadata(level.registryAccess()), 0, 90);
            blocker.discard();
        });
        test.runAfterDelay(60, () -> {
            var pending = level.getBlockEntity(anchor).getUpdateTag(level.registryAccess());
            test.assertTrue(guard.onCrew() && post.equals(guard.blockPosition()) && pending.getIntOr("guard_id", -1) == guard.getId()
                            && pending.getLongOr("reload_end", 0) > level.getGameTime(),
                    "The assigned member did not walk to the post and start the transfer");
            checkStock(test, pending, 0, 90);
        });
        test.runAfterDelay(92, () -> {
            checkStock(test, level.getBlockEntity(anchor).saveWithoutMetadata(level.registryAccess()), 30, 60);
            var enemy = test.spawnWithNoFreeWill(Beatjap.NATIONALIST_SOLDIER.get(), test.relativePos(post.east(3)));
            test.assertTrue(guard.isAlliedTo(level.getEntity(ally)) && !guard.isAlliedTo(enemy),
                    "An unowned guard must distinguish a fellow battle member from the opposing faction");
            test.assertFalse(guard.canAttack(enemy), "Ordinary combat was still active on duty");
            test.runAfterDelay(2, () -> {
                test.assertTrue(enemy.getLastHurtByMob() == guard, "The station did not act as its assigned member");
                enemy.discard();
                var spent = level.getBlockEntity(anchor).saveWithFullMetadata(level.registryAccess());
                checkStock(test, spent, 29, 60);
                level.removeBlockEntity(anchor);
                test.assertFalse(guard.onCrew(), "An unloaded station kept its guard active");
                level.setBlockEntity(BlockEntity.loadStatic(anchor, state, spent, level.registryAccess()));
            });
        });
        test.runAfterDelay(97, () -> {
            test.assertTrue(guard.onCrew(), "The guard did not resume its own saved post");
            guard.remove(Entity.RemovalReason.KILLED);
            player.setShiftKeyDown(true);
            test.useBlock(test.relativePos(anchor), player);
        });
        for (int tick = 101; tick <= 117; tick += 4) test.runAfterDelay(tick, () -> test.useBlock(test.relativePos(anchor), player));
        test.runAfterDelay(118, () -> {
            var inventory = player.getInventory();
            var body = level.getBlockState(gun).getBlock().asItem();
            var shells = BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjapgun:shell_standard"));
            var equipment = first.kit().copyOne().getItem();
            level.removeBlock(gun.east().below(), false);
            test.assertTrue(JapaneseBattles.stop(level, large) && level.isEmptyBlock(anchor) && level.isEmptyBlock(other)
                            && level.isEmptyBlock(gun) && level.isEmptyBlock(gun.east())
                            && inventory.countItem(equipment) == 1
                            && inventory.getNonEquipmentItems().stream().anyMatch(s -> s.is(equipment) && rounds(s) == 29)
                            && inventory.countItem(BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjapgun:rifle_ammo"))) == 60,
                    "Packing and withdrawal lost or duplicated equipment, reserves or side cells");
            var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(anchor).minmax(new AABB(gun))
                    .minmax(new AABB(other)).inflate(3)).stream().map(ItemEntity::getItem).toList();
            test.assertTrue(drops.size() == 2 && drops.stream().anyMatch(s -> s.is(body) && s.getCount() == 1)
                            && drops.stream().anyMatch(s -> s.is(shells) && s.getCount() == 6),
                    "Only the unsupported station should drop one body and its remaining reserve: " + drops);
            test.succeed();
        });
    }

    private static int rounds(ItemStack stack) {
        var type = BuiltInRegistries.DATA_COMPONENT_TYPE.getValue(Identifier.parse("beatjapgun:emplaced_rounds"));
        return stack.get(type) instanceof Integer count ? count : 0;
    }

    private static void checkStock(GameTestHelper test, CompoundTag data, int loaded, int remaining) {
        var ops = test.getLevel().registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var equipment = data.read("equipment", ItemStack.CODEC, ops).orElseThrow();
        var stock = data.getCompoundOrEmpty(AttachmentHolder.ATTACHMENTS_NBT_KEY).getCompoundOrEmpty("beatjapgun:battle_stock");
        var reserve = stock.read("reserve", ItemContainerContents.CODEC, ops).orElseThrow();
        var ammo = BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjapgun:rifle_ammo"));
        test.assertTrue(rounds(equipment) == loaded && reserve.itemCopies().allMatch(s -> s.is(ammo))
                        && reserve.itemCopies().mapToInt(ItemStack::getCount).sum() == remaining,
                "Expected " + loaded + " loaded and " + remaining + " in reserve: " + data);
    }

    private static Battle startRandom(GameTestHelper test, BlockPos target, int size) throws ReflectiveOperationException {
        var start = JapaneseBattles.class.getDeclaredMethod("start", ServerLevel.class, BlockPos.class, Integer.class, boolean.class);
        start.setAccessible(true);
        var battle = (Battle) start.invoke(null, test.getLevel(), target, size, true);
        test.assertTrue(battle != null, "Starting a " + size + "-soldier attack failed");
        return battle;
    }

    private static void checkQuotas(GameTestHelper test, Battle battle, int hmg, int dischargers, int guns, int howitzers) {
        var kinds = battle.posts().stream().map(BattlePost::kind).toList();
        var rotation = List.of(Kind.TYPE92_INFANTRY_GUN, Kind.TYPE41_MOUNTAIN_GUN, Kind.TYPE94_37MM_AT_GUN, Kind.TYPE92_INFANTRY_GUN);
        test.assertTrue(Collections.frequency(kinds, Kind.TYPE92_HMG) == hmg
                        && Collections.frequency(kinds, Kind.TYPE89_DISCHARGER) == dischargers
                        && Collections.frequency(kinds, Kind.TYPE96_150MM_HOWITZER) == howitzers
                        && kinds.stream().filter(rotation::contains).toList().equals(rotation.subList(0, guns)),
                "Wrong attack quotas or gun rotation: " + kinds);
    }

    private static Codec<Battle> battleCodec() throws ReflectiveOperationException {
        var field = Battle.class.getDeclaredField("CODEC");
        field.setAccessible(true);
        @SuppressWarnings("unchecked")
        var codec = (Codec<Battle>) field.get(null);
        return codec;
    }

    private static void checkRetryAndReload(GameTestHelper test, Battle battle) throws ReflectiveOperationException {
        var level = test.getLevel();
        var codec = battleCodec();
        var wave = JapaneseBattles.class.getDeclaredMethod("spawnWave", ServerLevel.class, Battle.class);
        wave.setAccessible(true);
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var saved = (CompoundTag) codec.encodeStart(ops, battle).getOrThrow();
        var plan = battle.posts();
        var first = saved.read("members", UUIDUtil.CODEC.listOf()).orElseThrow();
        test.assertTrue(first.size() == 5 && plan.size() == 3 && plan.stream().anyMatch(post -> post.member().isPresent())
                        && plan.stream().anyMatch(post -> post.member().isEmpty()), "Nine soldiers did not split across waves");
        boolean equipped = ModList.get().isLoaded("beatjapgun");
        test.assertTrue(plan.stream().allMatch(post -> post.hasKit() == (equipped && post.member().isPresent())),
                "Kits must only be issued to deployed posts with the provider installed");
        saved.putInt("directions", 255);
        var blocked = codec.parse(ops, saved).getOrThrow();
        test.assertTrue(!(boolean) wave.invoke(null, level, blocked) && blocked.posts().equals(plan),
                "A failed wave changed the roster");
        var retry = (CompoundTag) codec.encodeStart(ops, blocked).getOrThrow();
        retry.putInt("directions", 0); // Reuse the preloaded east sector.
        var restored = codec.parse(ops, retry).getOrThrow();
        try {
            test.assertTrue((boolean) wave.invoke(null, level, restored), "The reloaded wave did not deploy");
            var end = (CompoundTag) codec.encodeStart(ops, restored).getOrThrow();
            var members = end.read("members", UUIDUtil.CODEC.listOf()).orElseThrow();
            test.assertTrue(members.size() == 9 && end.getIntOr("deployed", 0) == 9
                            && members.subList(0, 5).equals(first)
                            && members.stream().map(level::getEntity).filter(e -> ((FactionSoldier) e).isBattleSapper()).count() == 2,
                    "Retry changed the force, first wave or sapper count");
            for (var post : plan) {
                var member = members.get(post.ordinal() - 1);
                var soldier = (FactionSoldier) level.getEntity(member);
                var assigned = restored.postFor(member);
                test.assertTrue(!soldier.isBattleSapper() && assigned != null && assigned.kind() == post.kind()
                                && assigned.ordinal() == post.ordinal()
                                && (post.member().isEmpty() || post.equals(JapaneseBattles.postFor(level, soldier))),
                        "A post moved, repeated or replaced a sapper: " + post);
            }
            if (equipped) {
                checkKit(test, restored.posts().getFirst(), "rifle_ammo", 90);
                checkKit(test, restored.posts().getLast(), "shell_standard", 6);
            } else {
                test.assertTrue(restored.posts().stream().noneMatch(BattlePost::hasKit), "Reload supplied a missing mod's items");
            }
        } finally {
            level.getEntitiesOfClass(FactionSoldier.class, new AABB(battle.target()).inflate(80),
                    soldier -> battle.id().equals(soldier.getBattleId()) && !first.contains(soldier.getUUID()))
                    .forEach(FactionSoldier::discard);
        }
        checkTransfer(test, battle, codec, equipped);
        saved.remove("issue_kits");
        for (var tag : saved.getListOrEmpty("posts")) ((CompoundTag) tag).remove("kit");
        var legacy = codec.parse(ops, saved).getOrThrow();
        test.assertTrue(legacy.posts().size() == plan.size() && legacy.posts().stream().noneMatch(BattlePost::hasKit),
                "Loading old posts changed their number or issued retroactive kits");
        saved.remove("posts");
        test.assertTrue(codec.parse(ops, saved).getOrThrow().posts().isEmpty(), "A legacy attack gained posts");
    }

    private static void checkKit(GameTestHelper test, BattlePost post, String ammo, int count) {
        var id = Identifier.fromNamespaceAndPath("beatjapgun", post.kind().getSerializedName());
        var equipment = BuiltInRegistries.ITEM.getOptional(id).orElseThrow();
        var supply = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath("beatjapgun", ammo)).orElseThrow();
        var stacks = post.kit().itemCopies().toList();
        test.assertTrue(post.hasKit() && ItemStack.matches(stacks.getFirst(), equipment.getDefaultInstance())
                        && stacks.stream().skip(1).allMatch(stack -> stack.is(supply) && stack.getCount() <= stack.getMaxStackSize())
                        && stacks.stream().skip(1).mapToInt(ItemStack::getCount).sum() == count,
                "Wrong equipment, reserve or stack size for " + post.kind());
    }

    private static void checkTransfer(GameTestHelper test, Battle battle, Codec<Battle> codec, boolean equipped) {
        var level = test.getLevel();
        var member = battle.posts().getFirst().member().orElseThrow();
        var offers = new ArrayList<ItemContainerContents>();
        if (!equipped) {
            test.assertTrue(!JapaneseBattles.tryTransferKit(level, battle.id(), member, offers::add) && offers.isEmpty(),
                    "A post without the optional provider delivered a kit");
            return;
        }
        var original = JapaneseBattles.postFor(level, battle.id(), member).kit();
        test.assertFalse(JapaneseBattles.tryTransferKit(level, battle.id(), member, kit -> {
            offers.add(kit);
            return false;
        }), "A rejected transfer succeeded");
        test.assertTrue(JapaneseBattles.tryTransferKit(level, battle.id(), member, kit -> {
            test.assertFalse(JapaneseBattles.tryTransferKit(level, battle.id(), member, offers::add),
                    "A receiver claimed the same post recursively");
            return offers.add(kit);
        }) && offers.equals(List.of(original, original)), "Retry did not offer exactly the original kit");
        var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var spent = codec.parse(ops, codec.encodeStart(ops, battle).getOrThrow()).getOrThrow();
        test.assertTrue(!JapaneseBattles.tryTransferKit(level, battle.id(), member, offers::add)
                        && !spent.postFor(member).hasKit(), "An accepted kit was available again or restored on reload");
    }

    private static Component checkSuffix(GameTestHelper test, Component name, String suffix) {
        var contents = (TranslatableContents) name.getContents();
        test.assertTrue(contents.getKey().equals("battle.beatjap.name." + suffix), "Wrong attack suffix: " + contents.getKey());
        return (Component) contents.getArgs()[0];
    }

    private static void checkVanillaRaid(GameTestHelper test, BlockPos target) {
        var level = test.getLevel();
        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        new ServerGamePacketListenerImpl(level.getServer(), new Connection(PacketFlow.SERVERBOUND), player,
                CommonListenerCookie.createInitial(player.getGameProfile(), false));
        player.snapTo(Vec3.atBottomCenterOf(target));
        test.assertTrue(level.getGameRules().get(GameRules.RAIDS)
                        && level.environmentAttributes().getValue(EnvironmentAttributes.CAN_START_RAID, target),
                "Vanilla conditions would already block a raid here");
        player.setRaidOmenPosition(target);
        var omen = new MobEffectInstance(MobEffects.RAID_OMEN, 1);
        player.addEffect(omen);
        omen.tickServer(level, player, () -> {});
        test.assertTrue(player.getRaidOmenPosition() == null && level.getRaids().getNearbyRaid(target, 96) == null,
                "Raid Omen did not reach the raid entry point or started a vanilla raid");
    }
}
