package dev.tides;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.fluids.FluidType;

/** A stationary, persistent visitor. Keep her AI enabled for eye contact and idle gestures. */
public final class DeepseekNpc extends PathfinderMob {
    public DeepseekNpc(EntityType<? extends DeepseekNpc> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        setPermanentlyInvulnerable(true);
    }

    public static AttributeSupplier.Builder attributes() {
        return createMobAttributes().add(Attributes.MAX_HEALTH, 20)
                .add(Attributes.MOVEMENT_SPEED, 0).add(Attributes.FOLLOW_RANGE, 16)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(1, new LookAtPlayerGoal(this, Player.class, 16, 1.0F));
        goalSelector.addGoal(2, new RandomLookAroundGoal(this));
    }

    // The vanilla Invulnerable flag alone still allows damage from creative players.
    @Override public boolean isInvulnerableTo(ServerLevel level, DamageSource source) { return true; }
    @Override public boolean isAttackable() { return false; }
    @Override public boolean canBeAffected(MobEffectInstance effect) { return false; }
    @Override public boolean isPushable() { return false; }
    @Override public boolean isPushedByFluid(FluidType fluid) { return false; }
    @Override public boolean canBeLeashed() { return false; }
    @Override public boolean removeWhenFarAway(double distanceSquared) { return false; }
}
