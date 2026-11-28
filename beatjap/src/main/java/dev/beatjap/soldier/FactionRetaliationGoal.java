package dev.beatjap.soldier;

import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;

final class FactionRetaliationGoal extends HurtByTargetGoal {
    private final TagKey<EntityType<?>> faction;

    FactionRetaliationGoal(PathfinderMob mob, TagKey<EntityType<?>> faction) {
        super(mob);
        this.faction = faction;
        this.setAlertOthers();
    }

    @Override
    protected void alertOthers() {
        var attacker = this.mob.getTarget();
        if (attacker == null || !this.mob.is(this.faction)) {
            return;
        }

        double range = this.getFollowDistance();
        var bounds = this.mob.getBoundingBox().inflate(range, 10.0, range);
        var allies = this.mob.level().getEntitiesOfClass(Mob.class, bounds,
                other -> other != this.mob && other.isAlive() && other.is(this.faction)
                        && other.getTarget() == null && !other.isAlliedTo(attacker));
        for (Mob ally : allies) {
            this.alertOther(ally, attacker);
        }
    }
}
