package dev.tides;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.phys.Vec3;

/** Use the actual hit geometry for the tells. No client classes on a dedicated server. */
final class TideEffects {
    private static final ParticleOptions CYAN = new DustParticleOptions(0x14DEFF, 1.35F);
    private static final ParticleOptions PEARL = new DustParticleOptions(0xFFF5BD, 1.65F);
    private static final ParticleOptions IRIS = new DustParticleOptions(0xBB77FF, 1.55F);
    private static final Vec3 SOUTH = new Vec3(0, 0, 1);

    private TideEffects() {}

    static void sound(ServerLevel level, Vec3 where, SoundEvent sound, float pitch) {
        level.playSound(null, where.x, where.y, where.z, sound, SoundSource.HOSTILE, 1.5F, pitch);
    }

    static void cue(ServerLevel level, Vec3 where, Move move) {
        switch (move) {
            case SHIFT -> sound(level, where, SoundEvents.ELDER_GUARDIAN_AMBIENT, 1.35F);
            case STAGGER -> sound(level, where, SoundEvents.AMETHYST_CLUSTER_BREAK, 0.7F);
            case SWEEP, ECHO -> sound(level, where, SoundEvents.TRIDENT_RETURN, 0.75F);
            case LUNGE, DIVE -> sound(level, where, SoundEvents.BREEZE_SHOOT, 0.53F);
            case GRAVITY -> sound(level, where, SoundEvents.CONDUIT_DEACTIVATE, 0.64F);
            case CRUSH, WINGS -> sound(level, where, SoundEvents.ELDER_GUARDIAN_AMBIENT_LAND, 1.3F);
            case VOLLEY, RIFT -> sound(level, where, SoundEvents.CONDUIT_ACTIVATE, 1.26F);
            default -> {}
        }
    }

    private static void point(ServerLevel level, Vec3 pos, ParticleOptions particle) {
        level.sendParticles(particle, false, true, pos.x, pos.y, pos.z, 1, 0, 0, 0, 0);
    }

    static void burst(ServerLevel level, Vec3 center, double radius) {
        level.sendParticles(ParticleTypes.GUST, center.x, center.y + 0.6, center.z,
                3, radius * 0.35, 0.2, radius * 0.35, 0.05);
        level.sendParticles(ParticleTypes.ELECTRIC_SPARK, center.x, center.y + 0.4, center.z,
                22, radius * 0.5, 0.3, radius * 0.5, 0.13);
        sound(level, center, SoundEvents.TRIDENT_HIT_GROUND, 0.76F);
    }

    static void bolt(ServerLevel level, Vec3 pos, Vec3 velocity) {
        point(level, pos, PEARL);
        point(level, pos.subtract(velocity.scale(0.42)), CYAN);
        level.sendParticles(ParticleTypes.END_ROD, pos.x, pos.y, pos.z, 2, 0.08, 0.08, 0.08, 0.02);
    }

    static void lane(ServerLevel level, Vec3 from, Vec3 to, double halfWidth, int remaining) {
        if (remaining % 4 != 0 && remaining != 1) return;
        Vec3 side = to.subtract(from).horizontal().normalize().yRot((float) (Math.PI / 2)).scale(halfWidth);
        for (int i = 0; i <= 8; i++) {
            Vec3 mid = from.lerp(to, i / 8.0).add(0, 0.2, 0);
            point(level, mid.add(side), remaining <= 4 ? PEARL : CYAN);
            point(level, mid.subtract(side), remaining <= 4 ? PEARL : CYAN);
        }
    }

    static void ring(ServerLevel level, Vec3 center, double radius, int remaining, boolean echo) {
        if (remaining != 1 && remaining % 4 != 0) return;
        arc(level, center, SOUTH, radius, 180, remaining, echo);
        if (remaining > 0 && remaining <= 8) {
            point(level, center.add(0, 0.22 + remaining * 0.32, 0), PEARL);
        }
    }

    static void arc(ServerLevel level, Vec3 center, Vec3 forward, double radius,
                    double halfAngle, int remaining, boolean echo) {
        if (remaining != 1 && remaining % 4 != 0) return;
        boolean strike = remaining == 0;
        ParticleOptions color = remaining <= 4 ? PEARL : echo ? IRIS : CYAN;
        int steps = halfAngle >= 180 ? 20 : 12;
        for (int i = 0; i <= steps; i++) {
            float angle = (float) Math.toRadians(halfAngle * (2.0 * i / steps - 1));
            Vec3 radial = forward.yRot(angle);
            Vec3 end = center.add(radial.scale(radius)).add(0, strike ? 0.9 : 0.19, 0);
            point(level, end, color);
            if (halfAngle < 180 && (i == 0 || i == steps)) {
                point(level, center.add(radial.scale(radius * 0.6)).add(0, 0.19, 0), color);
            }
            if (strike && halfAngle < 180 && i % 3 == 0) {
                point(level, end.subtract(radial.scale(0.85)), ParticleTypes.SWEEP_ATTACK);
            }
        }
        if (remaining == 4) sound(level, center, SoundEvents.AMETHYST_CLUSTER_HIT, 1.7F);
    }
}
