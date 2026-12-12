package dev.beatjapgun.checks;

import dev.beatjap.Beatjap;
import dev.beatjap.content.AmmoCrateBlockEntity;
import dev.beatjap.content.BeatjapContent;
import dev.beatjap.recruit.CombatRecord;
import dev.beatjap.recruit.PlayerRecruitData;
import dev.beatjap.skill.SkillProgress;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import dev.beatjap.soldier.SoldierUnit;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementCrew;
import dev.beatjapgun.emplaced.EmplacementCrew.Role;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.List;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestInfo;
import net.minecraft.gametest.framework.GameTestListener;
import net.minecraft.gametest.framework.GameTestRunner;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueOutput;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.scores.PlayerTeam;
import net.neoforged.neoforge.capabilities.EntityCapability;

final class EmplacementCrewChecks {
    private static void toggle(ServerPlayer player, FactionSoldier soldier) {
        player.setShiftKeyDown(true);
        player.interactOn(soldier, InteractionHand.MAIN_HAND, Vec3.ZERO);
        player.setShiftKeyDown(false);
    }

    private static FactionSoldier recruit(GameTestHelper test, ServerPlayer owner, BlockPos at) {
        PlayerRecruitData.setFaction(owner, SoldierFaction.GUO);
        var villager = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, at);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.EMERALD, 3));
        owner.setShiftKeyDown(true);
        owner.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
        owner.setShiftKeyDown(false);
        test.assertTrue(villager.isRemoved() && owner.getMainHandItem().isEmpty(), "Recruitment did not complete");
        return test.getEntities(Beatjap.NATIONALIST_SOLDIER.get()).stream()
                .filter(mob -> owner.getUUID().equals(mob.getOwnerId())).findFirst().orElseThrow();
    }

    private static PlayerTeam team(GameTestHelper test, ServerPlayer first, ServerPlayer second) {
        var level = test.getLevel();
        var board = level.getScoreboard();
        var team = board.addPlayerTeam("crew_" + first.getId());
        test.testInfo.addListener(new GameTestListener() {
            private void cleanup() {
                board.removePlayerTeam(team);
                for (var player : List.of(first, second)) {
                    level.getServer().getPlayerList().remove(player);
                    player.connection.resumeFlushing();
                    ((EmbeddedChannel) player.connection.getConnection().channel()).finishAndReleaseAll();
                }
            }
            @Override public void testStructureLoaded(GameTestInfo info) {}
            @Override public void testPassed(GameTestInfo info, GameTestRunner runner) { cleanup(); }
            @Override public void testFailed(GameTestInfo info, GameTestRunner runner) { cleanup(); }
            @Override public void testAddedForRerun(GameTestInfo info, GameTestInfo copy, GameTestRunner runner) {}
        });
        return team;
    }

    private static AmmoCrateBlockEntity crate(GameTestHelper test, BlockPos at, ServerPlayer owner) {
        var block = BeatjapContent.AMMO_CRATE.get();
        test.setBlock(at, block);
        var crate = test.getBlockEntity(at, AmmoCrateBlockEntity.class);
        block.setPlacedBy(test.getLevel(), crate.getBlockPos(), crate.getBlockState(), owner, new ItemStack(block));
        return crate;
    }

    static void actors(GameTestHelper test) {
        var level = test.getLevel();
        var at = new BlockPos(4, 1, 2);
        var target = at.east(7);
        for (var pos : BlockPos.betweenClosed(0, 0, 0, 15, 0, 4)) test.setBlock(pos, Blocks.STONE);
        test.setBlock(new BlockPos(1, 1, 0), Blocks.BELL);
        test.setBlock(target.below(), Blocks.GLASS);
        var indirect = EmplacementChecks.setup(test, at, "type89_discharger", 1);
        var direct = EmplacementChecks.setup(test, at.south(), "type92_hmg", 4);
        var owner = EmplacementDuoChecks.join(test, "GuardLead", test.absoluteVec(new Vec3(2.5, 1, 1.5)));
        var friend = EmplacementDuoChecks.join(test, "GuardAlly", test.absoluteVec(new Vec3(11.5, 1, 4.5)));
        var team = team(test, owner, friend);
        for (var player : List.of(owner, friend)) level.getScoreboard().addPlayerToTeam(player.getScoreboardName(), team);

        test.runAfterDelay(31, () -> {
            var guard = recruit(test, owner, at.west());
            toggle(owner, guard);
            test.useBlock(at, owner);
            var enemy = Beatjap.JAPANESE_SOLDIER.get().create(level, EntitySpawnReason.STRUCTURE);
            enemy.snapTo(test.absolutePos(target), 0, 0);
            enemy.setSpawnUnit(SoldierUnit.find(level.registryAccess(), SoldierFaction.RI, SoldierTier.COMPANY)
                    .orElseThrow().key().identifier());
            enemy.setNoAi(true);
            level.addFreshEntity(enemy);
            var response = EntityCapability.create(Identifier.parse("beatjap:soldier_suppression"), Consumer.class, BooleanSupplier.class);
            @SuppressWarnings("unchecked")
            Consumer<Vec3> suppress = guard.getCapability(response, () -> EmplacementCrew.of(guard).onDuty());
            test.runAfterDelay(6, () -> {
                test.assertTrue(indirect.guarded() && indirect.rounds() == 1, "A teammate in the blast area must hold fire");
                suppress.accept(enemy.position());
                friend.snapTo(test.absoluteVec(new Vec3(4.5, 1, 4.5)));
            });
            test.runAfterDelay(30, () -> test.assertTrue(guard.isAttackPaused() && indirect.rounds() == 1,
                    "A paused guard spent ammunition"));
            test.runAfterDelay(51, () -> {
                test.assertTrue(indirect.rounds() == 0 && !enemy.isAlive() && enemy.getLastDamageSource().getEntity() == guard
                        && CombatRecord.summary(owner).score() == 5 && SkillProgress.get(owner).experience() == 0,
                        "One soldier hit must credit the owner once without personal experience");
                test.assertBlockPresent(Blocks.GLASS, target.below());
                SuppressionChecks.effects(test, friend, 0, 0);
                SkillLinkChecks.invest(owner);
                toggle(owner, guard);
                toggle(owner, guard);
                test.useBlock(at.south(), owner);
            });
            test.runAfterDelay(71, () -> {
                test.assertTrue(direct.guarded() && direct.rounds() == 4, "Expected the same guard at the second station");
                var next = test.spawnWithNoFreeWill(Beatjap.JAPANESE_SOLDIER.get(), target.south());
                suppress.accept(null);
                test.runAfterDelay(4, () -> {
                    test.assertTrue(direct.rounds() == 3 && direct.cycling() && next.isAlive() && next.getLastHurtByMob() == guard,
                            "Expected one direct hit with a longer interval and no personal bonus from the owner");
                    toggle(owner, guard);
                });
                test.runAfterDelay(12, () -> {
                    test.assertTrue(!direct.occupied() && !direct.cycling() && direct.rounds() == 3,
                            "Recall must stop the next shot even with a target still present");
                    test.succeed();
                });
            });
        });
    }

    static void supply(GameTestHelper test) {
        var at = new BlockPos(7, 1, 2);
        var seat = at.east(6);
        for (var pos : BlockPos.betweenClosed(0, 0, 0, 15, 0, 4)) test.setBlock(pos, Blocks.STONE);
        test.setBlock(new BlockPos(1, 1, 0), Blocks.BELL);
        var first = EmplacementDuoChecks.join(test, "SupplyA", test.absoluteVec(new Vec3(5.5, 1, 2.5)));
        var second = EmplacementDuoChecks.join(test, "SupplyB", test.absoluteVec(new Vec3(11.5, 1, 1.5)));
        var team = team(test, first, second);
        first.setYRot(0);
        test.assertTrue(EmplacementChecks.place(test, at, first, EmplacementChecks.kit("type92_infantry_gun", 0)),
                "Cannot place empty crew station");
        var large = test.getBlockEntity(at, EmplacementBlockEntity.class);
        var small = EmplacementChecks.setup(test, seat, "type92_hmg", 0);
        var side = crate(test, at.east(2).north(), second);
        side.setItem(0, new ItemStack(large.kind.ammo(), 3));
        var main = crate(test, seat.south(), second);
        var ammo = small.kind.ammo();
        main.setItem(0, new ItemStack(ammo, 6));
        main.setItem(26, new ItemStack(ammo, 34));

        test.runAfterDelay(61, () -> {
            var guard = recruit(test, first, at.south());
            toggle(first, guard);
            test.useBlock(at, first);
            test.runAfterDelay(25, () -> {
                test.assertTrue(large.guarded() && !large.reloading() && side.getItem(0).getCount() == 3,
                        "An unrelated player supplied the guard");
                for (var player : List.of(first, second))
                    test.getLevel().getScoreboard().addPlayerToTeam(player.getScoreboardName(), team);
                first.snapTo(Vec3.atBottomCenterOf(small.getBlockPos().east()));
                test.useBlock(seat, first);
                var helper = recruit(test, second, seat.west().north());
                toggle(second, helper);
                test.useBlock(seat, second);
                test.runAfterDelay(24, () -> {
                    test.assertTrue(large.supplyingSoldier() == guard && small.operator() == first
                            && small.supplyingSoldier() == helper && side.getItem(0).getCount() == 3,
                            "Expected a solo guard and a player's assistant to fetch without prepayment");
                    toggle(second, helper);
                    test.assertTrue(!small.reloading() && small.supplyingSoldier() == null && main.countItem(ammo) == 40,
                            "Recall must cancel without debiting the crate");
                    toggle(second, helper);
                    test.useBlock(seat, second);
                });
                test.runAfterDelay(65, () -> {
                    test.assertTrue(small.supplyingSoldier() == helper && small.rounds() == 0,
                            "Reassignment must wait a full reload");
                    main.removeItem(26, 8);
                    first.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ammo, 4));
                    second.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ammo, 5));
                    EmplacementSeat.control(first, new Emplacements.Control(first.getVehicle().getId(), true));
                    test.useBlock(seat, second);
                });
            });
        });
        test.runAfterDelay(185, () -> {
            test.assertTrue(ItemStack.matches(large.equipment(), EmplacementChecks.kit("type92_infantry_gun", 1))
                    && side.getItem(0).getCount() == 2, "The teammate's corner crate must pay for exactly one round");
            test.assertTrue(small.rounds() == 30 && !small.reloading() && main.getItem(0).isEmpty()
                    && main.getItem(26).getCount() == 2 && first.getMainHandItem().getCount() == 4
                    && second.getMainHandItem().getCount() == 5, "Only the live crate should pay for the available space");
            test.succeed();
        });
    }

    static void run(GameTestHelper test) {
        var at = new BlockPos(7, 1, 2);
        var level = test.getLevel();
        for (var pos : BlockPos.betweenClosed(0, 0, 0, 10, 0, 4)) test.setBlock(pos, Blocks.STONE);
        test.setBlock(new BlockPos(1, 1, 0), Blocks.BELL);
        var station = EmplacementChecks.deployLarge(test, at, "type92_infantry_gun");
        var original = station.equipment();
        var first = EmplacementDuoChecks.join(test, "GuardA", test.absoluteVec(new Vec3(4.5, 1, 2.5)));
        var second = EmplacementDuoChecks.join(test, "GuardB", test.absoluteVec(new Vec3(3.5, 1, 1.5)));
        var board = level.getScoreboard();
        var team = team(test, first, second);

        test.runAfterDelay(61, () -> {
            var guard = recruit(test, first, at.west(4).south());
            toggle(second, guard);
            test.assertTrue(!EmplacementCrew.selecting(second) && guard.getOrderNotice() == null,
                    "Another player selected or redirected the recruit");
            toggle(first, guard);
            var start = guard.position();
            test.useBlock(at.west(), first);
            var duty = station.crew(Role.OPERATOR);
            test.assertTrue(duty != null && duty.anchor().equals(test.absolutePos(at)) && !station.occupied()
                    && start.equals(guard.position()) && !first.isPassenger(), "Side cell must order a walk, not mount or teleport");

            test.runAfterDelay(50, () -> {
                var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
                guard.saveWithoutId(output);
                var saved = output.buildResult();
                test.assertTrue(station.guarded() && duty.post().equals(guard.blockPosition()) && !station.canRemove(first)
                        && station.operator() == null && !guard.isPassenger() && guard.shouldBeSaved()
                        && saved.contains("owner") && !saved.contains("guard_post"), "Expected an independently saved guard at " + duty.post()
                        + ", got " + guard.position());
                var helper = recruit(test, second, at.west(5).north());
                toggle(second, helper);
                second.snapTo(Vec3.atBottomCenterOf(station.getBlockPos().west(2).north()));
                test.useBlock(at, second);
                test.assertTrue(station.crew(Role.ASSISTANT) == null && station.crew(Role.OPERATOR) == duty,
                        "An unallied owner took a role");
                for (var player : List.of(first, second)) board.addPlayerToTeam(player.getScoreboardName(), team);
                test.useBlock(at, second);
                var pending = station.crew(Role.ASSISTANT);
                test.assertTrue(pending != null && pending.ownerId().equals(second.getUUID()), "Friendly order rejected");
                test.runAfterDelay(60, () -> {
                    var assist = station.crew(Role.ASSISTANT);
                    test.assertTrue(station.assisted() && assist.soldier() == helper
                            && helper.blockPosition().distManhattan(guard.blockPosition()) == 1,
                            "Assistant " + helper.position() + " -> " + pending.post() + ", guard " + guard.position()
                                    + " -> " + duty.post() + ", still assigned " + helper.onCrew() + "/" + guard.onCrew());
                    toggle(second, guard);
                    test.assertTrue(station.guarded(), "A teammate recalled someone else's guard");
                    toggle(first, guard);
                    test.useBlock(at.west(), second);
                    test.assertTrue(station.operator() == second && !helper.onCrew() && !guard.onCrew(),
                            "Recall must immediately yield to a player and release the assistant");
                    second.stopRiding();
                    second.snapTo(Vec3.atBottomCenterOf(station.getBlockPos().west(3).north()));
                    toggle(first, guard);
                    test.useBlock(at, first);
                    test.runAfterDelay(8, () -> {
                        test.assertTrue(station.guarded(), "Guard did not return after player exit");
                        test.setBlock(at.east().below(), Blocks.AIR);
                        var drops = test.getEntities(EntityTypes.ITEM);
                        test.assertTrue(!guard.onCrew() && EmplacementCrew.of(guard) == null && !station.occupied()
                                && drops.size() == 1 && ItemStack.matches(original, drops.getFirst().getItem()),
                                "Lost support must release the guard and return exactly one unchanged kit");
                        test.succeed();
                    });
                });
            });
        });
    }
}
