package dev.tides;

import java.util.List;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** A short-lived shot owned by the encounter. Never tracks after release. */
final class TideBolt {
    static final double SPEED = 1.32;
    private Vec3 pos;
    private final Vec3 velocity;
    private int remaining = 48;

    TideBolt(Vec3 origin, Vec3 destination) {
        pos = origin;
        velocity = destination.subtract(origin).normalize().scale(SPEED);
    }

    /** Stop at the nearest collision, even when this tick crosses the entire target. */
    boolean finished(ServerLevel level, WhaleEmpress boss, List<ServerPlayer> players) {
        if (--remaining < 0) return true;
        HitResult wall = level.clip(new ClipContext(pos, pos.add(velocity),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, boss));
        Vec3 end = wall.getLocation();
        ServerPlayer first = null;
        for (ServerPlayer player : players) {
            if (!player.isAlive()) continue;
            AABB box = player.getBoundingBox().inflate(0.28);
            Vec3 hit = box.contains(pos) ? pos : box.clip(pos, end).orElse(null);
            if (hit != null) {
                first = player;
                end = hit;
            }
        }
        TideEffects.bolt(level, end, velocity);
        if (first != null) {
            // Let vanilla shields use the direction of travel, even after the boss moves.
            DamageSource source = new DamageSource(boss.damageSources().mobAttack(boss).typeHolder(),
                    boss, boss, end.subtract(velocity));
            boss.damage(level, first, source, 12.5F);
        }
        pos = end;
        return first != null || wall.getType() != HitResult.Type.MISS;
    }
}
