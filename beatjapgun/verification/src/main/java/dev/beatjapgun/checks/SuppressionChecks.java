package dev.beatjapgun.checks;

import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import java.util.List;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

final class SuppressionChecks {
    static LivingEntity cow(GameTestHelper test, Vec3 position) {
        var cow = test.spawnWithNoFreeWill(EntityTypes.COW, position);
        cow.setNoGravity(true);
        return cow;
    }

    static void fire(Player player, Vec3 point) {
        player.lookAt(Anchor.EYES, point);
        player.getRandom().setSeed(1);
        EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), false));
    }

    static void effects(GameTestHelper test, LivingEntity target, int nausea, int blindness) {
        var sway = target.getEffect(MobEffects.NAUSEA);
        var dark = target.getEffect(MobEffects.BLINDNESS);
        test.assertTrue((sway == null ? nausea == 0 : sway.getDuration() == nausea && sway.getAmplifier() == 0)
                && (dark == null ? blindness == 0 : dark.getDuration() == blindness && dark.getAmplifier() == 0),
                "Expected nausea " + nausea + " and blindness " + blindness + ", got " + sway + " and " + dark);
    }

    static void mobs(GameTestHelper test) {
        var gun = new BlockPos(2, 15, 0);
        var stop = gun.east(16).above();
        for (int x = 2; x < 20; x++) for (int z = 0; z < 6; z++) test.setBlock(x, 14, z, Blocks.STONE);
        var station = EmplacementChecks.setup(test, gun, "maxim_type24", 4);
        test.setBlock(stop, Blocks.STONE);
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        var light = test.spawnWithNoFreeWill(EntityTypes.HUSK, new Vec3(5.5, 15, 2.5));
        var heavy = test.spawnWithNoFreeWill(EntityTypes.HUSK, new Vec3(10.5, 15, 1.5));
        var target = test.spawn(EntityTypes.COW, new Vec3(11.7, 15, 1.5));
        target.setNoAi(true);
        var passive = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(14.5, 15, 1.5));
        var source = test.absoluteVec(new Vec3(14.5, 15, .5));
        var start = light.position();
        test.runAfterDelay(31, () -> fire(EmplacementChecks.mount(test, gun), aim));
        test.runAfterDelay(34, () -> fire(station.operator(), aim));
        test.runAfterDelay(37, () -> fire(station.operator(), aim));
        test.runAfterDelay(38, () -> {
            passive.getRandom().setSeed(1);
            // Isolate vanilla pursuit and melee from random wandering and other tests' targets.
            for (var husk : List.of(light, heavy)) {
                husk.setTarget(target);
                husk.getGoalSelector().addGoal(1, new MeleeAttackGoal(husk, 1, true));
            }
        });
        test.runAfterDelay(48, () -> {
            fire(station.operator(), aim);
            station.operator().stopRiding();
        });
        test.runAfterDelay(58, () -> {
            test.assertTrue(light.distanceToSqr(start) < .01 && light.getTarget() == target,
                    "Light suppression stops movement for 20 ticks without dropping the target");
            test.assertTrue(passive.distanceToSqr(source) > 4 && passive.getTarget() == null,
                    "A passive mob must flee the resolved source without acquiring an enemy");
        });
        test.runAfterDelay(65, () -> {
            test.assertTrue(light.distanceToSqr(start) > .25, "A light pass during cooldown must not delay pursuit");
            light.discard();
        });
        test.runAfterDelay(89, () -> test.assertTrue(heavy.getTarget() == target && !heavy.isAlliedTo(target)
                && target.getHealth() == target.getMaxHealth(), "A heavy refresh pauses melee for another 40 ticks"));
        test.runAfterDelay(95, () -> {
            test.assertTrue(target.getLastHurtByMob() == heavy, "Melee resumes against the original target");
            test.succeed();
        });
    }

    static void run(GameTestHelper test) {
        var gun = new BlockPos(3, 31, 4);
        var mortar = new BlockPos(3, 31, 0);
        var stop = gun.east(9).above();
        var ground = mortar.east(14).below();
        var cover = ground.above().south();
        var station = EmplacementChecks.setup(test, gun, "maxim_type24", 5);
        EmplacementChecks.setup(test, mortar, "mortar_82", 1);
        test.setBlock(stop, Blocks.STONE);
        test.setBlock(ground, Blocks.GLASS);
        test.setBlock(cover, Blocks.GLASS);
        var near = cow(test, new Vec3(7.5, 31.25, 3.5));
        var outer = cow(test, new Vec3(7.5, 31, .5));
        var behind = cow(test, new Vec3(17.5, 31, 2.5));
        var aim = Vec3.atCenterOf(test.absolutePos(stop));
        test.runAfterDelay(31, () -> fire(EmplacementChecks.mount(test, gun), aim));
        test.runAfterDelay(47, () -> fire(station.operator(), aim));
        test.runAfterDelay(51, () -> fire(station.operator(), aim));
        test.runAfterDelay(53, () -> {
            effects(test, near, 0, 0); // The first pass fell out of the rolling window.
            var player = EmplacementChecks.mount(test, mortar);
            fire(player, Vec3.atBottomCenterOf(test.absolutePos(ground.above())));
            player.stopRiding();
            fire(station.operator(), aim);
        });
        test.runAfterDelay(54, () -> {
            effects(test, near, 140, 26); // Light blast followed by a heavy burst in the same tick.
            effects(test, outer, 110, 0);
            test.assertTrue(test.getLevel().isEmptyBlock(test.absolutePos(cover)), "The blast must remove the glass");
            effects(test, behind, 0, 0);
        });
        test.runAfterDelay(60, () -> fire(station.operator(), aim));
        test.runAfterDelay(61, () -> {
            effects(test, near, 133, 26);
            station.operator().stopRiding();
            for (var mob : List.of(near, outer, behind)) mob.discard();
            for (var pos : List.of(gun, mortar, gun.below(), mortar.below(), stop)) test.setBlock(pos, Blocks.AIR);
            test.succeed();
        });
    }
}
