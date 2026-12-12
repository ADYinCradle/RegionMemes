package dev.beatjapgun.emplaced;

import dev.beatjapgun.armory.GunCombat;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.particle.FireParticles;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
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
import net.minecraft.world.phys.Vec2;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.neoforge.common.NeoForge;
import org.jspecify.annotations.Nullable;

public record EmplacementAim(Vec3 origin, HitResult hit, List<Vec3> arc, @Nullable String error) {
    public boolean valid() { return error == null; }
    public double distance() { return origin.distanceTo(hit.getLocation()); }
    public Component message() { return Component.translatable("emplaced.beatjapgun." + error); }

    EmplacementAim spread(LivingEntity operator, EmplacementBlockEntity station, Vec3 look, double spread) {
        if (spread == 0) return this;
        var side = look.cross(Math.abs(look.y) > .99 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        var up = side.cross(look);
        var random = operator.getRandom();
        double cos = 1 - random.nextDouble() * (1 - Math.cos(Math.toRadians(spread)));
        double sin = Math.sqrt(1 - cos * cos);
        double azimuth = random.nextDouble() * 2 * Math.PI;
        var direction = look.scale(cos).add(side.scale(sin * Math.cos(azimuth))).add(up.scale(sin * Math.sin(azimuth)));
        var end = origin.add(direction.scale(station.kind.range()));
        return segment(operator, station.getBlockPos(), origin, end, true);
    }

    public static EmplacementAim trace(Player player, EmplacementBlockEntity station) {
        return trace(player, station, player.getLookAngle());
    }

    static EmplacementAim trace(LivingEntity operator, EmplacementBlockEntity station, Vec3 look) {
        var pos = station.getBlockPos();
        var eye = operator.getEyePosition();
        boolean indirect = station.kind.indirect();
        int range = station.kind.range();
        var sight = segment(operator, pos, eye, eye.add(look.scale(range * 2)), !indirect);
        var target = sight.hit();
        if (station.kind.machineGun() && sight.distance() > range && target.getType() == HitResult.Type.MISS) {
            var end = eye.add(look.scale(range));
            return new EmplacementAim(eye, miss(end), List.of(), null);
        }
        if (sight.distance() > range || !station.kind.machineGun() && target.getType() == HitResult.Type.MISS && sight.valid())
            return new EmplacementAim(eye, target, List.of(), "range");
        if (station.kind.machineGun() || !sight.valid()) return sight;
        if (!indirect) return blast(operator.level(), station.kind, eye, target, List.of());

        var start = Vec3.atBottomCenterOf(pos).add(0, .9, 0);
        if (station.kind.size() == 2) start = start.add(.5, 0, .5);
        var end = target.getLocation();
        double distance = start.distanceTo(end);
        double lift = Math.max(2, distance * .3);
        int steps = (int) Math.ceil(distance + 2 * lift);
        var points = new ArrayList<Vec3>(steps);
        var from = start;
        for (int i = 1; i <= steps; i++) {
            double t = (double) i / steps;
            var to = start.lerp(end, t).add(0, 4 * lift * t * (1 - t), 0);
            var part = segment(operator, pos, from, to, true);
            if (!part.valid()) return part;
            if (part.hit().getType() != HitResult.Type.MISS) {
                target = part.hit();
                break;
            }
            if (i < steps) points.add(to);
            from = to;
        }
        points.add(target.getLocation());
        return blast(operator.level(), station.kind, start, target, points);
    }

    // Vanilla explosion rays also visit air. Reserve their full reach plus a neighbor update.
    private static EmplacementAim blast(Level level, Kind kind, Vec3 start, HitResult hit, List<Vec3> arc) {
        int pad = 2 + (int) Math.ceil(Math.max(kind.power() * 2, Math.max(kind.radius(), kind.fortRadius())));
        var block = BlockPos.containing(hit.getLocation());
        for (int x = (block.getX() - pad) >> 4; x <= (block.getX() + pad) >> 4; x++)
            for (int z = (block.getZ() - pad) >> 4; z <= (block.getZ() + pad) >> 4; z++)
                if (level.getChunkSource().getChunkNow(x, z) == null)
                    return new EmplacementAim(start, hit, arc, "unloaded");
        return new EmplacementAim(start, hit, arc, null);
    }

    private static BlockHitResult miss(Vec3 end) {
        return BlockHitResult.miss(end, Direction.UP, BlockPos.containing(end));
    }

    private static EmplacementAim segment(LivingEntity operator, BlockPos station, Vec3 from, Vec3 to, boolean entities) {
        var level = operator.level();
        var block = BlockGetter.traverseBlocks(from, to, CollisionContext.of(operator), (context, cursor) -> {
            if (cursor.equals(station)) return null;
            var chunk = level.getChunkSource().getChunkNow(cursor.getX() >> 4, cursor.getZ() >> 4);
            if (chunk == null || !level.getWorldBorder().isWithinBounds(cursor) || level.isOutsideBuildHeight(cursor))
                return miss(new AABB(cursor).clip(from, to).orElse(from));
            var state = chunk.getBlockState(cursor);
            return state.getCollisionShape(level, cursor, context).clip(from, to, cursor);
        }, context -> (BlockHitResult) null);
        var end = block == null ? to : block.getLocation();
        if (entities) {
            var entity = ProjectileUtil.getEntityHitResult(level, operator, from, end, new AABB(from, end).inflate(1),
                    e -> e.canBeHitByProjectile() && !e.isSpectator() && !operator.isPassengerOfSameVehicle(e), 0);
            if (entity != null) return new EmplacementAim(from, entity, List.of(), null);
        }
        if (block == null) return new EmplacementAim(from, miss(end), List.of(), null);
        return new EmplacementAim(from, block, List.of(), block.getType() == HitResult.Type.MISS ? "unloaded" : null);
    }

    void resolve(ServerLevel level, EmplacementActor actor, EmplacementBlockEntity station, ItemStack kit, Vec2 rotation) {
        var event = new EmplacementImpactEvent(actor, station, this);
        var kind = station.kind;
        var end = hit.getLocation();
        level.playSound(null, station.getBlockPos(), SoundEvents.FIREWORK_ROCKET_BLAST, SoundSource.BLOCKS,
                2, kind.machineGun() ? 1.1F : .55F);
        event.operator.gameEvent(GameEvent.PROJECTILE_SHOOT);
        FireParticles.emplaced(level, rotation, station, this);
        if (!kind.machineGun()) {
            EmplacementBlast.explode(level, event, kit, kind.damage(kit));
        } else {
            NeoForge.EVENT_BUS.post(event);
            if (hit instanceof EntityHitResult entity)
                GunCombat.mountedHit(level, event.operator, kit, entity, distance(), kind.range(), kind.damage(kit), kind.interval());
            if (hit.getType() != HitResult.Type.MISS)
                level.sendParticles(ParticleTypes.CRIT, end.x, end.y, end.z, 4, .06, .06, .06, .035);
        }
    }
}
