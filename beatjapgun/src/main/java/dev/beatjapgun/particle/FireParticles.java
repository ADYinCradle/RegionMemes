package dev.beatjapgun.particle;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.EmplacementRig;
import net.minecraft.core.Direction.Axis;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.particles.TrailParticleOption;
import net.minecraft.core.registries.Registries;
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
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class FireParticles {
    static final DeferredRegister<ParticleType<?>> TYPES = DeferredRegister.create(Registries.PARTICLE_TYPE, BeatjapGun.MOD_ID);
    static final DeferredHolder<ParticleType<?>, SimpleParticleType> CANNON_SMOKE =
            TYPES.register("cannon_smoke", () -> new SimpleParticleType(false));
    static final int EXPANSION_TICKS = 20;

    private FireParticles() {}

    public static void handheld(ServerLevel level, Player player, InteractionHand hand, Vec3 eye, Vec3 look, HitResult hit) {
        var up = player.getUpVector(1);
        var side = look.cross(up).scale(hand.asArm(player.getMainArm()) == HumanoidArm.RIGHT ? 1 : -1);
        var pos = eye.add(look.scale(1.05)).add(side.scale(.28)).subtract(up.scale(.22));
        var counts = FireParticleConfig.HANDHELD;
        flash(level, pos, look, counts.flash().get(), .04);
        int smokeCount = counts.smoke().get();
        if (smokeCount > 0) smoke(level, pos, side, smokeCount);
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
        int smokeCount = counts.smoke().get();
        if (smokeCount > 0) {
            var side = Vec3.directionFromRotation(0, rotation.y + 90);
            if (large) cannonSmoke(level, pos, side, station.kind, smokeCount);
            else smoke(level, pos, side, smokeCount);
            for (int i = 0; i < aim.arc().size(); i += 3) {
                var point = aim.arc().get(i);
                level.sendParticles(ParticleTypes.SMOKE, point.x, point.y, point.z, 1, 0, 0, 0, .005);
            }
        }
        dust(level, aim.hit(), counts.dust().get(), large);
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

    private static void smoke(ServerLevel level, Vec3 pos, Vec3 side, int count) {
        double radius = .035;
        var drift = side.scale(.065);
        level.sendParticles(ParticleTypes.WHITE_SMOKE, pos.x - radius, pos.y, pos.z - radius, count,
                radius * 2, radius, radius * 2, drift.x, .025, drift.z, RandomizationType.ALTERNATIVE_WITH_SPEED);
    }

    private static void cannonSmoke(ServerLevel level, Vec3 pos, Vec3 side, Kind kind, int count) {
        double radius = switch (kind) {
            case TYPE94_37MM_AT_GUN, PAK36, TYPE89_DISCHARGER -> .36;
            case TYPE96_150MM_HOWITZER, SFH18, BARREL_PROJECTOR -> .60;
            default -> .48;
        };
        // Split the existing count across the sight line. A zero-count packet would still spawn one particle.
        var offset = side.scale(radius);
        plume(level, pos, offset, (count + 1) / 2, radius);
        if (count > 1) plume(level, pos, offset.reverse(), count / 2, radius);
    }

    private static void plume(ServerLevel level, Vec3 pos, Vec3 offset, int count, double radius) {
        double spread = radius * .15;
        var start = pos.add(offset).add(-spread, 0, -spread);
        var drift = offset.scale(1.0 / EXPANSION_TICKS);
        level.sendParticles(CANNON_SMOKE.get(), start.x, start.y, start.z, count, spread * 2, radius * .55, spread * 2,
                drift.x, .026, drift.z, RandomizationType.ALTERNATIVE);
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
