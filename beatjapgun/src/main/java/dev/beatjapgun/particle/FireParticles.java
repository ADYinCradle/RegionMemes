package dev.beatjapgun.particle;

import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementRig;
import net.minecraft.core.Direction.Axis;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.particles.TrailParticleOption;
import net.minecraft.network.protocol.game.ClientboundLevelParticlesPacket.RandomizationType;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;

public final class FireParticles {
    private FireParticles() {}

    public static void handheld(ServerLevel level, Player player, InteractionHand hand, Vec3 eye, Vec3 look, HitResult hit) {
        var up = player.getUpVector(1);
        var side = look.cross(up).scale(hand.asArm(player.getMainArm()) == HumanoidArm.RIGHT ? 1 : -1);
        var pos = eye.add(look.scale(1.05)).add(side.scale(.28)).subtract(up.scale(.22));
        var counts = FireParticleConfig.HANDHELD;
        flash(level, pos, look, counts.flash().get(), .04);
        smoke(level, pos, side, counts.smoke().get(), false);
        dust(level, hit, counts.dust().get(), false);
    }

    public static void emplaced(ServerLevel level, Vec2 rotation, EmplacementBlockEntity station, EmplacementAim aim) {
        boolean large = !station.kind.machineGun();
        var facing = station.getBlockState().getValue(HorizontalDirectionalBlock.FACING);
        var rig = EmplacementRig.of(station.kind);
        var pivot = Vec3.atLowerCornerOf(station.getBlockPos()).add(rig.center() / 16, rig.y() / 16, rig.center() / 16)
                .relative(facing, (rig.center() - rig.z()) / 16);
        var pitch = EmplacementRig.pitch(station.kind, rotation.x);
        var offset = rig.tip().xRot((float) Math.toRadians(-pitch));
        var look = Vec3.directionFromRotation(0, rotation.y).scale(-offset.z).add(0, offset.y, 0);
        var pos = pivot.add(look.scale(1.0 / 16));
        var counts = large ? FireParticleConfig.MORTAR : FireParticleConfig.MOUNTED;
        flash(level, pos, look.normalize(), counts.flash().get(), large ? .14 : .05);
        smoke(level, pos, Vec3.directionFromRotation(0, rotation.y + 90), counts.smoke().get(), large);
        dust(level, aim.hit(), counts.dust().get(), large);
        if (counts.smoke().get() > 0) {
            for (int i = 0; i < aim.arc().size(); i += 3) {
                var point = aim.arc().get(i);
                level.sendParticles(ParticleTypes.SMOKE, point.x, point.y, point.z, 1, 0, 0, 0, .005);
            }
        }
    }

    private static void flash(ServerLevel level, Vec3 pos, Vec3 look, int count, double spread) {
        if (count == 0) return;
        // Short, full-bright pixels converge locally. Vanilla FLASH would fill the camera.
        int core = (count + 2) / 3;
        var tip = pos.add(look.scale(spread * 2));
        level.sendParticles(new TrailParticleOption(tip, 0xffe497, 2), pos.x, pos.y, pos.z,
                core, spread * .4, spread * .4, spread * .4, 0);
        if (count > core)
            level.sendParticles(new TrailParticleOption(tip, 0xff8526, 3), tip.x, tip.y, tip.z,
                    count - core, spread, spread, spread, 0);
    }

    private static void smoke(ServerLevel level, Vec3 pos, Vec3 side, int count, boolean large) {
        if (count == 0) return;
        int dark = large ? count / 4 : 0;
        if (dark > 0) level.sendParticles(ParticleTypes.LARGE_SMOKE, pos.x, pos.y + .16, pos.z,
                dark, .13, .07, .13, .025);
        double radius = large ? .22 : .035;
        var drift = side.scale(large ? .12 : .065);
        level.sendParticles(ParticleTypes.WHITE_SMOKE, pos.x - radius, pos.y, pos.z - radius, count - dark,
                radius * 2, radius, radius * 2, drift.x, large ? .12 : .025, drift.z, RandomizationType.ALTERNATIVE_WITH_SPEED);
    }

    private static void dust(ServerLevel level, HitResult hit, int count, boolean large) {
        if (count == 0 || hit.getType() != HitResult.Type.BLOCK) return;
        var block = (BlockHitResult) hit;
        if (block.isWorldBorderHit() || !level.isLoaded(block.getBlockPos())) return;
        var state = level.getBlockState(block.getBlockPos());
        if (!state.shouldSpawnTerrainParticles()) return;
        var pos = hit.getLocation().relative(block.getDirection(), large ? .24 : .08);
        var dust = new BlockParticleOption(large ? ParticleTypes.DUST_PILLAR : ParticleTypes.BLOCK, state);
        var axis = block.getDirection().getAxis();
        double width = large ? 1.1 : .065;
        double depth = large ? .14 : .035;
        level.sendParticles(dust, pos.x, pos.y, pos.z, count, axis == Axis.X ? depth : width,
                axis == Axis.Y ? depth : width, axis == Axis.Z ? depth : width, .045);
    }
}
