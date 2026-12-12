package dev.beatjapgun.emplaced.suppression;

import java.util.Arrays;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;

final class Exposure {
    private Exposure() {}

    // Squared distance to a box is piecewise quadratic, with breaks at the six face planes.
    static Vec3 closest(AABB box, Vec3 from, Vec3 to) {
        var delta = to.subtract(from);
        double slope = slope(box, from, delta);
        if (slope >= 0) return from;
        double endSlope = slope(box, to, delta);
        if (endSlope <= 0) return to;
        double[] cuts = {
                (box.minX - from.x) / delta.x, (box.maxX - from.x) / delta.x,
                (box.minY - from.y) / delta.y, (box.maxY - from.y) / delta.y,
                (box.minZ - from.z) / delta.z, (box.maxZ - from.z) / delta.z
        };
        Arrays.sort(cuts);
        double left = 0;
        for (double t : cuts) {
            if (!(t > left && t < 1)) continue;
            double next = slope(box, from.lerp(to, t), delta);
            if (next >= 0) return from.lerp(to, left - slope * (t - left) / (next - slope));
            left = t;
            slope = next;
        }
        return from.lerp(to, left - slope * (1 - left) / (endSlope - slope));
    }

    private static double slope(AABB box, Vec3 p, Vec3 delta) {
        return (p.x - Math.clamp(p.x, box.minX, box.maxX)) * delta.x
                + (p.y - Math.clamp(p.y, box.minY, box.maxY)) * delta.y
                + (p.z - Math.clamp(p.z, box.minZ, box.maxZ)) * delta.z;
    }

    static boolean blocked(ServerLevel level, Vec3 from, Vec3 to, LivingEntity target) {
        return BlockGetter.traverseBlocks(from, to, CollisionContext.of(target), (context, pos) -> {
            var chunk = level.getChunkSource().getChunkNow(pos.getX() >> 4, pos.getZ() >> 4);
            if (chunk == null) return true;
            var shape = chunk.getBlockState(pos).getCollisionShape(level, pos, context);
            return shape.clip(from, to, pos) == null ? null : Boolean.TRUE;
        }, context -> false);
    }
}
