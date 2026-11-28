package dev.beatjap.soldier;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.RangedAttackGoal;
import net.minecraft.world.entity.monster.RangedAttackMob;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.throwableitemprojectile.ThrownLingeringPotion;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionContents;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.component.SwingAnimation;
import net.minecraft.world.level.Level;

public final class JapaneseGasSoldier extends JapaneseSoldier implements RangedAttackMob {
    public JapaneseGasSoldier(EntityType<? extends JapaneseGasSoldier> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return JapaneseSoldier.createAttributes()
                .add(Attributes.FOLLOW_RANGE, INFANTRY_FOLLOW_RANGE * 0.7)
                .add(Attributes.ATTACK_DAMAGE, 0.0)
                .add(Attributes.ARMOR, 3.0);
    }

    @Override
    protected void registerAttackGoals() {
        this.goalSelector.addGoal(2, new RangedAttackGoal(this, 1.0, 60, 10.0F));
    }

    @Override
    public boolean canBeAffected(MobEffectInstance effect) {
        return !effect.is(MobEffects.POISON) && super.canBeAffected(effect);
    }

    @Override
    public void performRangedAttack(LivingEntity target, float power) {
        if (!(this.level() instanceof ServerLevel level)) {
            return;
        }

        var movement = target.getDeltaMovement();
        double x = target.getX() + movement.x - this.getX();
        double y = target.getEyeY() - 1.1F - this.getY();
        double z = target.getZ() + movement.z - this.getZ();
        double horizontalDistance = Math.hypot(x, z);
        var potion = PotionContents.createItemStack(Items.LINGERING_POTION, Potions.POISON);
        Projectile.spawnProjectileUsingShoot(ThrownLingeringPotion::new, level, potion, this,
                x, y + horizontalDistance * 0.2, z,
                horizontalDistance <= 2.0 ? 0.45F : 0.75F, this.rangedAttackUncertainty(level));
        this.swing(InteractionHand.MAIN_HAND, SwingAnimation.DEFAULT);
        this.playSound(SoundEvents.WITCH_THROW, 1.0F, 0.8F + this.getRandom().nextFloat() * 0.4F);
    }
}
