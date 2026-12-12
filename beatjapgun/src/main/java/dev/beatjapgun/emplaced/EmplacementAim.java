package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.GunCombat;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.common.NeoForge;
import org.jspecify.annotations.Nullable;

public record EmplacementAim(Vec3 origin, HitResult hit, List<Vec3> arc, @Nullable String error) {
    public boolean valid() { return error == null; }
    public double distance() { return origin.distanceTo(hit.getLocation()); }
    public Component message() { return Component.translatable("emplaced.beatjapgun." + error); }

    static EmplacementAim trace(Player player, EmplacementBlockEntity station, double spread) {
        // Validate the same sight line as the preview before sampling the actual shot.
        var sight = trace(player, station);
        if (!sight.valid() || spread == 0) return sight;
        var look = player.getLookAngle();
        var side = look.cross(Math.abs(look.y) > .99 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        var up = side.cross(look);
        var random = player.getRandom();
        double cos = 1 - random.nextDouble() * (1 - Math.cos(Math.toRadians(spread)));
        double sin = Math.sqrt(1 - cos * cos);
        double azimuth = random.nextDouble() * 2 * Math.PI;
        var direction = look.scale(cos).add(side.scale(sin * Math.cos(azimuth))).add(up.scale(sin * Math.sin(azimuth)));
        var end = sight.origin.add(direction.scale(station.kind.range()));
        return segment(player, station.getBlockPos(), sight.origin, end, true);
    }

    public static EmplacementAim trace(Player player, EmplacementBlockEntity station) {
        var pos = station.getBlockPos();
        var eye = player.getEyePosition();
        var look = player.getLookAngle();
        boolean indirect = station.kind.indirect();
        int range = station.kind.range();
        var sight = segment(player, pos, eye, eye.add(look.scale(range * 2)), !indirect);
        var target = sight.hit();
        if (!indirect && sight.distance() > range && target.getType() == HitResult.Type.MISS) {
            var end = eye.add(look.scale(range));
            return new EmplacementAim(eye, miss(end), List.of(), null);
        }
        if (sight.distance() > range || indirect && target.getType() == HitResult.Type.MISS && sight.valid())
            return new EmplacementAim(eye, target, List.of(), "range");
        if (!indirect || !sight.valid()) return sight;

        var start = Vec3.atBottomCenterOf(pos).add(0, .9, 0);
        var end = target.getLocation();
        double distance = start.distanceTo(end);
        double lift = Math.max(2, distance * .3);
        int steps = (int) Math.ceil(distance + 2 * lift);
        var points = new ArrayList<Vec3>(steps);
        var from = start;
        for (int i = 1; i <= steps; i++) {
            double t = (double) i / steps;
            var to = start.lerp(end, t).add(0, 4 * lift * t * (1 - t), 0);
            var part = segment(player, pos, from, to, true);
            if (!part.valid()) return part;
            if (part.hit().getType() != HitResult.Type.MISS) {
                target = part.hit();
                break;
            }
            if (i < steps) points.add(to);
            from = to;
        }
        points.add(target.getLocation());
        return new EmplacementAim(start, target, points,
                blastLoaded(player.level(), target.getLocation()) ? null : "unloaded");
    }

    // Vanilla explosion rays also visit air. Reserve their full reach plus a neighbor update.
    private static boolean blastLoaded(Level level, Vec3 center) {
        int pad = 2 + (int) Math.ceil(Math.max(EmplacementConfig.POWER.get() * 2,
                Math.max(EmplacementConfig.RADIUS.get(), EmplacementConfig.FORT_RADIUS.get())));
        var block = BlockPos.containing(center);
        for (int x = (block.getX() - pad) >> 4; x <= (block.getX() + pad) >> 4; x++)
            for (int z = (block.getZ() - pad) >> 4; z <= (block.getZ() + pad) >> 4; z++)
                if (level.getChunkSource().getChunkNow(x, z) == null) return false;
        return true;
    }

    private static BlockHitResult miss(Vec3 end) {
        return BlockHitResult.miss(end, Direction.UP, BlockPos.containing(end));
    }

    private static EmplacementAim segment(Player player, BlockPos station, Vec3 from, Vec3 to, boolean entities) {
        var level = player.level();
        var block = BlockGetter.traverseBlocks(from, to, CollisionContext.of(player), (context, cursor) -> {
            if (cursor.equals(station)) return null;
            var chunk = level.getChunkSource().getChunkNow(cursor.getX() >> 4, cursor.getZ() >> 4);
            if (chunk == null || !level.getWorldBorder().isWithinBounds(cursor) || level.isOutsideBuildHeight(cursor))
                return miss(new AABB(cursor).clip(from, to).orElse(from));
            var state = chunk.getBlockState(cursor);
            return state.getCollisionShape(level, cursor, context).clip(from, to, cursor);
        }, context -> (BlockHitResult) null);
        var end = block == null ? to : block.getLocation();
        if (entities) {
            var entity = ProjectileUtil.getEntityHitResult(level, player, from, end, new AABB(from, end).inflate(1),
                    e -> e.canBeHitByProjectile() && !e.isSpectator() && !player.isPassengerOfSameVehicle(e), 0);
            if (entity != null) return new EmplacementAim(from, entity, List.of(), null);
        }
        if (block == null) return new EmplacementAim(from, miss(end), List.of(), null);
        return new EmplacementAim(from, block, List.of(), block.getType() == HitResult.Type.MISS ? "unloaded" : null);
    }

    void resolve(ServerLevel level, Player player, EmplacementBlockEntity station, ItemStack kit) {
        var event = new EmplacementImpactEvent(player, station, this);
        var kind = station.kind;
        var end = hit.getLocation();
        level.playSound(null, station.getBlockPos(), SoundEvents.FIREWORK_ROCKET_BLAST, SoundSource.BLOCKS,
                2, kind.indirect() ? .55F : 1.1F);
        player.gameEvent(GameEvent.PROJECTILE_SHOOT);
        if (kind.indirect()) {
            for (int i = 0; i < arc.size(); i += 3) {
                var point = arc.get(i);
                level.sendParticles(ParticleTypes.SMOKE, point.x, point.y, point.z, 1, 0, 0, 0, .005);
            }
            EmplacementBlast.explode(level, event, kit, kind.damage(kit));
        } else {
            NeoForge.EVENT_BUS.post(event);
            if (hit instanceof EntityHitResult entity)
                GunCombat.mountedHit(level, player, kit, entity, distance(), kind.range(), kind.damage(kit), kind.interval());
            if (hit.getType() != HitResult.Type.MISS)
                level.sendParticles(ParticleTypes.CRIT, end.x, end.y, end.z, 4, .06, .06, .06, .035);
            var flash = origin.add(player.getLookAngle().scale(1.4)).add(0, -.25, 0);
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, flash.x, flash.y, flash.z, 2, .025, .025, .025, .025);
        }
    }
}
