package dev.beatjap.soldier;

import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.ai.targeting.TargetingConditions;

final class RecruitOwnerTargetGoal extends TargetGoal {
    private final FactionSoldier soldier;
    private final boolean defense;
    private int lastHandled;
    private int attackTime;

    RecruitOwnerTargetGoal(FactionSoldier soldier, boolean defense) {
        super(soldier, false);
        this.soldier = soldier;
        this.defense = defense;
        setFlags(EnumSet.of(Flag.TARGET));
    }

    @Override
    public boolean canUse() {
        var owner = soldier.getNearbyOwner();
        if (owner == null) {
            return false;
        }
        var attacker = defense ? owner.getLastHurtByMob() : owner.getLastHurtMob();
        attackTime = defense ? owner.getLastHurtByMobTimestamp() : owner.getLastHurtMobTimestamp();
        if (attackTime == lastHandled || attacker == null || !canAttack(attacker, TargetingConditions.DEFAULT)) {
            return false;
        }
        targetMob = attacker;
        return true;
    }

    @Override
    public void start() {
        soldier.setTarget(targetMob);
        lastHandled = attackTime;
        super.start();
    }
}
