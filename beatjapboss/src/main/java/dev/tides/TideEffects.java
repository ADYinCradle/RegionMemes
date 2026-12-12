package dev.tides;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.particles.TrailParticleOption;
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
    private static final ParticleOptions CORE = new DustParticleOptions(0xFFFCC2, 3.9F);
    private static final ParticleOptions EMBER = new DustParticleOptions(0xFF5226, 3.0F);
    private static final int ICE = 0x27F2FF, ORCHID = 0xF252FF, CORAL = 0xFF4323;
    private static final int GOLD = 0xFFCC23, WHITE = 0xFFFFEC;

    private TideEffects() {}

    static void sound(ServerLevel level, Vec3 where, SoundEvent sound, float pitch) {
        level.playSound(null, where.x, where.y, where.z, sound, SoundSource.HOSTILE, 1.5F, pitch);
    }

    static void cue(ServerLevel level, Vec3 where, Move move) {
        switch (move) {
            case SHIFT -> sound(level, where, SoundEvents.ELDER_GUARDIAN_AMBIENT, 1.35F);
            case SWEEP, ECHO -> sound(level, where, SoundEvents.TRIDENT_RETURN, 0.75F);
            case LUNGE, DIVE -> sound(level, where, SoundEvents.BREEZE_SHOOT, 0.53F);
            case GRAVITY -> sound(level, where, SoundEvents.CONDUIT_DEACTIVATE, 0.64F);
            case CRUSH, WINGS -> sound(level, where, SoundEvents.ELDER_GUARDIAN_AMBIENT_LAND, 1.3F);
            case VOLLEY, RIFT -> sound(level, where, SoundEvents.CONDUIT_ACTIVATE, 1.26F);
            case FAN -> sound(level, where, SoundEvents.BREEZE_CHARGE, 1.22F);
            case RAIN -> sound(level, where, SoundEvents.RESPAWN_ANCHOR_CHARGE, 1.45F);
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

    // Unlike scaled dust, a trail stays full-bright and has an explicit lifetime.
    // Each cluster takes one packet. The small spread collapses toward its target.
    private static void flare(ServerLevel level, Vec3 from, Vec3 to, int color, int ticks, int count) {
        level.sendParticles(new TrailParticleOption(to, color, ticks), false, true,
                from.x, from.y, from.z, count, .085, .055, .085, 0);
    }

    private static void chime(ServerLevel level, Vec3 pos, float pitch) {
        level.playSound(null, pos.x, pos.y, pos.z, SoundEvents.NOTE_BLOCK_PLING.value(),
                SoundSource.HOSTILE, .85F, pitch);
    }

    static void bolt(ServerLevel level, Vec3 pos, Vec3 velocity) {
        // Bridge the distance travelled this tick without drawing beyond the collision point.
        point(level, pos.subtract(velocity.scale(.65)), EMBER);
        point(level, pos, CORE);
        flare(level, pos, pos, WHITE, 3, 5);
        flare(level, pos.subtract(velocity.scale(.46)), pos, GOLD, 3, 4);
        flare(level, pos.subtract(velocity), pos.subtract(velocity.scale(.5)), CORAL, 4, 3);
    }

    static void aim(ServerLevel level, Vec3 from, Vec3 to, int remaining, boolean fan) {
        if (remaining != 7 && remaining != 4 && remaining != 1) return;
        Vec3 ray = to.subtract(from);
        double distance = ray.length();
        if (distance < .001) return;
        Vec3 direction = ray.scale(1 / distance);
        // Keep projecting through the frozen aim point so a sidestep reveals the shot's path.
        double reach = distance + 3.5;
        int steps = Math.clamp((int) Math.ceil(reach / 1.2), 5, fan ? 9 : 17);
        int color = remaining == 1 ? GOLD : fan ? ORCHID : CORAL;
        for (int i = 1; i <= steps; i++) {
            Vec3 p = from.add(direction.scale(reach * i / steps));
            flare(level, p, p.add(direction.scale(.4)), i % 4 == 0 ? WHITE : color, 4, fan ? 2 : 3);
        }
        if (!fan) {
            flare(level, from, from, remaining == 1 ? WHITE : GOLD, 4, 6);
            if (remaining == 7) chime(level, to, 1.58F);
        }
    }

    static void lane(ServerLevel level, Vec3 from, Vec3 to, double halfWidth, int remaining) {
        if (remaining != 10 && remaining != 6 && remaining != 3 && remaining != 1) return;
        Vec3 axis = to.subtract(from).horizontal();
        Vec3 side = axis.normalize().yRot((float) (Math.PI / 2)).scale(halfWidth);
        int steps = Math.clamp((int) Math.ceil(axis.length() / 1.35), 4, 14);
        int color = remaining <= 3 ? GOLD : CORAL;
        for (int i = 0; i <= steps; i++) {
            Vec3 mid = from.lerp(to, (double) i / steps).add(0, .21, 0);
            // Raised posts keep both edges visible from inside the lane.
            boolean post = i % 3 == 0 || i == steps;
            for (int sign = -1; sign <= 1; sign += 2) {
                Vec3 edge = mid.add(side.scale(sign));
                flare(level, edge, edge.add(0, post ? 1.1 : .18, 0),
                        post ? WHITE : color, Math.min(remaining + 1, 5), 3);
            }
        }
        Vec3 tip = from.lerp(to, (11 - remaining) / 10.0).add(0, .56, 0);
        flare(level, tip.add(side.scale(.5)), tip, color, 4, 4);
        flare(level, tip.subtract(side.scale(.5)), tip, color, 4, 4);
        if (remaining == 10) chime(level, to, .78F);
    }

    static void ring(ServerLevel level, Vec3 center, double radius, int remaining, boolean echo) {
        if (remaining % 4 != 0) return;
        boundary(level, center, radius, remaining, echo ? ORCHID : ICE);
        if (remaining == 4) chime(level, center, 1.22F);
    }

    static void mark(ServerLevel level, Vec3 center, double radius, int remaining) {
        // The second rift starts with just eleven ticks of warning.
        if (remaining != 14 && remaining != 11 && remaining != 7 && remaining != 3 && remaining != 0) return;
        boundary(level, center, radius, remaining, CORAL);
        if (remaining == 0) return;
        // A descending beacon reads from outside, while four inward streaks read at the player's feet.
        Vec3 base = center.add(0, .18, 0);
        double h = .34 * remaining;
        flare(level, base.add(0, h, 0), base.add(0, Math.max(0, h - 1.36), 0), WHITE, 5, 5);
        for (int i = 0; i < 4; i++) {
            Vec3 offset = new Vec3(radius, 0, 0).yRot((float) (i * Math.PI / 2));
            flare(level, base.add(offset), base.add(offset.scale(.25)), remaining <= 3 ? WHITE : GOLD, 5, 3);
        }
        if (remaining == 11 || remaining == 3) chime(level, center, remaining == 11 ? .94F : 1.46F);
    }

    private static void boundary(ServerLevel level, Vec3 center, double radius, int remaining, int color) {
        int steps = Math.clamp((int) Math.ceil(radius * 4.5), 14, 36);
        int rim = remaining == 0 ? WHITE : remaining <= 4 ? GOLD : color;
        for (int i = 0; i < steps; i++) {
            double angle = i * (2 * Math.PI / steps);
            Vec3 foot = center.add(radius * Math.cos(angle), .18, radius * Math.sin(angle));
            boolean high = i % 3 == 0;
            // Rise directly over the true radius, leaving the centre clear at eye level.
            flare(level, foot, foot.add(0, high ? 1.25 : .25, 0),
                    high && remaining > 0 ? WHITE : rim, remaining == 0 ? 3 : 5, 3);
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
