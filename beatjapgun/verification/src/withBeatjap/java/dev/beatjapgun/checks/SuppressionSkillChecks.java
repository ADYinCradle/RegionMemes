package dev.beatjapgun.checks;

import com.mojang.authlib.GameProfile;
import dev.beatjap.Beatjap;
import dev.beatjap.skill.Skill;
import dev.beatjap.skill.SkillProgress;
import dev.beatjap.soldier.FactionSoldier;
import dev.beatjapgun.emplaced.EmplacementCrew;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.registries.RegisterEvent;

@EventBusSubscriber(modid = "beatjapgun_checks")
public final class SuppressionSkillChecks {
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<SkillProgress>> PROGRESS =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjap:skills"));

    @SubscribeEvent
    public static void register(RegisterEvent event) {
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:suppression_skill"),
                () -> SuppressionSkillChecks::run);
        event.register(Registries.TEST_FUNCTION, Identifier.parse("beatjapgun_checks:soldier_response"),
                () -> SuppressionSkillChecks::soldiers);
    }

    private static void run(GameTestHelper test) {
        var level = test.getLevel();
        var gun = new BlockPos(3, 1, 2);
        var stop = gun.east(13).above();
        var station = EmplacementChecks.setup(test, gun, "type92_hmg", 3);
        test.setBlock(stop, Blocks.STONE);
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        var player = new FakePlayer(level, new GameProfile(UUID.randomUUID(), "suppression"));
        player.snapTo(test.absoluteVec(new Vec3(11.5, 1, 3.5)));
        level.addNewPlayer(player);
        player.setData(PROGRESS, new SkillProgress(SkillProgress.required(4), Map.of(Skill.SUPPRESSION, 4)));
        var protectedPlayer = new FakePlayer(level, new GameProfile(UUID.randomUUID(), "protected"));
        protectedPlayer.snapTo(test.absoluteVec(new Vec3(9.5, 1, 3.5)));
        level.addNewPlayer(protectedPlayer);
        protectedPlayer.setData(PROGRESS, SkillProgress.get(player));
        var helmet = SuppressionChecks.cow(test, new Vec3(7.5, 1.25, 1.5));
        helmet.setItemSlot(EquipmentSlot.HEAD, new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("beatjap:m35_helmet"))));
        protectedPlayer.setItemSlot(EquipmentSlot.HEAD, helmet.getItemBySlot(EquipmentSlot.HEAD).copy());
        var ally = test.spawnWithNoFreeWill(Beatjap.NATIONALIST_SOLDIER.get(), new Vec3(13.5, 1, 1.5));
        ally.setNoGravity(true);
        test.runAfterDelay(31, () -> {
            var operator = EmplacementChecks.mount(test, gun);
            ally.setOwner(operator.getUUID());
            SuppressionChecks.fire(operator, aim);
        });
        test.runAfterDelay(34, () -> SuppressionChecks.fire(station.operator(), aim));
        test.runAfterDelay(37, () -> SuppressionChecks.fire(station.operator(), aim));
        test.runAfterDelay(38, () -> {
            try {
                test.assertTrue(Skill.SUPPRESSION.active, "The skill page must show suppression as active");
                SuppressionChecks.effects(test, player, 7, 2);
                SuppressionChecks.effects(test, protectedPlayer, 0, 0);
                SuppressionChecks.effects(test, helmet, 110, 0);
                SuppressionChecks.effects(test, ally, 0, 0);
                test.assertFalse(ally.isHeadDown(), "An operator's own soldier reacted to a friendly pass");
            } finally {
                station.operator().stopRiding();
                level.removePlayerImmediately(player, Entity.RemovalReason.DISCARDED);
                level.removePlayerImmediately(protectedPlayer, Entity.RemovalReason.DISCARDED);
            }
            test.succeed();
        });
    }

    private static void assign(GameTestHelper test, ServerPlayer owner, FactionSoldier soldier, BlockPos station) {
        owner.setShiftKeyDown(true);
        owner.interactOn(soldier, InteractionHand.MAIN_HAND, Vec3.ZERO);
        owner.setShiftKeyDown(false);
        test.useBlock(station, owner);
        test.assertTrue(soldier.onCrew(), "Expected an active order for " + soldier.position());
    }

    private static void soldiers(GameTestHelper test) {
        var gun = new BlockPos(2, 15, 0);
        var stop = gun.east(16).above();
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        var post = new BlockPos(17, 15, 1);
        var destination = post.west(3);
        var start = destination.west(3);
        for (var pos : BlockPos.betweenClosed(1, 14, 0, 19, 14, 5)) test.setBlock(pos, Blocks.STONE);
        for (int y = 15; y <= 16; y++) {
            test.setBlock(11, y, 2, Blocks.STONE);
            test.setBlock(16, y, 2, Blocks.STONE);
        }
        test.setBlock(stop, Blocks.STONE);
        var station = EmplacementChecks.setup(test, gun, "maxim_type24", 4);
        var occupied = EmplacementChecks.setup(test, post, "type92_hmg", 0);
        var pending = EmplacementChecks.setup(test, destination, "type92_hmg", 0);
        var owner = test.makeMockServerPlayerInLevel();
        owner.snapTo(test.absoluteVec(new Vec3(14.5, 15, 3.5)));
        var guard = test.spawn(Beatjap.NATIONALIST_SOLDIER.get(), post.west());
        var walker = test.spawn(Beatjap.NATIONALIST_SOLDIER.get(), start);
        guard.setOwner(owner.getUUID());
        walker.setOwner(owner.getUUID());
        var light = test.spawnWithNoFreeWill(Beatjap.COMMUNIST_SOLDIER.get(), new Vec3(8.5, 15, 2.5));
        var heavy = test.spawn(Beatjap.NATIONALIST_SOLDIER.get(), new Vec3(5.5, 15, 1.5));
        heavy.getGoalSelector().removeAllGoals(goal -> goal instanceof WaterAvoidingRandomStrollGoal);
        var target = test.spawn(EntityTypes.COW, new Vec3(4.25, 15, 1.5));
        target.setNoAi(true);
        var waiting = heavy.position();
        test.runAfterDelay(31, () -> {
            assign(test, owner, guard, post);
            SuppressionChecks.fire(EmplacementChecks.mount(test, gun), aim);
        });
        test.runAfterDelay(34, () -> SuppressionChecks.fire(station.operator(), aim));
        test.runAfterDelay(37, () -> {
            owner.snapTo(test.absoluteVec(new Vec3(12.5, 15, 3.5)));
            assign(test, owner, walker, destination);
            test.assertTrue(occupied.guarded() && !pending.guarded(), "Expected one guard and one walking recruit");
            SuppressionChecks.fire(station.operator(), aim);
        });
        test.runAfterDelay(38, () -> {
            test.assertTrue(light.isCrouching() && light.rangedAttackIntervalMultiplier() == 2 && !light.isAttackPaused(),
                    "Light suppression should crouch and slow ranged attacks only");
            test.assertTrue(guard.isHeadDown() && guard.isAttackPaused() && walker.isAttackPaused(),
                    "Both recruits should react to heavy suppression");
            heavy.setTarget(target);
        });
        test.runAfterDelay(48, () -> {
            SuppressionChecks.fire(station.operator(), aim);
            station.operator().stopRiding();
        });
        test.runAfterDelay(75, () -> {
            test.assertTrue(occupied.guarded() && guard.blockPosition().equals(test.absolutePos(post.west())),
                    "The on-duty soldier abandoned the post");
            test.assertTrue(walker.onCrew() && !pending.guarded() && walker.getZ() > test.absolutePos(start.south()).getZ(),
                    "Walking recruit did not seek cover behind the wall: " + walker.position());
        });
        test.runAfterDelay(85, () -> {
            test.assertTrue(!light.isCrouching() && light.rangedAttackIntervalMultiplier() == 1,
                    "A light pass on cooldown extended suppression");
            test.assertTrue(heavy.isAttackPaused() && heavy.distanceToSqr(waiting) < .01 && heavy.getTarget() == target
                    && target.getHealth() == target.getMaxHealth(), "Heavy refresh must hold melee in open ground");
        });
        test.runAfterDelay(120, () -> {
            try {
                test.assertTrue(!guard.isHeadDown() && !heavy.isAttackPaused() && target.getLastHurtByMob() == heavy,
                        "Attacks did not resume against the original target");
                test.assertTrue(pending.crew(EmplacementCrew.Role.OPERATOR).soldier() == walker && pending.guarded()
                        && owner.getUUID().equals(walker.getOwnerId()), "Recruit did not resume its original order");
            } finally {
                test.getLevel().getServer().getPlayerList().remove(owner);
            }
            test.succeed();
        });
    }
}
