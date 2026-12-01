package dev.beatjap.soldier;

import java.util.EnumSet;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntitySelector;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

final class SquadMarchGoal extends Goal {
    private static final int SEARCH_RADIUS = 96;
    private static final int STEP_DISTANCE = 14;
    private final FactionSoldier soldier;
    private long nextPathTime;
    private @Nullable Path path;
    private double speed;

    SquadMarchGoal(FactionSoldier soldier) {
        this.soldier = soldier;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        if (!soldier.isSquadMember() || soldier.getTarget() != null || !(soldier.level() instanceof ServerLevel level)
                || level.getGameTime() < nextPathTime) {
            return false;
        }
        nextPathTime = level.getGameTime() + 40;
        var leader = soldier.getSquadLeader();
        if (leader == null) {
            return false;
        }
        if (leader != soldier) {
            speed = 1.0;
            path = pathToward(leader.position(), 4.0);
        } else {
            speed = 0.75;
            path = leaderPath(level);
        }
        return path != null;
    }

    private @Nullable Path leaderPath(ServerLevel level) {
        BlockPos target = soldier.getBattleTarget();
        if (target != null) {
            return pathToward(Vec3.atBottomCenterOf(target), 4.0);
        }
        var bell = level.getPoiManager().findClosest(poi -> poi.is(PoiTypes.MEETING), level::isLoaded,
                soldier.blockPosition(), SEARCH_RADIUS, PoiManager.Occupancy.ANY);
        if (bell.isPresent()) {
            return pathToward(Vec3.atBottomCenterOf(bell.get()), 6.0);
        }
        var player = level.getNearestPlayer(soldier.getX(), soldier.getY(), soldier.getZ(), SEARCH_RADIUS,
                EntitySelector.NO_CREATIVE_OR_SPECTATOR);
        return player == null ? null : pathToward(player.position(), 6.0);
    }

    private @Nullable Path pathToward(Vec3 target, double stopDistance) {
        double distance = soldier.distanceToSqr(target);
        if (distance <= stopDistance * stopDistance) {
            return null;
        }
        Vec3 step = distance <= STEP_DISTANCE * STEP_DISTANCE ? target
                : DefaultRandomPos.getPosTowards(soldier, STEP_DISTANCE, 7, target, Math.PI / 4);
        return step == null ? null : soldier.getNavigation().createPath(BlockPos.containing(step), 1);
    }

    @Override
    public void start() {
        soldier.getNavigation().moveTo(path, speed);
    }

    @Override
    public boolean canContinueToUse() {
        return soldier.getTarget() == null && !soldier.getNavigation().isDone()
                && soldier.level().getGameTime() < nextPathTime;
    }

    @Override
    public void stop() {
        soldier.getNavigation().stop();
    }
}
