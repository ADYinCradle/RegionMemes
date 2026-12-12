package dev.beatjapgun.emplaced.client;

import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementCrew;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.Vec2;

final class CrewFacing {
    private static final int TURN_TICKS = 4, RETURN_TICKS = 8;
    private static final Map<EmplacementBlockEntity, Turn> TURNS = new WeakHashMap<>();

    private static final class Turn {
        Vec2 from, to;
        long start, seen;
        int duration;

        Turn(Vec2 rest) {
            from = to = rest;
            duration = RETURN_TICKS;
        }

        Vec2 sample(long now, float partialTick) {
            if (now - start >= duration) return to;
            float t = Math.clamp((now - start + partialTick) / duration, 0, 1);
            return new Vec2(Mth.lerp(t, from.x, to.x), Mth.rotLerp(t, from.y, to.y));
        }
    }

    // Both renderers sample the same world-space pitch and yaw, independent of draw order.
    static Vec2 sample(EmplacementBlockEntity station, float partialTick) {
        var level = station.getLevel();
        long now = level.getGameTime();
        var rest = new Vec2(0, station.getBlockState().getValue(HorizontalDirectionalBlock.FACING).toYRot());
        var turn = TURNS.get(station);
        if (turn != null && now - turn.seen > RETURN_TICKS) {
            TURNS.remove(station);
            turn = null;
        }
        var target = rest;
        boolean aiming = false;
        if (station.guarded() && level.getEntity(station.clientGuardId()) instanceof Mob guard && guard.isAlive()) {
            if (turn == null) {
                turn = new Turn(rest);
                TURNS.put(station, turn);
            }
            var look = station.clientGuardLook();
            aiming = look != null && now - station.lastShot() < EmplacementCrew.LOOK_TICKS;
            var pos = station.getBlockPos();
            target = aiming ? look : new Vec2(0, (float) Math.toDegrees(Math.atan2(guard.getX() - pos.getX() - .5,
                    pos.getZ() + .5 - guard.getZ())));
        } else if (turn == null) return rest;
        else if ((!station.guarded() && station.occupied()) || (turn.to.equals(rest) && now - turn.start >= turn.duration)) {
            TURNS.remove(station);
            return rest;
        }
        if (!target.equals(turn.to)) {
            turn.from = turn.sample(now, 0);
            turn.to = target;
            turn.start = now;
            turn.duration = aiming ? TURN_TICKS : RETURN_TICKS;
        }
        turn.seen = now;
        return turn.sample(now, partialTick);
    }

    static void clear(EmplacementBlockEntity station) {
        TURNS.remove(station);
    }
}
