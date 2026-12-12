package dev.tides;

import com.mojang.authlib.GameProfile;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.registries.RegisterEvent;

/** Exercise the live AI, not a second scheduler that imitates it. */
@EventBusSubscriber(modid = Tides.MOD_ID)
public final class BossChecks {
    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.fromNamespaceAndPath(Tides.NAMESPACE, "empress"),
                () -> BossChecks::verify);
    }

    private static void verify(GameTestHelper test) {
        var world = test.getLevel();
        TestCourt.prepare(test);
        var empress = test.spawn(Tides.BOSS.get(), 2, 1, 2);
        var fighter = new FakePlayer(world, new GameProfile(UUID.randomUUID(), "TideGuard"));
        fighter.setGameMode(GameType.SURVIVAL);
        fighter.setPermanentlyInvulnerable(false);
        fighter.setInvulnerableTime(0);
        fighter.connection.markClientLoaded();
        fighter.getAttribute(Attributes.MAX_HEALTH).setBaseValue(80);
        fighter.setHealth(80);
        place(test, empress, fighter);
        world.addNewPlayer(fighter);
        test.assertTrue(world.getDifficulty() == Difficulty.NORMAL && fighter.getArmorValue() == 0,
                "Raw damage checks require normal difficulty and an unarmoured player");
        test.assertTrue(empress.phase() == 1 && empress.getHealth() == 520, "Initial form or attributes incorrect");
        test.assertTrue(empress.getAttributeValue(Attributes.ATTACK_DAMAGE) == 28, "Incorrect boss attack attribute");

        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(empress.getTarget() == fighter && empress.move().hit > 0,
                        "No spontaneous attack on the visible survival player"))
                .thenWaitUntil(() -> test.assertTrue(fighter.getHealth() < 80, "Opening attack never dealt damage"))
                .thenExecute(() -> {
                    place(test, empress, fighter);
                    fighter.setHealth(80);
                    fighter.damageCooldownTime = 0;
                    empress.begin(Move.SWEEP);
                })
                .thenWaitUntil(() -> test.assertTrue(empress.moveAge() == Move.SWEEP.hit, "Missed first sweep"))
                .thenExecute(() -> {
                    checkDamage(test, fighter, 26, "First sweep");
                    fighter.setHealth(80);
                    fighter.damageCooldownTime = 0;
                })
                .thenWaitUntil(() -> test.assertTrue(empress.moveAge() == Move.SWEEP.second, "Missed second sweep"))
                .thenExecute(() -> {
                    checkDamage(test, fighter, 30, "Second sweep");
                    test.assertTrue(empress.hurtServer(world, world.damageSources().playerAttack(fighter), 200),
                            "Player damage ignored during sweep recovery");
                    test.assertTrue(empress.getHealth() < 347, "Player damage failed to cross the phase threshold");
                })
                .thenWaitUntil(() -> test.assertTrue(empress.phase() == 2 && empress.move() == Move.SHIFT,
                        "Did not enter the winged form"))
                .thenWaitUntil(() -> test.assertTrue(empress.move() == Move.IDLE, "Transition never ended"))
                .thenExecute(() -> empress.setHealth(170))
                .thenWaitUntil(() -> test.assertTrue(empress.phase() == 3 && empress.move() == Move.SHIFT,
                        "Did not enter the abyssal form"))
                .thenWaitUntil(() -> test.assertTrue(empress.move() == Move.IDLE, "Final transition never ended"))
                .thenExecute(() -> {
                    place(test, empress, fighter);
                    fighter.setHealth(80);
                    // FakePlayer.tick() is empty, so the preceding sweep's hurt
                    // cooldown would otherwise survive both form transitions.
                    fighter.damageCooldownTime = 0;
                    empress.begin(Move.RIFT);
                })
                .thenExecuteAfter(16, () -> test.assertTrue(fighter.getHealth() == 80, "Rift damaged before its tell"))
                .thenWaitUntil(() -> test.assertTrue(empress.moveAge() == Move.RIFT.hit, "Missing first rift mark"))
                .thenExecute(() -> {
                    test.assertTrue(empress.move() == Move.RIFT, "First rift interrupted");
                    checkDamage(test, fighter, 30, "First rift");
                    fighter.setHealth(80);
                    fighter.damageCooldownTime = 0;
                })
                .thenWaitUntil(() -> test.assertTrue(empress.moveAge() == Move.RIFT.second, "Missing second rift mark"))
                .thenExecute(() -> {
                    test.assertTrue(empress.move() == Move.RIFT, "Second rift interrupted");
                    checkDamage(test, fighter, 30, "Second rift");
                    empress.resetEncounter();
                    place(test, empress, fighter);
                    fighter.setHealth(80);
                    fighter.damageCooldownTime = 0;
                    empress.setTarget(fighter);
                    empress.begin(Move.SWEEP);
                })
                .thenExecuteAfter(8, () -> {
                    // Cross behind after the first tell commits, before either contact tick.
                    fighter.snapTo(Vec3.atBottomCenterOf(test.absolutePos(new BlockPos(0, 1, 0))), -45, 0);
                })
                .thenExecuteAfter(22, () -> {
                    test.assertTrue(fighter.getHealth() == 80, "A committed sweep tracked a rear flank");
                    test.assertTrue(empress.move() == Move.SWEEP && Math.abs(Mth.wrapDegrees(empress.facingYaw() + 45)) < 1,
                            "Flank shortened the recovery or caused an instant turn");
                })
                .thenWaitUntil(() -> test.assertTrue(empress.move() == Move.IDLE, "No recovery after a missed sweep"))
                .thenExecute(() -> test.assertTrue(Math.abs(Mth.wrapDegrees(empress.facingYaw() + 45)) <= 19,
                        "Turn exceeded the per-tick limit"))
                .thenWaitUntil(() -> test.assertTrue(empress.move() == Move.CRUSH, "No response to a close rear flank"))
                .thenExecute(() -> {
                    test.assertTrue(empress.moveAge() < 2 && fighter.getHealth() == 80, "Retaliation skipped the tell");
                    empress.practice(2);
                    test.assertTrue(empress.phase() == 2, "Practice form not selected");
                    empress.resetEncounter();
                    test.assertTrue(empress.phase() == 1 && empress.move() == Move.IDLE && empress.getTarget() == null
                            && empress.getHealth() == empress.getMaxHealth(), "Incomplete encounter reset");
                    place(test, empress, fighter);
                    checkCover(test, empress, fighter);
                    empress.hurtServer(world, world.damageSources().playerAttack(fighter), 1000);
                    test.assertTrue(empress.isDeadOrDying(), "Lethal damage was ignored");
                    var rewards = world.getEntitiesOfClass(ItemEntity.class, empress.getBoundingBox().inflate(1),
                            item -> item.getItem().is(Tides.RELIC.get()));
                    test.assertTrue(rewards.size() == 1 && rewards.getFirst().getItem().getCount() == 1,
                            "Expected exactly one abyssal tear");
                    world.removePlayerImmediately(fighter, Entity.RemovalReason.DISCARDED);
                    empress.discard();
                })
                .thenSucceed();
    }

    private static void place(GameTestHelper test, WhaleEmpress boss, FakePlayer player) {
        boss.snapTo(Vec3.atBottomCenterOf(test.absolutePos(new BlockPos(2, 1, 2))), -45, 0);
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(new BlockPos(4, 1, 4))), 135, 0);
        player.setDeltaMovement(Vec3.ZERO);
    }

    private static void checkDamage(GameTestHelper test, FakePlayer player, int expected, String attack) {
        float damage = player.getMaxHealth() - player.getHealth();
        test.assertTrue(damage == expected, attack + " expected " + expected + " damage, got " + damage);
    }

    private static void checkCover(GameTestHelper test, WhaleEmpress boss, FakePlayer player) {
        player.setHealth(80);
        player.damageCooldownTime = 0;
        for (boolean covered : new boolean[] {true, false}) {
            for (int y = 2; y <= 3; y++) test.setBlock(3, y, 3, covered ? Blocks.STONE : Blocks.AIR);
            var bolt = new TideBolt(boss.getEyePosition(), player.getEyePosition());
            boolean stopped = false;
            for (int tick = 0; tick < 4 && !stopped; tick++) {
                stopped = bolt.finished(test.getLevel(), boss, List.of(player));
            }
            test.assertTrue(stopped, "Bolt missed both cover and target");
            checkDamage(test, player, covered ? 0 : 25, covered ? "Covered bolt" : "Open bolt");
        }
    }
}
