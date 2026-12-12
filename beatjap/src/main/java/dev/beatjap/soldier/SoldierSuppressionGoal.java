package dev.beatjap.soldier;

import java.util.EnumSet;
import java.util.HashSet;
import java.util.function.BooleanSupplier;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.pathfinder.PathType;
import net.minecraft.world.level.pathfinder.WalkNodeEvaluator;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

final class SoldierSuppressionGoal extends Goal {
    private static final int RADIUS = 5;
    private final FactionSoldier soldier;
    private Vec3 source;
    private BooleanSupplier onDuty;
    private boolean needsCover;
    private long nextSearch;

    SoldierSuppressionGoal(FactionSoldier soldier) {
        this.soldier = soldier;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    void takeCover(Vec3 source, BooleanSupplier onDuty) {
        this.source = source;
        this.onDuty = onDuty;
        needsCover = true;
        if (soldier.isAttackPaused()) return;
        // Running attacks can tick once before the selector next evaluates priorities.
        for (var goal : soldier.getGoalSelector().getAvailableGoals())
            if (goal.isRunning() && goal.getFlags().contains(Flag.MOVE)) goal.stop();
        soldier.getNavigation().stop();
    }

    @Override public boolean canUse() { return soldier.isAttackPaused(); }
    @Override public boolean requiresUpdateEveryTick() { return true; }

    @Override
    public void tick() {
        if (!soldier.isAttackPaused()) return;
        var navigation = soldier.getNavigation();
        if (onDuty.getAsBoolean()) {
            navigation.stop();
            return;
        }
        var level = soldier.level();
        if (!needsCover || !soldier.onGround() || level.getGameTime() < nextSearch) return;
        needsCover = false;
        nextSearch = level.getGameTime() + 10;
        navigation.stop();
        if (covered(soldier.position())) return;

        var start = soldier.blockPosition();
        var candidates = new HashSet<BlockPos>();
        for (var pos : BlockPos.betweenClosed(start.offset(-RADIUS, -1, -RADIUS), start.offset(RADIUS, 1, RADIUS))) {
            if (pos.distSqr(start) > RADIUS * RADIUS || !level.getWorldBorder().isWithinBounds(pos)
                    || !level.hasChunksAt(pos.offset(-1, 0, -1), pos.offset(1, 0, 1))
                    || WalkNodeEvaluator.getPathTypeStatic(soldier, pos) != PathType.WALKABLE)
                continue;
            var feet = Vec3.atBottomCenterOf(pos);
            if (covered(feet) && level.noBlockCollision(soldier, soldier.getBoundingBox().move(feet.subtract(soldier.position()))))
                candidates.add(pos.immutable());
        }
        if (candidates.isEmpty()) return;
        var path = navigation.createPath(candidates, 0);
        if (path != null && path.canReach()) navigation.moveTo(path, 1.0);
    }

    private boolean covered(Vec3 feet) {
        var from = BlockPos.containing(source);
        var to = BlockPos.containing(feet);
        return soldier.level().hasChunksAt(BlockPos.min(from, to), BlockPos.max(from, to))
                && blocked(feet.add(0, soldier.getEyeHeight(), 0)) && blocked(feet.add(0, soldier.getBbHeight() * .5, 0));
    }

    private boolean blocked(Vec3 to) {
        return soldier.level().clip(new ClipContext(source, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, soldier))
                .getType() == HitResult.Type.BLOCK;
    }
}
