package dev.beatjap.soldier;

import dev.beatjap.recruit.Recruitment;
import java.util.EnumSet;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.level.pathfinder.WalkNodeEvaluator;
import net.minecraft.world.phys.Vec3;

final class RecruitMovementGoal extends Goal {
    static final int GUARD_RADIUS = 12;
    private final FactionSoldier soldier;
    private int pathDelay;

    RecruitMovementGoal(FactionSoldier soldier) {
        this.soldier = soldier;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override
    public boolean canUse() {
        return shouldMove(6.0);
    }

    @Override
    public boolean canContinueToUse() {
        return shouldMove(2.5);
    }

    private boolean shouldMove(double followDistance) {
        if (soldier.getOwnerId() == null || soldier.isPassenger() || soldier.isLeashed()) {
            return false;
        }
        BlockPos post = soldier.getGuardPost();
        if (post != null) {
            if (soldier.onCrew()) return !post.equals(soldier.blockPosition());
            return !post.closerToCenterThan(soldier.position(), GUARD_RADIUS)
                    || soldier.getTarget() == null && !post.closerToCenterThan(soldier.position(), 1.5);
        }
        var owner = soldier.getNearbyOwner();
        return owner != null && (!soldier.closerThan(owner, Recruitment.followTeleportDistance())
                || soldier.getTarget() == null && !soldier.closerThan(owner, followDistance));
    }

    @Override
    public void start() {
        pathDelay = 0;
    }

    @Override
    public void stop() {
        soldier.getNavigation().stop();
    }

    @Override
    public void tick() {
        if (--pathDelay > 0) {
            return;
        }
        pathDelay = adjustedTickDelay(10);
        BlockPos post = soldier.getGuardPost();
        if (post != null) {
            soldier.getNavigation().moveTo(post.getX() + 0.5, post.getY(), post.getZ() + 0.5, soldier.onCrew() ? 0 : 1, 1.0);
            return;
        }
        var owner = soldier.getNearbyOwner();
        if (owner != null) {
            if (!soldier.closerThan(owner, Recruitment.followTeleportDistance())
                    && teleportNear(owner.level(), owner.blockPosition())) {
                soldier.getNavigation().stop();
            } else {
                soldier.getNavigation().moveTo(owner, 1.1);
            }
        }
    }

    private boolean teleportNear(ServerLevel level, BlockPos center) {
        var random = soldier.getRandom();
        for (int attempt = 0; attempt < 10; attempt++) {
            int x = random.nextInt(-3, 4);
            int z = random.nextInt(-3, 4);
            if (Math.abs(x) < 2 && Math.abs(z) < 2) {
                continue;
            }
            var feet = center.offset(x, random.nextInt(-1, 2), z);
            if (!level.isInWorldBounds(feet) || !level.getWorldBorder().isWithinBounds(feet) || !level.hasChunkAt(feet)
                    || WalkNodeEvaluator.getPathTypeStatic(soldier, feet) != PathType.WALKABLE) {
                continue;
            }
            var target = Vec3.atBottomCenterOf(feet);
            var box = soldier.getBoundingBox().move(target.subtract(soldier.position()));
            if (level.noCollision(soldier, box) && !level.containsAnyLiquid(box)) {
                soldier.teleportTo(target.x, target.y, target.z);
                soldier.setDeltaMovement(Vec3.ZERO);
                soldier.resetFallDistance();
                return true;
            }
        }
        return false;
    }
}
