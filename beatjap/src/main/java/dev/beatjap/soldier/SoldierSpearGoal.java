package dev.beatjap.soldier;

import java.util.EnumSet;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

// Keeps the vanilla spear cycle for soldiers outside the Monster hierarchy.
final class SoldierSpearGoal extends Goal {
    private final FactionSoldier soldier;
    private int engagementTicks;
    private int retreatTicks;
    private @Nullable Vec3 awayPos;
    private boolean finished;

    SoldierSpearGoal(FactionSoldier soldier) {
        this.soldier = soldier;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return canFight() && !soldier.isUsingItem();
    }

    @Override
    public boolean canContinueToUse() {
        return !finished && canFight();
    }

    private boolean canFight() {
        return soldier.getTarget() != null && soldier.getMainHandItem().has(DataComponents.KINETIC_WEAPON);
    }

    @Override
    public void start() {
        soldier.setAggressive(true);
        engagementTicks = -1;
        retreatTicks = 0;
        awayPos = null;
        finished = false;
    }

    @Override
    public void stop() {
        soldier.getNavigation().stop();
        soldier.setAggressive(false);
        soldier.stopUsingItem();
    }

    @Override
    public void tick() {
        var target = soldier.getTarget();
        var weapon = soldier.getMainHandItem().get(DataComponents.KINETIC_WEAPON);
        if (target == null || weapon == null) {
            return;
        }

        var navigation = soldier.getNavigation();
        double distanceSq = soldier.distanceToSqr(target);
        double distance = Math.sqrt(distanceSq);
        double speed = soldier.getRootVehicle() instanceof Mob mount ? mount.chargeSpeedModifier() : 1.0;
        int mountDistance = soldier.isPassenger() ? 2 : 0;
        soldier.lookAt(target, 30.0F, 30.0F);
        soldier.getLookControl().setLookAt(target, 30.0F, 30.0F);

        if (engagementTicks < 0) {
            if (distanceSq > 100.0) {
                navigation.moveTo(target, speed);
                return;
            }
            engagementTicks = reducedTickDelay(weapon.computeDamageUseDuration());
            soldier.startUsingItem(InteractionHand.MAIN_HAND);
        }

        if (engagementTicks > 0 && --engagementTicks == 0) {
            soldier.stopUsingItem();
            awayPos = LandRandomPos.getPosAway(soldier, Math.max(0.0, 9 + mountDistance - distance),
                    Math.max(1.0, 11 + mountDistance - distance), 7, target.position());
            retreatTicks = 1;
        }

        if (retreatTicks > 0 && ++retreatTicks > reducedTickDelay(100)) {
            finished = true;
        } else if (awayPos != null) {
            navigation.moveTo(awayPos.x, awayPos.y, awayPos.z, speed);
            if (navigation.isDone()) {
                finished = retreatTicks > 0;
                awayPos = null;
            }
        } else {
            navigation.moveTo(target, speed);
            if (distanceSq < 4.0 || navigation.isDone()) {
                awayPos = LandRandomPos.getPosAway(soldier, 6 + mountDistance - distance,
                        7 + mountDistance - distance, 7, target.position());
            }
        }
    }
}
