package dev.beatjap.soldier;

import dev.beatjap.battle.BattleDemolition;
import java.util.Comparator;
import java.util.EnumSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

final class BattleSapperGoal extends Goal {
    private static final ResourceKey<VillagerProfession> ARSENAL_WORKER = ResourceKey.create(
            Registries.VILLAGER_PROFESSION, Identifier.fromNamespaceAndPath("beatjapgun", "arsenal_worker"));
    private static final int CAPTURE_RADIUS = 16;
    private static final double CAPTURE_REACH_SQ = 2.5 * 2.5;
    private static final int WITHDRAW_DISTANCE = 48;
    private static final int REPLAN_TICKS = 40;

    private final FactionSoldier soldier;
    private long nextPlan;
    private @Nullable Path path;
    private @Nullable BlockPos machine;
    private @Nullable Villager worker;
    private boolean acted;

    BattleSapperGoal(FactionSoldier soldier) {
        this.soldier = soldier;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    static boolean isArsenalWorker(LivingEntity entity) {
        return entity instanceof Villager villager && villager.getVillagerData().profession().is(ARSENAL_WORKER);
    }

    @Override
    public boolean canUse() {
        if (!soldier.isBattleSapper() || !(soldier.level() instanceof ServerLevel level)
                || !soldier.onGround() && !soldier.isInLiquid()
                || level.getGameTime() < nextPlan) return false;
        nextPlan = level.getGameTime() + REPLAN_TICKS;
        var captive = soldier.findBattleCaptive(level);
        if (captive != null) {
            path = withdrawalPath(captive);
            return true;
        }
        path = BattleDemolition.findPath(level, soldier);
        if (path != null) {
            machine = path.getTarget();
            return true;
        }
        if (soldier.hasTakenBattleCaptive()) return false;
        var nearby = level.getEntitiesOfClass(Villager.class, soldier.getBoundingBox().inflate(CAPTURE_RADIUS),
                candidate -> canCapture(candidate) && soldier.distanceToSqr(candidate) <= CAPTURE_RADIUS * CAPTURE_RADIUS);
        nearby.sort(Comparator.comparingDouble(soldier::distanceToSqr));
        for (var candidate : nearby) {
            path = soldier.getNavigation().createPath(candidate, 1);
            if (withinCaptureReach(candidate) || path != null && path.canReach()) {
                worker = candidate;
                return true;
            }
        }
        return false;
    }

    @Override
    public void start() {
        acted = false;
        soldier.getNavigation().stop();
        if (path != null) soldier.getNavigation().moveTo(path, machine == null && worker == null ? 0.8 : 1.0);
    }

    @Override
    public boolean canContinueToUse() {
        if (acted || !soldier.isBattleSapper() || !(soldier.level() instanceof ServerLevel level)
                || level.getGameTime() >= nextPlan) return false;
        if (machine != null) return BattleDemolition.isMachine(level, machine);
        if (worker != null) return canCapture(worker);
        return soldier.findBattleCaptive(level) != null;
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        if (!(soldier.level() instanceof ServerLevel level)) return;
        if (machine != null) {
            acted = BattleDemolition.plant(level, soldier, machine);
        } else if (worker != null && canCapture(worker) && withinCaptureReach(worker)) {
            if (worker.isSleeping()) worker.stopSleeping();
            worker.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
            worker.getNavigation().stop();
            worker.setLeashedTo(soldier, true);
            soldier.recordBattleCaptive(worker);
            acted = true;
            nextPlan = level.getGameTime();
        } else if (worker == null) {
            var captive = soldier.findBattleCaptive(level);
            if (captive != null && soldier.distanceToSqr(captive) > 5 * 5) soldier.getNavigation().stop();
        }
    }

    @Override
    public void stop() {
        soldier.getNavigation().stop();
        machine = null;
        worker = null;
        path = null;
    }

    private @Nullable Path withdrawalPath(Villager captive) {
        var target = soldier.getBattleTarget();
        if (target == null || soldier.distanceToSqr(captive) > 5 * 5) return null;
        var center = Vec3.atCenterOf(target);
        if (soldier.position().subtract(center).horizontalDistanceSqr() >= WITHDRAW_DISTANCE * WITHDRAW_DISTANCE) return null;
        var step = DefaultRandomPos.getPosAway(soldier, 14, 7, center);
        return step == null ? null : soldier.getNavigation().createPath(BlockPos.containing(step), 1);
    }

    private boolean withinCaptureReach(Villager candidate) {
        return soldier.distanceToSqr(candidate) <= CAPTURE_REACH_SQ && soldier.getSensing().hasLineOfSight(candidate);
    }

    private static boolean canCapture(Villager candidate) {
        return candidate.isAlive() && !candidate.isTrading() && !candidate.isPassenger() && !candidate.isVehicle()
                && candidate.getLeashData() == null && isArsenalWorker(candidate);
    }
}
